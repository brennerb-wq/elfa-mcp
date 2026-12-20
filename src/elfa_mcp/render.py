"""SVG front-elevation renderer: what the layout looks like on the wall."""
from __future__ import annotations

from html import escape

from .models import Finish, LayoutRequest, System

S = 6      # px per inch
M = 56     # canvas margin (px)
STD = 2    # drawn standard width (in)


def _pattern(pid: str, kind: str, color: str) -> str:
    if kind == "ventilated":
        return (f'<pattern id="{pid}" width="8" height="6" patternUnits="userSpaceOnUse"><rect width="8" height="6" fill="{color}"/>'
                f'<rect y="4" width="8" height="1.5" fill="#000" fill-opacity=".18"/></pattern>')
    if kind == "woodgrain":
        return (f'<pattern id="{pid}" width="60" height="10" patternUnits="userSpaceOnUse"><rect width="60" height="10" fill="{color}"/>'
                f'<path d="M0 3 Q15 1 30 3 T60 3 M0 7 Q15 5 30 7 T60 7" stroke="#000" stroke-opacity=".22" fill="none" stroke-width=".8"/></pattern>')
    if kind == "mesh":
        return (f'<pattern id="{pid}" width="5" height="5" patternUnits="userSpaceOnUse"><rect width="5" height="5" fill="{color}"/>'
                f'<path d="M0 0H5M0 0V5" stroke="#000" stroke-opacity=".28" stroke-width=".7"/></pattern>')
    return f'<pattern id="{pid}" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="4" fill="{color}"/></pattern>'


def render_elevation_svg(req: LayoutRequest, frame: Finish, shelf: Finish | None, shelf_type: str,
                         total_usd: float | None = None) -> str:
    wall_w, wall_h = req.wall_width_in, req.wall_height_in
    n = len(req.sections)
    used = sum(s.width_in for s in req.sections) + STD * (n + 1)
    canvas_in = max(wall_w, used)
    W, H = canvas_in * S + 2 * M, wall_h * S + 2 * M + 36
    ox = oy = M
    off = max(0.0, (wall_w - used) / 2)

    if shelf_type == "veneer" and shelf:
        shelf_def = _pattern("shelfp", shelf.texture_kind, shelf.color_hex)
    else:
        shelf_def = _pattern("shelfp", "ventilated", frame.color_hex)
    defs = ("<defs>" + _pattern("framep", "smooth", frame.color_hex) + shelf_def
            + _pattern("meshp", "mesh", frame.color_hex)
            + (_pattern("frontp", shelf.texture_kind, shelf.color_hex) if shelf else "") + "</defs>")

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" width="{W:.0f}" height="{H:.0f}" font-family="sans-serif">', defs,
           f'<rect x="{ox}" y="{oy}" width="{canvas_in*S:.1f}" height="{wall_h*S:.1f}" fill="#ECE8E1"/>',
           f'<rect x="{ox}" y="{oy+wall_h*S:.1f}" width="{canvas_in*S:.1f}" height="8" fill="#9C8F80"/>']
    X = lambda i: ox + (off + i) * S
    Y = lambda i: oy + i * S
    stroke = 'stroke="#000" stroke-opacity=".45"'

    std_top = 4.0
    std_bot = min(std_top + req.standard_height_in, wall_h - 4.0)
    out.append(f'<rect x="{X(0):.1f}" y="{Y(std_top):.1f}" width="{used*S:.1f}" height="{1.5*S:.1f}" fill="url(#framep)" {stroke}/>')
    x_in = 0.0
    for i in range(n + 1):
        out.append(f'<rect x="{X(x_in):.1f}" y="{Y(std_top):.1f}" width="{STD*S}" height="{(std_bot-std_top)*S:.1f}" fill="url(#framep)" {stroke}/>')
        if i < n:
            x_in += STD + req.sections[i].width_in

    x_in = float(STD)
    for s in req.sections:
        w = s.width_in
        top, bottom = std_top + 3.0, std_bot
        if s.closet_rod:
            ry = top + 2
            out.append(f'<rect x="{X(x_in):.1f}" y="{Y(ry):.1f}" width="{w*S}" height="{0.9*S:.1f}" fill="#B8B8B8" {stroke}/>')
            gx, k = x_in + 2, 0
            colors = ["#5B7C99", "#C9B79C", "#8C6D62", "#A3B18A", "#4A4E69"]
            while gx + 2.5 < x_in + w:
                out.append(f'<rect x="{X(gx):.1f}" y="{Y(ry+1):.1f}" width="{2*S}" height="{34*S}" rx="3" fill="{colors[k%5]}" fill-opacity=".75"/>')
                gx += 3.2
                k += 1
            top = ry + 40
        for dd in range(s.drawer_count):
            dy = bottom - 9 * (dd + 1)
            solid = s.drawer_style == "solid" and req.system == System.DECOR_PLUS and shelf
            fill = "url(#frontp)" if solid else "url(#meshp)"
            out.append(f'<rect x="{X(x_in):.1f}" y="{Y(dy):.1f}" width="{w*S}" height="{8*S}" fill="{fill}" {stroke}/>')
            if solid:
                out.append(f'<rect x="{X(x_in + w/2 - 3):.1f}" y="{Y(dy+1.2):.1f}" width="{6*S}" height="{1*S:.1f}" rx="2" fill="#B9BBBE" {stroke}/>')
        bottom -= 9 * s.drawer_count
        k = s.shelf_count
        for j in range(k):
            sy = top + (bottom - top) * (j + 1) / (k + 1)
            out.append(f'<rect x="{X(x_in):.1f}" y="{Y(sy):.1f}" width="{w*S}" height="{1.5*S:.1f}" fill="url(#shelfp)" {stroke}/>')
            for bx in (x_in + 1, x_in + w - 2):
                out.append(f'<rect x="{X(bx):.1f}" y="{Y(sy+1.5):.1f}" width="{1*S}" height="{3*S}" fill="url(#framep)" {stroke}/>')
        out.append(f'<text x="{X(x_in + w/2):.1f}" y="{oy+wall_h*S+26:.1f}" font-size="12" text-anchor="middle" fill="#444">{w}in</text>')
        x_in += w + STD

    sysname = "Classic" if req.system == System.CLASSIC else "Décor+"
    shelf_part = f", {shelf.name.replace('_',' ')} shelves" if (shelf and shelf_type == "veneer") else ""
    label = f"Elfa {sysname}: {frame.name.replace('_',' ')} frame{shelf_part}"
    if total_usd is not None:
        label += f" - est. ${total_usd:,.2f}"
    out.append(f'<text x="{ox}" y="{oy-20}" font-size="15" font-weight="600" fill="#222">{escape(label)}</text>')
    out.append(f'<text x="{ox}" y="{oy-5}" font-size="11" fill="#666">Front elevation, {wall_w:g}in x {wall_h:g}in wall. Illustrative colors; verify against swatches.</text>')
    out.append("</svg>")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Hyper-realistic rendering
