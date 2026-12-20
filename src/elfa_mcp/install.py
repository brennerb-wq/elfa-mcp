"""Installation guide generation.

Best-practice rules are paraphrased from The Container Store / Elfa published
installation guides (see SOURCES). This module does not reproduce their text;
it turns the rules into a layout-specific, ordered checklist with spacing
checks computed from the requested layout.

Key sourced rules encoded here:
- Top track is the only part screwed to the wall; standards hang from it.
- Standards: minimum 1/2in from track ends; max 36in apart in closets,
  24in apart for heavy storage. Slots are spaced 1-1/4in (32mm).
- No bracket in the lowest 2 standard slots (weaker load capacity).
- Ventilated shelf ends extend ~1/2in past the bracket side; press the
  middle down and toward the wall to lock.
- Group standards together and insert brackets first to square the system,
  add top shelves to hold spacing, level, then slide to final position.
- Install shelves top-down, drawers bottom-up, top track cover LAST.
- Hardware depends on wall construction (wood stud, drywall anchor,
  sheet metal, concrete); discard grey spacers on drywall anchors.
- Track top is the notched/labelled side; centre screw first on long tracks,
  level, mark, drill, finish screws by hand to avoid stripping.
"""
from __future__ import annotations

from .design import validate_layout
from .models import LayoutRequest, System

SOURCES = [
    "The Container Store, Elfa Easy Installation & Assembly WF93473 (01/23): "
    "https://www.containerstore.com/medialibrary/Assembly/Elfa/WF93473_DIG_Elfa_Installation_and_Assembly_Decor_NewTopTrack-HR.pdf",
    "The Container Store, Elfa installation instructions: "
    "http://images.containerstore.com/pdf/elfa/elfa_installation.pdf",
    "Elfa hang standard planning rules (slot spacing, lowest-slot rule, load): "
    "https://elfa.com/en/products/classic-by-elfa/top-hang/framework/hangstandard-428210",
    "Videos: containerstore.com/installation",
]

TOOLS = ["pencil", "level", "power drill + drill bit set", "#2 Phillips bit",
         "#2 Phillips screwdriver", "hammer / plastic mallet", "tape measure",
         "ladder or step stool", "Elfa 2ft spacer (if supplied)", "scissors",
         "stud finder", "safety glasses"]

HARDWARE_BY_WALL = {
    "wood_stud": "Wood screws into studs/wood. Drill 1/8in pilot holes.",
    "drywall": "Drywall & plaster anchors in hollow sections (mark hollow holes "
               "with an X, enlarge with the anchor bit, discard grey spacers); "
               "wood screws where you hit studs. Hit at least some studs if possible.",
    "metal_stud": "Sheet metal screws into metal studs; drywall anchors elsewhere.",
    "concrete": "Concrete screws with masonry bit. If there is a furring strip, "
                "mount the top track over it where possible.",
    "plaster": "Drywall & plaster anchors; drill slowly to avoid cracking plaster.",
}

# Ergonomic / wardrobe spacing guidance (inches of clear vertical space).
SPACING_GUIDE = {
    "double_hang_rods_from_floor": [42, 84],
    "long_hang_rod_from_floor": [66, 72],
    "shirt_clearance_below_rod": [36, 42],
    "jacket_clearance_below_rod": [40, 45],
    "dress_coat_clearance_below_rod": [55, 70],
    "folded_sweaters_jeans_between_shelves": [10, 12],
    "folded_tees_knits_between_shelves": [8, 10],
    "shoe_shelves_flats": [6, 8],
    "shoe_shelves_boots": [10, 14],
    "top_shelf_from_floor_typical": 84,
    "standard_slot_spacing": 1.25,
    "max_standard_spacing_closet": 36,
    "max_standard_spacing_heavy": 24,
    "min_standard_from_track_end": 0.5,
    "shelf_overhang_past_bracket": 0.5,
}


def spacing_checks(req: LayoutRequest, heavy_storage: bool = False) -> list[dict]:
    """Computed spacing checks for this layout. Each: rule, status, detail."""
    checks: list[dict] = []
    max_gap = 24 if heavy_storage else 36
    for i, s in enumerate(req.sections):
        ok = s.width_in <= max_gap
        checks.append({
            "rule": f"Section {i+1} standard spacing <= {max_gap}in"
                    + (" (heavy storage)" if heavy_storage else " (closet)"),
            "status": "pass" if ok else "fail",
            "detail": f"Section is {s.width_in}in wide. Standards further apart "
                      f"than {max_gap}in risk shelf sag / overload.",
        })
        if s.closet_rod:
            checks.append({
                "rule": f"Section {i+1} hanging clearance",
                "status": "info",
                "detail": "Plan rod height for the longest garment: shirts need "
                          "36-42in clear below the rod, jackets 40-45in, dresses/"
                          "coats 55-70in. Double-hang rods typically sit ~42in "
                          "and ~84in from the floor; long-hang ~66-72in. Keep "
                          "hems off the shelf/drawers below.",
            })
        if s.shelf_count:
            checks.append({
                "rule": f"Section {i+1} shelf spacing",
                "status": "info",
                "detail": "Space shelves for contents, not evenly by default: "
                          "folded sweaters/jeans 10-12in, tees/knits 8-10in, "
                          "shoes 6-8in (boots 10-14in). Bracket slots are "
                          "1-1/4in apart, so round to the nearest slot and keep "
                          "paired brackets in the same slot row on both standards.",
            })
        if s.drawer_count:
            checks.append({
                "rule": f"Section {i+1} drawer clearance",
                "status": "info",
                "detail": "Leave the drawer frame clear of the floor and of any "
                          "rod hems above; test full drawer travel before loading. "
                          "Do not put a bracket in the lowest 2 standard slots.",
            })
    total = sum(s.width_in for s in req.sections)
    checks.append({
        "rule": "Standards >= 1/2in from top track ends",
        "status": "info",
        "detail": f"Sections total {total}in on a {req.wall_width_in:g}in wall. "
                  "Centre the system, keep outer standards at least 1/2in inside "
                  "the track ends, and let ventilated shelf ends overhang the "
                  "bracket by about 1/2in on each side.",
    })
    checks.append({
        "rule": "Top track height",
        "status": "info",
        "detail": "Mount the track at the design height, usually near ceiling/"
                  "door height for closets, leaving room above the top shelf "
                  "(top shelf typically ~84in from floor in an 8ft closet). "
                  "Confirm standard length reaches the lowest component without "
                  "using the lowest 2 slots for a bracket.",
    })
    return checks


