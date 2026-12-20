"""Baseline catalog built from published Container Store price guides.

Sources (public PDFs on containerstore.com):
  CLASSIC: Elfa Component Pricing Guide WF901550, dated 7/2026 (Classic, current as of build)
  DECOR:   Elfa Décor+ & Garage+ Component Pricing Guide WF471552, dated 11/2024 (OLDER; likely stale)

Prices are list prices from those guides. They vary by location, change, and
sales apply, so treat as a baseline to verify, not live pricing. Only a subset
of the catalog is included (framework, shelves, rods, drawers, drawer fronts).
"""
from __future__ import annotations

from .models import Category as C, Product, System

CLASSIC_SRC = "Container Store Elfa Component Pricing Guide WF901550 (7/2026)"
DECOR_SRC = "Container Store Elfa Décor+ & Garage+ Component Pricing Guide WF471552 (11/2024)"

CL = ["white", "platinum", "graphite"]
DM = ["matte_white", "matte_grey"]
VN = ["white", "grey", "natural_birch", "stained_birch"]

_items: list[Product] = []


def _p(system, src, cat, sub, name, price, finishes, skus, w=None, d=None, h=None, ship=False):
    _items.append(Product(
        id=f"{system.value}-{cat.value}-{sub or 'std'}-{(w or h or 0):g}x{(d or 0):g}".lower(),
        system=system, category=cat, subtype=sub, name=name, width_in=w, depth_in=d, height_in=h,
        price_usd=price, finishes=finishes, skus={f: str(s) for f, s in zip(finishes, skus)},
        extra_shipping=ship, source=src))


def _classic(cat, sub, name, price, skus, w=None, d=None, h=None, ship=False, fin=CL):
    _p(System.CLASSIC, CLASSIC_SRC, cat, sub, name, price, fin, skus, w, d, h, ship)


def _decor(cat, sub, name, price, skus, w=None, d=None, h=None, ship=False, fin=DM):
    _p(System.DECOR_PLUS, DECOR_SRC, cat, sub, name, price, fin, skus, w, d, h, ship)


# ---- Classic (7/2026) ----
for w, price, skus, ship in [(26, 10, (10093183, 10093184, 10093185), False),
                             (50, 24, (10093016, 10093017, 10093018), True),
                             (85, 34, (10093019, 10093020, 10093021), True)]:
    _classic(C.TOP_TRACK, "track", f"Classic Top Track {w}in", price, skus, w=w, ship=ship)
for h, price, skus, ship in [(39, 14, (10084206, 10100366, 10084208), False),
                             (60, 22, (10014648, 10014649, 10079856), True),
                             (84, 32, (10014650, 10014651, 10079857), True)]:
    _classic(C.STANDARD, "hanging", f"Classic Hanging Standard {h}in", price, skus, h=h, ship=ship)
for d, price, skus in [(12, 8, (10014652, 10014653, 10079868)),
                       (16, 10, (10071993, 10071994, 10079869)),
                       (20, 12, (10001018, 10001019, 10098156))]:
    _classic(C.BRACKET, "ventilated", f"Classic Shelf Bracket {d}in", price, skus, d=d)
_classic(C.ROD_HOLDER, "holder", "Classic Closet Rod Holder", 3, (10034918, 10034919, 10079870))
for w, price, sku in [(18, 8, 10074464), (24, 12, 10074465), (36, 18, 10074466), (48, 24, 10074467)]:
    _classic(C.ROD, "rod", f"Classic Closet Rod {w}in (nickel)", price, (sku,), w=w, fin=["nickel"])
# ventilated shelves: (depth, width, price, skus, shipping)
for d, w, price, skus, ship in [
    (12, 18, 10, (10066152, 10066157, 10079860), False), (12, 24, 14, (10000836, 10011144, 10079861), False),
    (12, 36, 20, (10000896, 10011145, 10079862), True),
    (16, 18, 14, (10066153, 10066158, 10079864), False), (16, 24, 18, (10000916, 10011149, 10079865), False),
    (16, 36, 24, (10000917, 10011150, 10079866), True),
    (20, 24, 22, (10000978, 10011156, 10098153), False), (20, 36, 28, (10000998, 10011157, 10098154), True)]:
    _classic(C.SHELF, "ventilated", f"Classic Ventilated Shelf {d}in x {w}in", price, skus, w=w, d=d, ship=ship)
