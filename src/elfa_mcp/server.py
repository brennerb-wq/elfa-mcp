"""Elfa MCP server. Run: `python -m elfa_mcp.server` (stdio)."""
from __future__ import annotations

import os
import tempfile

from mcp.server.fastmcp import FastMCP

from .catalog import BaselineCatalog, CatalogProvider
from .baseline_data import CLASSIC_SRC, DECOR_SRC
from .design import (bill_of_materials, compare_systems, default_shelf_finish, default_shelf_type,
                     total_price, validate_layout)
from .models import Category, Finish, Issue, LayoutRequest, Product, System
from .consultant import design_options as _design_options
from .checkout import build_checkout, manifest_csv, manifest_json
from .install import SOURCES as INSTALL_SOURCES, installation_guide
from .render import (hyper_realistic_image_prompt, render_elevation_svg,
                     render_hyper_realistic_svg)

mcp = FastMCP("elfa")
catalog: CatalogProvider = BaselineCatalog()   # swap for a live provider


@mcp.tool()
def search_products(query: str = "", system: System | None = None, category: Category | None = None,
                    limit: int = 10) -> list[Product]:
    """Search the Elfa baseline catalog (by name or SKU), optionally by system/category."""
    return catalog.search(query, system, category, max(1, min(limit, 50)))


@mcp.tool()
def get_product(sku: str) -> Product | None:
    """Look up a product by any of its Container Store SKUs."""
    return catalog.get(sku)


@mcp.tool()
def list_finishes(system: System | None = None) -> list[Finish]:
    """Finishes with material, texture description and care notes (frame vs shelf role)."""
    return catalog.list_finishes(system)


@mcp.tool()
def validate_elfa_layout(layout: LayoutRequest) -> list[Issue]:
    """Check a layout against sizing rules. Returns errors and warnings."""
    return validate_layout(layout)


@mcp.tool()
def generate_bill_of_materials(layout: LayoutRequest) -> dict:
    """Parts list with SKUs and list prices, plus an estimated total (excludes tax, shipping, install)."""
    issues = validate_layout(layout)
    errors = [i for i in issues if i.severity == "error"]
    lines = bill_of_materials(layout, catalog)
    return {"valid": not errors, "issues": issues, "lines": lines,
            "estimated_total_usd": total_price(lines),
            "price_sources": {"classic": CLASSIC_SRC, "decor_plus": DECOR_SRC},
            "caveat": "List prices from published guides; vary by location and sales."}


@mcp.tool()
def compare_layout_systems(layout: LayoutRequest) -> list[dict]:
    """Price the same footprint as Classic, Décor+ wire, and Décor+ birch veneer. Finish alone doesn't change price."""
    return compare_systems(layout, catalog)


@mcp.tool()
def render_layout(layout: LayoutRequest, include_price: bool = True,
                  style: str = "illustrative") -> dict:
    """Render the layout on its wall, in its finishes.

    style="illustrative" (default): flat front-elevation SVG.
    style="hyper_realistic": shaded perspective SVG (depth, shadows, clothes,
    folded stacks) PLUS an image prompt + negative prompt describing this exact
    layout, for hosts/clients with an image model to produce a photographic
    render. Returns SVG markup and a saved path either way.
    """
    if style not in ("illustrative", "hyper_realistic"):
        raise ValueError("style must be 'illustrative' or 'hyper_realistic'")
    errors = [i for i in validate_layout(layout) if i.severity == "error"]
    if errors:
        raise ValueError("Layout invalid: " + "; ".join(i.message for i in errors))
    frame = catalog.get_finish(layout.system, "frame", layout.frame_finish)
    stype = default_shelf_type(layout)
    sf = default_shelf_finish(layout)
    shelf = catalog.get_finish(layout.system, "shelf", sf) if sf else None
    total = total_price(bill_of_materials(layout, catalog)) if include_price else None
    if style == "hyper_realistic":
        svg = render_hyper_realistic_svg(layout, frame, shelf, stype, total)
        fname = "elfa_layout_hyper_realistic.svg"
    else:
        svg = render_elevation_svg(layout, frame, shelf, stype, total)
        fname = "elfa_layout.svg"
    path = os.path.join(os.environ.get("ELFA_MCP_OUT", tempfile.gettempdir()), fname)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(svg)
    out = {"style": style, "svg": svg, "saved_path": path, "estimated_total_usd": total}
    if style == "hyper_realistic":
        out["image_prompt"] = hyper_realistic_image_prompt(layout, frame, shelf, stype, total)
    return out


@mcp.tool()
def generate_installation_guide(layout: LayoutRequest, wall_type: str = "drywall",
                                heavy_storage: bool = False) -> dict:
    """Layout-specific installation guide from Container Store / Elfa published
    best practices: tools, hardware by wall type (wood_stud|drywall|metal_stud|
    concrete|plaster), ordered steps (track -> standards/brackets -> shelves/rods
    -> drawers -> cover last), and computed spacing checks (standard spacing,
    track-end clearance, rod/shelf/drawer clearances)."""
    return installation_guide(layout, wall_type=wall_type, heavy_storage=heavy_storage)


@mcp.resource("elfa://installation-best-practices")
def installation_best_practices() -> str:
    return ("Installation best practices are paraphrased from:\n" + "\n".join(INSTALL_SOURCES)
            + "\nUse generate_installation_guide for a layout-specific checklist.")


@mcp.resource("elfa://data-sources")
def data_sources() -> str:
    return (f"Classic: {CLASSIC_SRC}\nDécor+: {DECOR_SRC} (older; likely stale: a current "
            "site listing showed higher Décor+ mesh drawer prices).\nPrices are list prices; verify before quoting.")


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()


@mcp.tool()
def prepare_checkout(layout: LayoutRequest, fulfillment: str = "ship",
                     zip_code: str | None = None, export_format: str | None = None) -> dict:
    """Prepare checkout on containerstore.com for this layout.

    The Container Store has no public cart API and is bot-protected, so this
    returns an exact cart manifest (SKU/finish/quantity/price), a per-item
    SKU search URL, manual steps, and a browser-agent task brief that adds
    every item and stops at the cart for human review/payment. It never
    collects payment credentials or submits an order.
    export_format: None | "csv" | "json" adds a manifest export string.
    """
    out = build_checkout(layout, catalog, fulfillment=fulfillment, zip_code=zip_code)
    if export_format == "csv":
        out["manifest_csv"] = manifest_csv(out)
    elif export_format == "json":
        out["manifest_json"] = manifest_json(out)
    elif export_format is not None:
        raise ValueError("export_format must be None, 'csv' or 'json'")
    return out


@mcp.tool()
def design_options(wall_width_in: float, wall_height_in: float = 96,
                   needs: list[str] | None = None, budget_usd: float | None = None,
                   style: str | None = None) -> dict:
    """Designer-consultant mode: minimal prompting in, options out.

    Give dimensions (and optionally needs like hanging/folded/drawers/shoes/
    long_hang/kids/shared, a budget, or a style) and get three complete,
    validated options (Value Classic wire, Balanced Décor+ wire, Premium
    Décor+ natural birch) with prices, render prompts, a recommendation,
    and the few questions that would refine it. Use this when the user says
    "I have a closet this big, show me my options" instead of making them
    specify sections and parts.
    """
    return _design_options(catalog, wall_width_in, wall_height_in, needs,
                           budget_usd, style)