def installation_guide(req: LayoutRequest, wall_type: str = "drywall",
                       heavy_storage: bool = False) -> dict:
    """Ordered, layout-specific installation guide."""
    if wall_type not in HARDWARE_BY_WALL:
        raise ValueError(f"wall_type must be one of {sorted(HARDWARE_BY_WALL)}")
    issues = validate_layout(req)
    n_std = len(req.sections) + 1
    system = "Classic" if req.system == System.CLASSIC else "Décor+"
    steps = [
        {"phase": "Prep", "steps": [
            "Empty the space; remove old shelving/rods; patch and paint first if needed.",
            "Tape the design/plan to the wall. Lay out all parts by type, size and wall; "
            "count standards, brackets, shelves, rods and drawers against the BOM.",
            "Check for wires, plumbing and ductwork before drilling. Find and mark studs.",
            f"Hardware for your wall ({wall_type}): {HARDWARE_BY_WALL[wall_type]}",
        ]},
        {"phase": "Top track (only part screwed to the wall)", "steps": [
            "Orient the track correctly: the top is the labelled/notched side that "
            "accepts the hanging standards.",
            "Hold the track at design height, level along its bottom edge, and mark "
            "every hole in pencil.",
            "On long tracks, drill and secure the centre hole first with one screw, "
            "re-level, then mark the remaining holes.",
            "Drill pilot holes (1/8in into wood). Mark hollow drywall holes with an X "
            "and enlarge those for anchors.",
            "Mount the track with all screws; drive with the drill, finish by hand "
            "with a #2 Phillips screwdriver so screws do not strip. Track must be "
            "level and tight to the wall - everything else hangs from it.",
        ]},
        {"phase": "Standards and brackets (square it up)", "steps": [
            f"Hang all {n_std} standards in the track notches.",
            "Group the standards together and insert all brackets at their planned "
            "slot heights first - paired brackets in the same slot row (slots are "
            "1-1/4in apart). Tilt the bracket front up, insert, press down to seat.",
            "Never place a bracket in the lowest 2 slots of a standard.",
            "Slide standards to final positions (use the 2ft spacer for 24in "
            "sections), keeping outer standards >=1/2in from track ends and "
            "spacing <=36in (<=24in for heavy storage).",
            "Add the top shelves to lock spacing, level the standards plumb, then "
            "adjust. Only screw standards to the wall if your design calls for it "
            "(e.g. back panels / extra rigidity).",
        ]},
        {"phase": "Shelves and rods", "steps": [
            "Install shelves working top-down so lower shelves do not block access.",
            "Ventilated shelves: lay shelf wires over bracket notches, shelf end "
            "extending ~1/2in past the bracket side, press the middle down and "
            "toward the wall to lock. To remove, lift the back out and pull away.",
            "Veneer/solid shelves: seat fully on brackets per the shelf instructions; "
            "do not cut veneer shelves to size.",
            "Closet rods: click rod holders into the bracket slots, snap the rod in, "
            "tap end caps into both rod ends. Check rod height against garment "
            "clearances in the spacing checks before loading clothes.",
        ]},
        {"phase": "Drawers", "steps": [
            "Build drawer boxes/frames first, then install drawers bottom-up.",
            "Hang/glides: seat the frame evenly on both standards, confirm it is "
            "level, then slide each drawer in and test full travel unloaded.",
            "Adjust frame height by one slot (1-1/4in) at a time if a drawer binds; "
            "both sides must move together.",
        ]},
        {"phase": "Finishing (cover last)", "steps": [
            "Load-test gradually: heaviest items low and near standards, distributed "
            "across sections. Recheck level after loading.",
            "Only after every component is placed and spacing is final, cut and snap "
            "on the top track cover (long pieces first) and bracket covers "
            "(left/right covers are not interchangeable).",
            "Keep the plan and leftover brackets: Elfa is reconfigurable, so future "
            "changes are slot moves, not new holes.",
        ]},
    ]
    return {
        "system": system,
        "wall_type": wall_type,
        "wall_in": {"width": req.wall_width_in, "height": req.wall_height_in},
        "sections": [s.model_dump() for s in req.sections],
        "valid": not any(i.severity == "error" for i in issues),
        "issues": [i.model_dump() for i in issues],
        "tools": TOOLS,
        "hardware": HARDWARE_BY_WALL[wall_type],
        "spacing_guide_in": SPACING_GUIDE,
        "spacing_checks": spacing_checks(req, heavy_storage),
        "steps": steps,
        "sources": SOURCES,
        "caveat": "Paraphrased best practices from the published guides above; "
                  "follow the printed instructions supplied with your components "
                  "and local building/electrical rules. Verify load limits for "
                  "your wall construction before loading.",
    }