_classic(C.DRAWER_FRAME, "hanging", "Classic Hanging Drawer Frame 18in", 38, (10106684, 10106685, 10106687), w=18)
_classic(C.DRAWER_FRAME, "hanging", "Classic Hanging Drawer Frame 2ft", 44, (10106688, 10106691, 10106689), w=24)
_classic(C.DRAWER, "mesh_2runner", "Classic Mesh Drawer 2-runner (18in frame, cabinet medium)", 25,
         (10044653, 10066129, 10079916), w=18, h=7.25)
_classic(C.DRAWER, "mesh_2runner", "Classic Mesh Drawer 2-runner (2ft frame)", 32,
         (10046088, 10046089, 10079901), w=24, h=7.25)

# ---- Décor+ (11/2024, older) ----
for w, price, skus, ship in [(26, 21, (10096579, 10093182), False), (50, 26, (10086869, 10086870), True),
                             (86, 34, (10086871, 10086872), True)]:
    _decor(C.TOP_TRACK, "track", f"Décor+ Top Track {w}in", price, skus, w=w, ship=ship)
for h, price, skus, ship in [(40, 28, (10086857, 10086858), False), (60, 40, (10086859, 10086860), True),
                             (85.5, 45, (10086861, 10086862), True)]:
    _decor(C.STANDARD, "hanging", f"Décor+ Standard {h:g}in", price, skus, h=h, ship=ship)
for d, price, skus in [(12, 9.5, (10086914, 10086915)), (16, 11.5, (10086916, 10086917)),
                       (20, 13.5, (10086918, 10086919))]:
    _decor(C.BRACKET, "wire", f"Décor+ Wire Shelf Bracket {d}in", price, skus, d=d)
_decor(C.ROD_HOLDER, "holder", "Décor+ Closet Rod Holder", 5, (10086963, 10086964))
_decor(C.ROD, "rod", "Décor+ Closet Rod 2ft", 20, (10086959, 10086960), w=24)
_decor(C.ROD, "rod", "Décor+ Closet Rod 4ft", 25, (10086961, 10086962), w=48)
# wire shelves (matte steel)
for d, w, price, skus, ship in [
    (12, 18, 22, (10086981, 10086982), False), (12, 24, 24, (10086983, 10086984), False),
    (12, 36, 28, (10086985, 10086986), True),
    (16, 18, 24, (10086987, 10086988), False), (16, 24, 26, (10086989, 10086990), False),
    (16, 36, 31, (10086991, 10086830), True),
    (20, 24, 28, (10096573, 10093604), False), (20, 36, 34, (10096574, 10093453), True)]:
    _decor(C.SHELF, "wire", f"Décor+ Wire Shelf {d}in x {w}in", price, skus, w=w, d=d, ship=ship)
# birch-veneer honeycomb shelves
for d, w, price, skus, ship in [
    (12, 18, 66, (10086920, 10086921, 10086922, 10086923), False),
    (12, 24, 76, (10086924, 10086925, 10086926, 10086927), False),
    (12, 36, 96, (10086928, 10086929, 10086930, 10086931), True),
    (16, 18, 76, (10086932, 10086933, 10086110, 10086934), False),
    (16, 24, 86, (10086935, 10086936, 10086937, 10086938), False),
    (16, 36, 106, (10086939, 10086940, 10086941, 10086942), True),
    (20, 18, 96, (10086943, 10086944, 10086945, 10086946), False),
    (20, 24, 106, (10086947, 10086948, 10086949, 10086950), False),
    (20, 36, 126, (10086951, 10086952, 10086953, 10086954), True)]:
    _decor(C.SHELF, "veneer", f"Décor+ Veneer Shelf {d}in x {w}in", price, skus, w=w, d=d, ship=ship, fin=VN)
# gliding drawer frames and mesh drawers
for w, d, price, skus in [(18, 16, 45, (10086842, 10086843)), (24, 16, 50, (10086844, 10086112)),
                          (24, 20, 55, (10096537, 10096538))]:
    _decor(C.DRAWER_FRAME, "gliding", f"Décor+ Gliding Drawer Frame {w}in x {d}in", price, skus, w=w, d=d)
