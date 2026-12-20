# elfa-mcp

MCP server framework for The Container Store's Elfa shelving system, with a real-data baseline.

Same 66in closet, two textures, rendered from this MCP's hyper-realistic prompt:

| Classic wire | Décor+ natural birch veneer |
|---|---|
| ![Classic wire](docs/images/closet-classic-wire.webp) | ![Natural birch](docs/images/closet-natural-birch.webp) |

Agent/hosting design: [docs/agent-protocol.md](docs/agent-protocol.md)

## Tools
| Tool | Purpose |
|---|---|
| `design_options` | Designer-consultant mode: dimensions (+ optional needs/budget/style) in, three validated priced options with render prompts and a recommendation out. Minimal prompting |
| `search_products` / `get_product` | Look up components by name or SKU (real Container Store SKUs, list prices) |
| `list_finishes` | Finishes with material, texture description, care notes |
| `validate_elfa_layout` | Check a layout against sourced sizing rules |
| `generate_bill_of_materials` | Parts list with SKUs and list prices plus estimated total |
| `compare_layout_systems` | Same footprint priced as Classic vs Décor+ wire vs Décor+ birch veneer |
| `render_layout` | `style="illustrative"`: flat front-elevation SVG. `style="hyper_realistic"`: shaded perspective SVG (depth, shadows, clothes) + image prompt/negative prompt for an image model to make a photographic render |
| `prepare_checkout` | Exact cart manifest for containerstore.com (SKU/finish/qty/price + per-item SKU search URL), manual steps, CSV/JSON export, and a browser-agent brief that adds items and stops at the cart for human payment. No public cart API exists and the site is bot-protected, so the MCP never submits orders or touches payment |
| `generate_installation_guide` | Layout-specific install checklist from Container Store/Elfa published best practices: tools, hardware by wall type, ordered steps, computed spacing checks |

Resources: `elfa://data-sources`, `elfa://installation-best-practices`

## Rendering styles
Illustrative is the default and unchanged. Hyper-realistic returns both a shaded perspective SVG (no external service needed) and a precise prompt describing the exact layout; true photorealism requires feeding that prompt to an image model, then verifying component counts against the plan.

## Installation guide
Paraphrased from The Container Store Elfa Easy Installation & Assembly guide (WF93473), their installation instructions PDF, and Elfa's hang-standard planning rules (sources returned in every guide). Encodes: track-only wall mounting, standards >=1/2in from track ends, max 36in spacing (24in heavy), 1-1/4in slot spacing, no bracket in lowest 2 slots, ~1/2in shelf overhang, shelves top-down / drawers bottom-up / track cover last, plus wardrobe clearances (double-hang ~42/84in, long-hang 66-72in, folded stacks 8-12in).

## Data baseline (what's real, what's not)
- **Classic**: Container Store Elfa Component Pricing Guide WF901550 (7/2026).
- **Décor+**: Décor+ & Garage+ Component Pricing Guide WF471552 (11/2024). OLDER; likely stale (a current site listing showed higher Décor+ mesh drawer prices). Refresh first.
- Finish descriptions come from Container Store/Elfa pages. **Hex colors are approximate** render colors, not measured swatches.
- Prices are list prices; they vary by location, change, and sales apply. Excludes tax, shipping, install.
- Subset only: framework, shelves, rods, drawers, drawer fronts. Not included: back panels, lighting, trim, handles, accessories, Garage+, melamine, desks.
- Finish alone doesn't change price within a system. Price differences come from system and shelf type.

## Run
```
pip install -e ".[dev]"
pytest
python -m elfa_mcp.server
```
Claude Desktop: `{"mcpServers": {"elfa": {"command": "python", "args": ["-m", "elfa_mcp.server"]}}}`

## Next
Live price/stock provider (implement `CatalogProvider`), Décor+ price refresh, cut-to-fit Classic shelves, corner layouts, store availability, direct image-model provider for hyper-realistic renders.
