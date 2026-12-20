"""Layout validation and bill-of-materials logic.

Rules marked [sourced] come from Container Store / Elfa published guides.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import replace  # noqa: F401  (kept for callers)

from .catalog import CatalogProvider
from .models import BomLine, Category, Issue, LayoutRequest, System

SECTION_WIDTHS = (18, 24, 36)   # shelf stock sizes 18in/2ft/3ft; standards max 36in apart [sourced]
DRAWER_WIDTHS = (18, 24)        # drawer frames come in 18in and 2ft [sourced]
SHELF_DEPTHS = (12, 16, 20)     # [sourced]
MAX_STANDARD_SPACING_IN = 36    # [sourced]
CLASSIC_FRAME = ("white", "platinum", "graphite")
DECOR_FRAME = ("matte_white", "matte_grey")
DECOR_SHELF = ("white", "grey", "natural_birch", "stained_birch")


def default_shelf_type(req: LayoutRequest) -> str:
    return req.shelf_type or ("wire" if req.system == System.CLASSIC else "veneer")


def default_shelf_finish(req: LayoutRequest) -> str | None:
    if req.system == System.CLASSIC:
        return None
    return req.shelf_finish or "natural_birch"


def validate_layout(req: LayoutRequest) -> list[Issue]:
    issues: list[Issue] = []
    err = lambda m, s=None: issues.append(Issue(severity="error", section=s, message=m))
    warn = lambda m, s=None: issues.append(Issue(severity="warning", section=s, message=m))

    if not req.sections:
        return [Issue(severity="error", message="Layout has no sections.")]

    frames = CLASSIC_FRAME if req.system == System.CLASSIC else DECOR_FRAME
    if req.frame_finish not in frames:
        err(f"frame_finish '{req.frame_finish}' invalid for {req.system.value}; use {frames}.")
    stype = default_shelf_type(req)
    if stype not in ("wire", "veneer"):
        err("shelf_type must be 'wire' or 'veneer'.")
    if req.system == System.CLASSIC:
        if stype == "veneer":
            err("Veneer shelves are Décor+ only; use system=decor_plus.")
        if req.shelf_finish:
            warn("shelf_finish is ignored for classic.")
    elif stype == "veneer" and default_shelf_finish(req) not in DECOR_SHELF:
        err(f"shelf_finish must be one of {DECOR_SHELF}.")

    total = sum(s.width_in for s in req.sections)
    if total > req.wall_width_in:
        err(f"Sections total {total}in but wall is {req.wall_width_in:g}in wide.")
    elif req.wall_width_in - total >= 1:
        warn(f"{req.wall_width_in - total:.0f}in of wall width unused.")
    if req.standard_height_in > req.wall_height_in:
        warn(f"Standard height {req.standard_height_in}in exceeds wall height {req.wall_height_in:g}in.")

    for i, s in enumerate(req.sections):
        if s.width_in not in SECTION_WIDTHS:
            err(f"Width {s.width_in}in unsupported; use {SECTION_WIDTHS} (standards max {MAX_STANDARD_SPACING_IN}in apart).", i)
        if s.shelf_depth_in not in SHELF_DEPTHS:
            err(f"Depth {s.shelf_depth_in}in unsupported; use {SHELF_DEPTHS}.", i)
        if s.drawer_count and s.width_in not in DRAWER_WIDTHS:
            err(f"Drawer frames only come in {DRAWER_WIDTHS}in widths.", i)
        if s.closet_rod and req.system == System.CLASSIC and s.shelf_depth_in == 20:
            err("Classic closet rods use 12in or 16in brackets, not 20in.", i)
        if s.drawer_style == "solid" and req.system == System.CLASSIC:
            err("Solid drawers are Décor+ only.", i)
        if (s.shelf_count and s.shelf_depth_in == 20 and s.width_in == 18
                and req.system == System.CLASSIC and stype == "wire"):
            warn("No 18in-wide 20in-deep Classic shelf in the baseline catalog (can be cut from a 2ft shelf).", i)
        if req.system == System.DECOR_PLUS and stype == "veneer":
            pass  # veneer shelves cannot be cut to size [sourced]; sizes are stock-only
    return issues


def _pick_standard(catalog: CatalogProvider, system: System, height: int):
    std = sorted(catalog.list_by(system, Category.STANDARD), key=lambda p: p.height_in or 0)
    fit = [p for p in std if (p.height_in or 0) >= height]
    return (fit[0] if fit else std[-1]), not fit


def _pick_track_pieces(catalog: CatalogProvider, system: System, length: float):
    tracks = sorted(catalog.list_by(system, Category.TOP_TRACK), key=lambda p: p.width_in or 0)
    out, remaining = [], length
    while remaining > 0 and tracks:
        fit = [t for t in tracks if (t.width_in or 0) >= remaining]
        piece = fit[0] if fit else tracks[-1]
        out.append(piece)
        remaining -= piece.width_in or 0
    return out


def bill_of_materials(req: LayoutRequest, catalog: CatalogProvider) -> list[BomLine]:
    sysm, ff = req.system, req.frame_finish
    stype, sf = default_shelf_type(req), default_shelf_finish(req)
    acc: "OrderedDict[tuple, list]" = OrderedDict()   # key -> [product|label, finish, qty, note]

    def add(prod, finish, qty, label, note=None):
        if qty <= 0:
            return
        key = (prod.id if prod else label, finish)
        if key in acc:
            acc[key][2] += qty
        else:
            acc[key] = [prod, finish, qty, label, note]

    def want(prod, finish, qty, label):
        if prod is None:
            add(None, finish, qty, label, "No matching catalog item")
        else:
            f = finish if finish in prod.skus else (prod.finishes[0] if len(prod.finishes) == 1 else finish)
            add(prod, f, qty, prod.name)

    n = len(req.sections)
    std, short = _pick_standard(catalog, sysm, req.standard_height_in)
    want(std, ff, n + 1, f"standard {req.standard_height_in}in")
    if short:
        add(None, ff, n + 1, "extension standard", "Wall taller than longest standard: add extension standards (not priced)")
    for t in _pick_track_pieces(catalog, sysm, sum(s.width_in for s in req.sections)):
        want(t, ff, 1, "top track")

    for s in req.sections:
        w, d = s.width_in, s.shelf_depth_in
        if s.shelf_count:
            sub = "ventilated" if sysm == System.CLASSIC else stype
            shelf = catalog.find(sysm, Category.SHELF, sub, width_in=w, depth_in=d)
            want(shelf, sf if stype == "veneer" else ff, s.shelf_count, f"{sub} shelf {d}in x {w}in")
        brackets = s.shelf_count * 2 + (2 if s.closet_rod else 0)
        if brackets:
            want(catalog.find(sysm, Category.BRACKET, depth_in=d), ff, brackets, f"bracket {d}in")
        if s.closet_rod:
            rods = sorted(catalog.list_by(sysm, Category.ROD), key=lambda p: p.width_in or 0)
            rod = next((r for r in rods if (r.width_in or 0) >= w), None)
            want(rod, ff, 1, f"closet rod >= {w}in")
            want(catalog.find(sysm, Category.ROD_HOLDER), ff, 2, "closet rod holder")
        if s.drawer_count:
            if sysm == System.CLASSIC:
                want(catalog.find(sysm, Category.DRAWER_FRAME, width_in=w), ff, 1, f"drawer frame {w}in")
                want(catalog.find(sysm, Category.DRAWER, "mesh_2runner", width_in=w), ff, s.drawer_count, f"mesh drawer {w}in")
            else:
                want(catalog.find(sysm, Category.DRAWER_FRAME, width_in=w, depth_in=d), ff, 1, f"gliding frame {w}in x {d}in")
                if s.drawer_style == "solid":
                    want(catalog.find(sysm, Category.DRAWER, "solid_shallow", width_in=w, depth_in=d), ff, s.drawer_count, f"solid drawer box {w}in x {d}in")
                    want(catalog.find(sysm, Category.DRAWER_FRONT, "front_shallow", width_in=w), sf, s.drawer_count, f"birch drawer front {w}in")
                else:
                    want(catalog.find(sysm, Category.DRAWER, "mesh_shallow", width_in=w, depth_in=d), ff, s.drawer_count, f"mesh drawer {w}in x {d}in")

    lines: list[BomLine] = []
    for (_, _), (prod, finish, qty, label, note) in acc.items():
        if prod is None:
            lines.append(BomLine(component=label, quantity=qty, finish=finish, notes=note))
            continue
        sku = prod.skus.get(finish) if finish in prod.skus else None
        notes = "Additional shipping fees apply" if prod.extra_shipping else None
        lines.append(BomLine(component=prod.name, quantity=qty, finish=finish, sku=sku,
                             unit_price_usd=prod.price_usd, line_total_usd=round(prod.price_usd * qty, 2),
                             notes=notes))
    return lines


def total_price(lines: list[BomLine]) -> float:
    return round(sum(l.line_total_usd or 0 for l in lines), 2)


def compare_systems(req: LayoutRequest, catalog: CatalogProvider) -> list[dict]:
    """Price the same footprint across systems/shelf types. Finish alone doesn't change price."""
    variants = [
        ("Classic, ventilated wire shelves, mesh drawers",
         dict(system=System.CLASSIC, frame_finish="white", shelf_finish=None, shelf_type="wire")),
        ("Décor+ steel, wire shelves, mesh drawers",
         dict(system=System.DECOR_PLUS, frame_finish="matte_white", shelf_finish=None, shelf_type="wire")),
        ("Décor+ steel, birch-veneer shelves, mesh drawers",
         dict(system=System.DECOR_PLUS, frame_finish="matte_white", shelf_finish="natural_birch", shelf_type="veneer")),
    ]
    rows = []
    for label, over in variants:
        r = req.model_copy(update=over)
        if r.system == System.CLASSIC:
            r.standard_height_in = min(r.standard_height_in, 84)
        r.sections = [s.model_copy(update={"drawer_style": "mesh"}) for s in req.sections]
        lines = bill_of_materials(r, catalog)
        priced = sum(1 for l in lines if l.line_total_usd is not None)
        rows.append({"option": label, "total_usd": total_price(lines),
                     "unpriced_lines": len(lines) - priced,
                     "price_source": "7/2026 guide" if r.system == System.CLASSIC else "11/2024 guide (older)"})
    return sorted(rows, key=lambda x: x["total_usd"])