for w, d, sub, price, skus in [
    (18, 16, "mesh_shallow", 25, (10089354, 10089343)), (18, 16, "mesh_deep", 35, (10089356, 10089352)),
    (24, 16, "mesh_shallow", 35, (10089355, 10089349)), (24, 16, "mesh_deep", 45, (10089357, 10089353)),
    (24, 20, "mesh_shallow", 55, (10096575, 10093770)), (24, 20, "mesh_deep", 65, (10096576, 10093771))]:
    _decor(C.DRAWER, sub, f"Décor+ Mesh Drawer {w}in x {d}in ({sub.split('_')[1]})", price, skus, w=w, d=d)
# solid drawer boxes (MDF) + solid birch fronts
for w, d, sub, price, skus in [
    (18, 16, "solid_shallow", 95, (10089311, 10089330)), (18, 16, "solid_deep", 100, (10089331, 10089332)),
    (24, 16, "solid_shallow", 105, (10086845, 10086846)), (24, 16, "solid_deep", 110, (10086847, 10086848)),
    (24, 20, "solid_shallow", 115, (10096543, 10096544)), (24, 20, "solid_deep", 120, (10096545, 10096546))]:
    _decor(C.DRAWER, sub, f"Décor+ Solid Drawer Box {w}in x {d}in ({sub.split('_')[1]})", price, skus, w=w, d=d)
for w, sub, price, skus in [
    (18, "front_shallow", 50, (10089340, 10089333, 10089334, 10089335)),
    (18, "front_deep", 55, (10089336, 10089337, 10089338, 10089339)),
    (24, "front_shallow", 60, (10086849, 10086850, 10109032, 10086852)),  # natural_birch renumbered from 10086851, verified live 2026-12-20
    (24, "front_deep", 65, (10086853, 10086854, 10086855, 10086856))]:
    _decor(C.DRAWER_FRONT, sub, f"Décor+ Solid Birch Drawer Front {w}in ({sub.split('_')[1]})", price, skus, w=w, fin=VN)

PRODUCTS: list[Product] = _items

_CS = "containerstore.com/elfa/faqs.htm; elfa.com Décor+ product pages; Container Stories blog"
FINISH_ROWS = [
    # system, role, name, hex(approx), texture_kind, material, description, care
    ("classic", "frame", "white", "#F4F4F1", "ventilated", "epoxy-bonded steel",
     "White epoxy-bonded steel framework and open ventilated wire shelves.", "Wipe ventilated and metal shelves with a damp cloth."),
    ("classic", "frame", "platinum", "#B9BCC0", "ventilated", "epoxy-bonded steel",
     "Silver-gray epoxy-bonded steel with open ventilated wire shelves.", "Wipe with a damp cloth."),
    ("classic", "frame", "graphite", "#4A4D52", "ventilated", "epoxy-bonded steel",
     "Dark charcoal epoxy-bonded steel; the newest Classic color (three Classic finishes total).", "Wipe with a damp cloth."),
    ("decor_plus", "frame", "matte_white", "#F1F0EC", "smooth", "powder-coated steel",
     "Matte white polyester powder coat with a fine texture and very low gloss (gloss 5 per Elfa specs).", "Wipe with a damp cloth."),
    ("decor_plus", "frame", "matte_grey", "#8A8E92", "smooth", "powder-coated steel",
     "Matte grey polyester powder coat, fine texture, very low gloss (gloss 5 per Elfa specs).", "Wipe with a damp cloth."),
    ("decor_plus", "shelf", "white", "#F2F1EE", "smooth", "honeycomb core, birch veneer, lacquered",
     "Smooth, sleek lacquered white surface on a strong honeycomb shelf; low gloss.", "Dust like fine furniture."),
    ("decor_plus", "shelf", "grey", "#8E9195", "smooth", "honeycomb core, birch veneer, lacquered",
     "Smooth, sleek lacquered grey surface; low gloss.", "Dust like fine furniture."),
    ("decor_plus", "shelf", "natural_birch", "#E2C79C", "woodgrain", "honeycomb core, birch veneer; solid birch fronts and trim",
     "Matte-lacquered light birch with visible wood grain. Drawer fronts and trim are solid birch.", "Dust like fine furniture."),
    ("decor_plus", "shelf", "stained_birch", "#8B5E3C", "woodgrain", "honeycomb core, birch veneer; solid birch fronts and trim",
     "Birch stained to a deep walnut-brown tone with visible grain (replaces the older 'walnut' option).", "Dust like fine furniture."),
]
FINISH_SOURCE = _CS