#
# Two layers, deliberately:
# 1. render_hyper_realistic_svg(): a shaded, perspective SVG (gradients,
#    soft shadows, floor/wall depth, hangers, folded stacks) that any MCP
#    client can display with no external service.
# 2. hyper_realistic_image_prompt(): a precise prompt (+ negative prompt)
#    describing THIS layout, for clients/hosts that have an image model.
#    True photorealism needs an image model; the SVG is the no-dependency
#    fallback and the prompt keeps the generated photo faithful to the plan.
# ---------------------------------------------------------------------------

def _shade(hex_color: str, factor: float) -> str:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return hex_color
    rgb = [max(0, min(255, int(int(h[i:i+2], 16) * factor))) for i in (0, 2, 4)]
    return "#" + "".join(f"{v:02X}" for v in rgb)


def hyper_realistic_image_prompt(req: LayoutRequest, frame: Finish,
                                 shelf: Finish | None, shelf_type: str,
                                 total_usd: float | None = None) -> dict:
    sysname = "Elfa Classic" if req.system == System.CLASSIC else "Elfa Décor+"
    secs = []
    for i, s in enumerate(req.sections, 1):
        bits = [f"{s.width_in}-inch wide section"]
        if s.closet_rod:
            bits.append("a closet rod with neatly hung shirts and jackets on slim hangers")
        if s.shelf_count:
            bits.append(f"{s.shelf_count} {shelf_type} shelves ({s.shelf_depth_in}in deep) "
                        "with folded sweaters and storage boxes")
        if s.drawer_count:
            bits.append(f"{s.drawer_count} {s.drawer_style} drawers")
        secs.append(f"section {i}: " + ", ".join(bits))
    shelf_desc = (f", {shelf.name.replace("_", " ")} veneer shelves"
                  if shelf and shelf_type == "veneer" else ", ventilated wire shelves")
    prompt = (
        f"Hyper-realistic interior photograph of a {sysname} closet system by "
        f"The Container Store installed on a {req.wall_width_in:g}in wide x "
        f"{req.wall_height_in:g}in high wall, {frame.name.replace('_', ' ')} "
        f"epoxy-bonded steel top track and hanging standards{shelf_desc}. "
        f"Layout left to right: {'; '.join(secs)}. "
        "Shot straight-on at eye level with a 35mm lens, soft daylight from the "
        "left, realistic shadows, visible wire shelf texture and bracket slots, "
        "tidy real clothes with natural fabric drape, light wood floor, warm "
        "white wall, architectural magazine quality, photorealistic, 8k detail."
    )
    negative = ("illustration, cartoon, CGI render look, distorted proportions, "
                "extra standards, floating shelves, warped hangers, text, "
                "watermark, people, clutter, fisheye")
    return {"prompt": prompt, "negative_prompt": negative,
            "aspect_ratio": "4:3" if req.wall_width_in >= req.wall_height_in else "3:4",
            "estimated_total_usd": total_usd,
            "note": "Feed prompt+negative_prompt to an image model for a true "
                    "photorealistic render; verify component counts against the "
                    "layout, image models can drift."}


