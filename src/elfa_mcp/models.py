"""Shared data models for the Elfa MCP server."""
from __future__ import annotations

from enum import Enum
from pydantic import BaseModel, Field


class System(str, Enum):
    CLASSIC = "classic"        # epoxy-bonded steel, ventilated wire shelves, hanging mesh drawers
    DECOR_PLUS = "decor_plus"  # matte steel + birch-veneer shelves, gliding/solid drawers


class Category(str, Enum):
    TOP_TRACK = "top_track"
    STANDARD = "standard"
    BRACKET = "bracket"
    SHELF = "shelf"
    ROD = "rod"
    ROD_HOLDER = "rod_holder"
    DRAWER_FRAME = "drawer_frame"
    DRAWER = "drawer"
    DRAWER_FRONT = "drawer_front"


class Finish(BaseModel):
    system: System
    role: str = Field(description="'frame' (steel framework, mesh, wire) or 'shelf' (veneer shelves, drawer fronts)")
    name: str
    color_hex: str = Field(description="APPROXIMATE render color, not a measured swatch")
    texture_kind: str = Field(description="ventilated | smooth | woodgrain (render hint)")
    material: str
    texture_description: str
    care: str | None = None
    source: str | None = None


class Product(BaseModel):
    id: str
    system: System
    category: Category
    subtype: str | None = None
    name: str
    width_in: float | None = None
    depth_in: float | None = None
    height_in: float | None = None
    price_usd: float
    finishes: list[str]
    skus: dict[str, str] = Field(description="finish -> Container Store SKU")
    extra_shipping: bool = False
    source: str


class SectionSpec(BaseModel):
    """One section between two hanging standards."""
    width_in: int = Field(description="18, 24 or 36")
    shelf_count: int = Field(0, ge=0)
    shelf_depth_in: int = Field(16, description="12, 16 or 20")
    drawer_count: int = Field(0, ge=0, description="Drawers in one frame (18in or 24in sections only)")
    closet_rod: bool = False
    drawer_style: str = Field("mesh", description="mesh | solid (solid = Décor+ box with birch front)")


class LayoutRequest(BaseModel):
    wall_width_in: float
    wall_height_in: float
    sections: list[SectionSpec]
    system: System = System.CLASSIC
    frame_finish: str = Field("white", description="classic: white|platinum|graphite; decor_plus: matte_white|matte_grey")
    shelf_finish: str | None = Field(None, description="Décor+ veneer shelves/drawer fronts: white|grey|natural_birch|stained_birch")
    shelf_type: str | None = Field(None, description="wire | veneer (veneer is Décor+ only). Default: wire for classic, veneer for decor_plus")
    standard_height_in: int = Field(84, description="Hanging standard length wanted")


class Issue(BaseModel):
    severity: str
    section: int | None = None
    message: str


class BomLine(BaseModel):
    component: str
    quantity: int
    finish: str | None = None
    sku: str | None = None
    unit_price_usd: float | None = None
    line_total_usd: float | None = None
    notes: str | None = None
