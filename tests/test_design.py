from elfa_mcp.catalog import BaselineCatalog
from elfa_mcp.design import bill_of_materials, compare_systems, total_price, validate_layout
from elfa_mcp.models import LayoutRequest, SectionSpec, System
from elfa_mcp.render import render_elevation_svg

CAT = BaselineCatalog()


def lay(sections, **kw):
    return LayoutRequest(wall_width_in=kw.pop("w", 72), wall_height_in=kw.pop("h", 90), sections=sections, **kw)


def test_classic_simple_total():
    # 2 standards (84in $32) + 26in track $10 + 3 shelves 16x24 $18 + 6 brackets 16in $10
    req = lay([SectionSpec(width_in=24, shelf_count=3)], w=24)
    assert total_price(bill_of_materials(req, CAT)) == 2 * 32 + 10 + 3 * 18 + 6 * 10


def test_validation():
    assert any("wall" in i.message for i in validate_layout(lay([SectionSpec(width_in=36)] * 3, w=60)))
    assert any("Width" in i.message for i in validate_layout(lay([SectionSpec(width_in=30)])))
    assert any("Drawer" in i.message for i in validate_layout(lay([SectionSpec(width_in=36, drawer_count=2)])))
    assert any("Veneer" in i.message for i in validate_layout(lay([SectionSpec(width_in=24)], shelf_type="veneer")))


def test_decor_veneer_costs_more_and_sku_by_finish():
    secs = [SectionSpec(width_in=24, shelf_count=3, drawer_count=2)]
    wire = lay(secs, system=System.DECOR_PLUS, frame_finish="matte_white", shelf_type="wire")
    ven = lay(secs, system=System.DECOR_PLUS, frame_finish="matte_white", shelf_finish="stained_birch")
    assert total_price(bill_of_materials(ven, CAT)) > total_price(bill_of_materials(wire, CAT))
    shelf = next(l for l in bill_of_materials(ven, CAT) if "Veneer Shelf" in l.component)
    assert shelf.sku == "10086938" and shelf.finish == "stained_birch"


def test_compare_and_render():
    req = lay([SectionSpec(width_in=36, shelf_count=3, closet_rod=True), SectionSpec(width_in=24, shelf_count=2, drawer_count=2)])
    rows = compare_systems(req, CAT)
    assert len(rows) == 3 and rows[0]["total_usd"] <= rows[-1]["total_usd"]
    r = lay(req.sections, system=System.DECOR_PLUS, frame_finish="matte_grey", shelf_finish="natural_birch")
    svg = render_elevation_svg(r, CAT.get_finish(System.DECOR_PLUS, "frame", "matte_grey"),
                               CAT.get_finish(System.DECOR_PLUS, "shelf", "natural_birch"), "veneer", 500.0)
    assert svg.startswith("<svg") and "natural birch" in svg


def test_hyper_realistic_render_and_prompt():
    from elfa_mcp.render import hyper_realistic_image_prompt, render_hyper_realistic_svg
    req = lay([SectionSpec(width_in=36, shelf_count=2, closet_rod=True),
               SectionSpec(width_in=24, drawer_count=3)], w=60)
    frame = CAT.get_finish(System.CLASSIC, "frame", "white")
    svg = render_hyper_realistic_svg(req, frame, None, "wire", 999.0)
    assert svg.startswith("<svg") and "hyper-realistic" in svg and "url(#wallg)" in svg
    p = hyper_realistic_image_prompt(req, frame, None, "wire", 999.0)
    assert "36-inch" in p["prompt"] and "3 mesh drawers" in p["prompt"]
    assert "illustration" in p["negative_prompt"]


def test_installation_guide_spacing_and_steps():
    from elfa_mcp.install import installation_guide
    req = lay([SectionSpec(width_in=36, shelf_count=3, closet_rod=True),
               SectionSpec(width_in=24, drawer_count=2)], w=60)
    g = installation_guide(req, wall_type="drywall")
    assert g["valid"] and g["tools"] and "anchor" in g["hardware"].lower()
    phases = [s["phase"] for s in g["steps"]]
    assert phases[1].startswith("Top track") and "cover last" in phases[-1]
    assert any(c["status"] == "pass" for c in g["spacing_checks"])
    heavy = installation_guide(req, heavy_storage=True)
    assert any(c["status"] == "fail" for c in heavy["spacing_checks"])  # 36in > 24in heavy max
    try:
        installation_guide(req, wall_type="cardboard")
        raise AssertionError("bad wall_type accepted")
    except ValueError:
        pass


def test_prepare_checkout_manifest():
    from elfa_mcp.checkout import build_checkout, manifest_csv
    req = lay([SectionSpec(width_in=24, shelf_count=3)], w=24)
    co = build_checkout(req, CAT, fulfillment="pickup", zip_code="94122")
    assert co["valid"] and co["item_count"] == 2 + 1 + 3 + 6
    assert all(i["url"].startswith("https://www.containerstore.com/s/?q=") for i in co["items"])
    assert "STOP" in co["browser_agent_task"] and "Do not" in co["browser_agent_task"]
    assert manifest_csv(co).splitlines()[0].startswith("sku,component")
    try:
        build_checkout(req, CAT, fulfillment="drone")
        raise AssertionError("bad fulfillment accepted")
    except ValueError:
        pass


def test_design_options_consultant():
    from elfa_mcp.consultant import design_options
    out = design_options(CAT, 66, 96, needs=["hanging", "drawers"], budget_usd=600)
    assert len(out["options"]) == 3
    assert out["options"][0]["within_budget"] is True
    assert out["recommendation"]["name"].startswith("Value")
    assert all(o["render_prompt"]["prompt"] for o in out["options"])