def render_hyper_realistic_svg(req: LayoutRequest, frame: Finish,
                               shelf: Finish | None, shelf_type: str,
                               total_usd: float | None = None) -> str:
    """Shaded perspective SVG: depth, gradients, shadows, clothes, stacks."""
    wall_w, wall_h = req.wall_width_in, req.wall_height_in
    n = len(req.sections)
    used = sum(s.width_in for s in req.sections) + STD * (n + 1)
    canvas_in = max(wall_w, used)
    W, H = canvas_in * S + 2 * M, wall_h * S + 2 * M + 36
    ox = oy = M
    off = max(0.0, (wall_w - used) / 2)
    depth = 14  # px of fake perspective depth
    fc, fd, fl = frame.color_hex, _shade(frame.color_hex, 0.72), _shade(frame.color_hex, 1.18)
    sc = shelf.color_hex if shelf else fc
    sd = _shade(sc, 0.78)

    defs = f"""<defs>
<linearGradient id="wallg" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#F4F0E9"/><stop offset="1" stop-color="#E3DCCF"/></linearGradient>
<linearGradient id="floorg" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#B99B78"/><stop offset="1" stop-color="#8A6F52"/></linearGradient>
<linearGradient id="frameg" x1="0" y1="0" x2="1" y2="0">
<stop offset="0" stop-color="{fl}"/><stop offset=".5" stop-color="{fc}"/><stop offset="1" stop-color="{fd}"/></linearGradient>
<linearGradient id="shelfg" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="{_shade(sc,1.15)}"/><stop offset="1" stop-color="{sd}"/></linearGradient>
<filter id="soft" x="-20%" y="-20%" width="140%" height="140%">
<feGaussianBlur stdDeviation="3"/></filter>
{_pattern("meshhr", "mesh", fc)}
{_pattern("wirehr", "ventilated", fc)}
</defs>"""
    X = lambda i: ox + (off + i) * S
    Y = lambda i: oy + i * S
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" '
           f'width="{W:.0f}" height="{H:.0f}" font-family="sans-serif">', defs,
           f'<rect x="{ox-depth}" y="{oy}" width="{canvas_in*S+2*depth:.1f}" height="{wall_h*S:.1f}" fill="url(#wallg)"/>',
           f'<polygon points="{ox-depth},{oy+wall_h*S:.1f} {ox+canvas_in*S+depth:.1f},{oy+wall_h*S:.1f} '
           f'{ox+canvas_in*S+depth+18:.1f},{oy+wall_h*S+34:.1f} {ox-depth-18:.1f},{oy+wall_h*S+34:.1f}" fill="url(#floorg)"/>']
    for fx in range(0, int(canvas_in), 12):  # floor boards
        out.append(f'<line x1="{X(fx):.1f}" y1="{oy+wall_h*S:.1f}" x2="{X(fx)-6:.1f}" '
                   f'y2="{oy+wall_h*S+34:.1f}" stroke="#000" stroke-opacity=".15"/>')

    std_top, std_bot = 4.0, min(4.0 + req.standard_height_in, wall_h - 4.0)
    # drop shadow of whole system
    out.append(f'<rect x="{X(0)+6:.1f}" y="{Y(std_top)+8:.1f}" width="{used*S:.1f}" '
               f'height="{(std_bot-std_top)*S:.1f}" fill="#000" fill-opacity=".18" filter="url(#soft)"/>')
    out.append(f'<rect x="{X(0):.1f}" y="{Y(std_top):.1f}" width="{used*S:.1f}" height="{1.5*S:.1f}" fill="url(#frameg)"/>')
    x_in = 0.0
    for i in range(n + 1):
        out.append(f'<rect x="{X(x_in):.1f}" y="{Y(std_top):.1f}" width="{STD*S}" '
                   f'height="{(std_bot-std_top)*S:.1f}" fill="url(#frameg)"/>')
        for slot in range(int(std_top) + 3, int(std_bot) - 2, 2):  # slot rows
            out.append(f'<rect x="{X(x_in+0.6):.1f}" y="{Y(slot):.1f}" width="{0.8*S:.1f}" '
                       f'height="2.5" fill="#000" fill-opacity=".35"/>')
        if i < n:
            x_in += STD + req.sections[i].width_in

    clothes = ["#5B7C99", "#C9B79C", "#8C6D62", "#A3B18A", "#4A4E69", "#B5654D", "#E8E3D8"]
    x_in = float(STD)
    for s in req.sections:
        w, top, bottom = s.width_in, std_top + 3.0, std_bot
        if s.closet_rod:
            ry = top + 2
            out.append(f'<rect x="{X(x_in):.1f}" y="{Y(ry):.1f}" width="{w*S}" height="{0.7*S:.1f}" rx="3" fill="#C9CDD2"/>')
            gx, k = x_in + 1.6, 0
            while gx + 2.4 < x_in + w:
                c = clothes[k % len(clothes)]
                out.append(f'<path d="M{X(gx+1.1):.1f},{Y(ry+0.7):.1f} l{-1.1*S:.1f},{2.2*S:.1f} '
                           f'h{2.2*S:.1f} Z" fill="none" stroke="#777" stroke-width="1.4"/>')
                out.append(f'<path d="M{X(gx):.1f},{Y(ry+2.9):.1f} h{2.2*S:.1f} '
                           f'l{0.35*S:.1f},{31*S} h{-2.9*S:.1f} Z" fill="{c}" '
                           f'fill-opacity=".92" stroke="{_shade(c,0.7)}" stroke-opacity=".5"/>')
                gx += 3.0; k += 1
            top = ry + 38
        for dd in range(s.drawer_count):
            dy = bottom - 9 * (dd + 1)
            solid = s.drawer_style == "solid" and req.system == System.DECOR_PLUS and shelf
            fill = "url(#shelfg)" if solid else "url(#meshhr)"
            out.append(f'<rect x="{X(x_in)+3:.1f}" y="{Y(dy)+4:.1f}" width="{w*S}" height="{8*S}" fill="#000" fill-opacity=".15" filter="url(#soft)"/>')
            out.append(f'<rect x="{X(x_in):.1f}" y="{Y(dy):.1f}" width="{w*S}" height="{8*S}" fill="{fill}" stroke="{fd}"/>')
            out.append(f'<rect x="{X(x_in+w/2-3):.1f}" y="{Y(dy+1.1):.1f}" width="{6*S}" height="{0.9*S:.1f}" rx="3" fill="#C9CDD2" stroke="#888"/>')
        bottom -= 9 * s.drawer_count
        for j in range(s.shelf_count):
            sy = top + (bottom - top) * (j + 1) / (s.shelf_count + 1)
            fill = "url(#shelfg)" if shelf_type == "veneer" else "url(#wirehr)"
            out.append(f'<polygon points="{X(x_in):.1f},{Y(sy):.1f} {X(x_in+w):.1f},{Y(sy):.1f} '
                       f'{X(x_in+w)+depth:.1f},{Y(sy)+depth*0.55:.1f} {X(x_in)+depth:.1f},{Y(sy)+depth*0.55:.1f}" fill="{sd}"/>')
            out.append(f'<rect x="{X(x_in):.1f}" y="{Y(sy):.1f}" width="{w*S}" height="{1.1*S:.1f}" fill="{fill}" stroke="{fd}"/>')
            # folded stack on the shelf
            sx = x_in + 2
            for layer in range(3):
                c = clothes[(j + layer) % len(clothes)]
                out.append(f'<rect x="{X(sx):.1f}" y="{Y(sy-2.2*(layer+1)):.1f}" width="{7*S}" '
                           f'height="{2*S}" rx="4" fill="{c}" stroke="{_shade(c,0.72)}"/>')
        out.append(f'<text x="{X(x_in+w/2):.1f}" y="{oy+wall_h*S+52:.1f}" font-size="12" '
                   f'text-anchor="middle" fill="#444">{w}in</text>')
        x_in += w + STD

    sysname = "Classic" if req.system == System.CLASSIC else "Décor+"
    label = f"Elfa {sysname} (hyper-realistic style): {frame.name.replace('_',' ')} frame"
    if total_usd is not None:
        label += f" - est. ${total_usd:,.2f}"
    out.append(f'<text x="{ox}" y="{oy-20}" font-size="15" font-weight="600" fill="#222">{escape(label)}</text>')
    out.append(f'<text x="{ox}" y="{oy-5}" font-size="11" fill="#666">Shaded perspective render, '
               f'{wall_w:g}in x {wall_h:g}in wall. Use the image prompt for a photographic render.</text>')
    out.append("</svg>")
    return "\n".join(out)
