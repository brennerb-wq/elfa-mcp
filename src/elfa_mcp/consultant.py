"""Designer-consultant mode: minimal prompting in, options out.

The user gives dimensions (and optionally needs/budget/style). The MCP
proposes complete, validated options instead of requiring the user to
specify sections, shelf counts and drawer styles themselves.
"""
from __future__ import annotations

from .catalog import CatalogProvider
from .design import bill_of_materials, total_price, validate_layout
from .models import LayoutRequest, SectionSpec, System
from .render import hyper_realistic_image_prompt

NEEDS = ("hanging", "folded", "drawers", "shoes", "long_hang", "kids", "shared")


def _sections(width: float, needs: set[str]) -> list[SectionSpec]:
    """Split wall into standard Elfa section widths (24/30/36)."""
    usable = width - 6  # leave slack; standards sit inside track ends
    if usable >= 60:
        widths = [36, 24]
    elif usable >= 54:
        widths = [30, 24]
    elif usable >= 42:
        widths = [24, 18]
    elif usable >= 30:
        widths = [30]
    else:
        widths = [24]
    secs = []
    for i, w in enumerate(widths):
        if i == 0 and ("hanging" in needs or "long_hang" in needs or not needs):
            secs.append(SectionSpec(width_in=w, shelf_count=1, closet_rod=True))
        else:
            secs.append(SectionSpec(width_in=w, shelf_count=3, drawer_count=4))
    return secs


def design_options(catalog: CatalogProvider, wall_width_in: float,
                   wall_height_in: float = 96, needs: list[str] | None = None,
                   budget_usd: float | None = None,
                   style: str | None = None) -> dict:
    need_set = {n.lower() for n in (needs or [])}
    unknown = need_set - set(NEEDS)
    if unknown:
        raise ValueError(f"unknown needs {sorted(unknown)}; choose from {NEEDS}")
    secs = _sections(wall_width_in, need_set)
    variants = [
        ("Value: Classic wire", dict(system=System.CLASSIC, frame_finish="white",
                                     shelf_finish="white", shelf_type="wire",
                                     drawer_style="mesh"),
         "Lowest cost, most adjustable, ventilated shelves. Best if function > looks."),
        ("Balanced: Décor+ wire", dict(system=System.DECOR_PLUS, frame_finish="matte_white",
                                       shelf_finish="matte_white", shelf_type="wire",
                                       drawer_style="solid"),
         "Solid drawers and a cleaner frame, still wire shelves. The middle path."),
        ("Premium: Décor+ natural birch", dict(system=System.DECOR_PLUS,
                                               frame_finish="matte_white",
                                               shelf_finish="natural_birch",
                                               shelf_type="veneer", drawer_style="solid"),
         "Real wood shelves and drawer fronts. Looks built-in; costs the most."),
    ]
    if style:
        variants.sort(key=lambda v: style.lower() not in v[0].lower())
    options = []
    for name, kw, why in variants:
        # drawer_style lives on sections
        drawer_style = kw.pop("drawer_style")
        my_secs = [s.model_copy(update={"drawer_style": drawer_style}) for s in secs]
        req = LayoutRequest(wall_width_in=wall_width_in,
                            wall_height_in=wall_height_in, sections=my_secs, **kw)
        lines = bill_of_materials(req, catalog)
        total = total_price(lines)
        issues = validate_layout(req)
        options.append({
            "name": name, "why": why, "layout": req.model_dump(),
            "estimated_total_usd": total,
            "within_budget": None if budget_usd is None else total <= budget_usd,
            "issues": [i.model_dump() for i in issues],
            "parts_lines": len(lines),
            "item_count": sum(l.quantity for l in lines),
            "render_prompt": hyper_realistic_image_prompt(
                req, catalog.get_finish(req.system, "frame", req.frame_finish),
                catalog.get_finish(req.system, "shelf", req.shelf_finish),
                req.shelf_type, total),
            "next_tools": ["render_layout", "generate_installation_guide",
                           "prepare_checkout"],
        })
    rec = next((o for o in options if o["within_budget"]), options[0])
    return {
        "input": {"wall_width_in": wall_width_in, "wall_height_in": wall_height_in,
                  "needs": sorted(need_set), "budget_usd": budget_usd, "style": style},
        "options": options,
        "recommendation": {"name": rec["name"],
                           "reason": "First option inside budget" if budget_usd
                           else "Best value default; upgrade for looks, not function."},
        "questions_that_would_refine": [
            "Long dresses/coats (long-hang) or mostly shirts/jackets?",
            "Shared closet or one person?",
            "Shoes on shelves, or floor is fine?",
            "Budget ceiling, and ship vs store pickup?",
        ],
        "caveat": "Baseline list prices; live sale pricing only on containerstore.com.",
    }
