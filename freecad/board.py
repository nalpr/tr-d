"""Tray, the four plates (RING, RESHAPE ALLOWED, RESHAPE REFUSED, FORGE), the print chip and the spark."""
import math
from lib import *
from divs import seat_key, key_components, DE_JITTER, Rk
from shapely.geometry import LineString, MultiPolygon

STEP_DIV = {"look": "tidivi", "want": "lodivi", "organize": "odivi", "prepare": "cudivi", "print": "divis", "fail": "de", "give": "odivi-carrier"}


def key_boss(P, name, x, y, heading, z0):
    """A seat boss: the key polygon standing on the plate, top edge chamfered 45° (lead-in)."""
    s = P["seat"]
    key = seat_key(P, name)
    ch = s["boss_chamfer"]
    h = s["boss_h"]
    pieces = [prism2d(key, z0, z0 + h - ch)]
    for g in key_components(P, name):  # chamfer each convex component (n-gon, lug) so no lip overhangs
        pieces.append(hull2d(g, z0 + h - ch, g.buffer(-ch, join_style=2), z0 + h))
    return place(fuse(pieces), x, y, 0, heading)


def round_boss(P, x, y, z0):
    s = P["seat"]
    r = s["round_boss_r"]
    ch = s["boss_chamfer"]
    return fuse([prism2d(strans(round_poly(r), x, y), z0, z0 + s["boss_h"] - ch), hull2d(strans(round_poly(r), x, y), z0 + s["boss_h"] - ch, strans(round_poly(r - ch), x, y), z0 + s["boss_h"])])


def pips(x, y, nx, ny, count, r=0.8):
    tx, ty = -ny, nx
    out = []
    per_row = 4
    for k in range(count):
        row, col = divmod(k, per_row)
        n_in_row = min(per_row, count - row * per_row)
        off = (col - (n_in_row - 1) / 2) * 2.5
        px, py = x - nx * (10.6 + row * 2.5) + tx * off, y - ny * (10.6 + row * 2.5) + ty * off
        out.append(strans(round_poly(r, 6), px, py))
    return out


def ring_plate(P, G, plate):
    """plate = geometry.json plates.{base|allowed|refused}. Returns dict(slab, skin, seats, meta)."""
    pl = P["plate"]
    half = pl["size"] / 2
    z_skin = pl["slab"]
    z_top = pl["slab"] + pl["skin"]
    pts = [(p["x"], p["y"]) for p in plate["outline"]]
    line = LineString(pts + [pts[0]])
    band = line.buffer(P["band_half_width"], cap_style=1, join_style=1, resolution=16)
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    horns = []
    for c in plate["controls"]:
        m = (c["arc_mid"]["x"], c["arc_mid"]["y"])
        t = (c["control"]["x"], c["control"]["y"])
        fx, fy, tx_, ty_ = c["from"]["x"], c["from"]["y"], c["to"]["x"], c["to"]["y"]
        ux, uy = tx_ - fx, ty_ - fy
        L = math.hypot(ux, uy) or 1
        ux, uy = ux / L, uy / L
        horns.append(Polygon([(m[0] + ux * 9.0, m[1] + uy * 9.0), t, (m[0] - ux * 9.0, m[1] - uy * 9.0)]))
    de0 = G["de_law"]["start"]
    limbo = Point(de0["x"], de0["y"]).buffer(11.5, resolution=24)
    area = unary_union([band, *horns, limbo]).intersection(sbox(-half + 2, -half + 2, half - 2, half - 2))
    cuts = []
    # limbo ring line: "touching is not belonging"
    cuts.append(Point(de0["x"], de0["y"]).buffer(9.4, resolution=24).difference(Point(de0["x"], de0["y"]).buffer(8.7, resolution=24)))
    # the locked arc between DeDiVi's two face points (by distance from the seam)
    L = plate["length_mm"]
    f0, f1 = plate["faces"][0]["distance_mm"], plate["faces"][1]["distance_mm"]
    seg = [(p["x"], p["y"]) for i, p in enumerate(plate["outline"]) if f0 + 3.9 <= i / 480 * L <= f1 - 3.9]
    cuts.append(LineString(seg).buffer(0.55, cap_style=2))
    seats = []
    # station seats (7 keyed) + pips
    for st in plate["stations"]:
        tx, ty = st["tangent"]["x"], st["tangent"]["y"]
        nx, ny = -ty, tx
        if (st["x"] - cx) * nx + (st["y"] - cy) * ny < 0:
            nx, ny = -nx, -ny
        heading = math.degrees(math.atan2(ny, nx))
        st["heading"] = heading
        if st["step"] in STEP_DIV:
            seats.append(dict(div=STEP_DIV[st["step"]], step=st["step"], x=st["x"], y=st["y"], heading=heading))
    f = plate["faces"]
    mx, my = (f[0]["x"] + f[1]["x"]) / 2, (f[0]["y"] + f[1]["y"]) / 2
    chord = math.hypot(f[1]["x"] - f[0]["x"], f[1]["y"] - f[0]["y"])
    chord_dir = math.degrees(math.atan2(f[1]["y"] - f[0]["y"], f[1]["x"] - f[0]["x"]))
    rep = [s for s in plate["stations"] if s["step"] == "repeat"][0]
    for st in plate["stations"]:
        px, py = (mx, my) if st["step"] == "repeat" else (st["x"], st["y"])
        nx, ny = math.cos(math.radians(st["heading"])), math.sin(math.radians(st["heading"]))
        for g in pips(px, py, nx, ny, st["index"] + 1):
            cuts.append(g)
    skin_poly = area.difference(unary_union(cuts))
    skin = prism2d(skin_poly, z_skin, z_top)
    bosses = [key_boss(P, s["div"], s["x"], s["y"], s["heading"], z_top) for s in seats]
    bosses += [round_boss(P, f[0]["x"], f[0]["y"], z_top), round_boss(P, f[1]["x"], f[1]["y"], z_top)]
    skin = fuse([skin] + bosses)
    slab = box(-half, half, -half, half, 0, z_skin)
    return dict(slab=slab, skin=skin, seats=seats, lock=dict(a=f[0], b=f[1], chord=chord, mid=(mx, my), dir=chord_dir))


def forge_plate(P, G):
    pl = P["plate"]
    half = pl["size"] / 2
    z0 = pl["slab"]
    z_top = z0 + pl["skin"]
    F = G["forge"]
    ln = P["lane"]
    ly = F["carrier_start"]["y"]  # lane centreline (engine y=40u → mm)
    xcar, xde, xsh = F["carrier_start"]["x"], F["de_post"]["x"], F["shelf"]["x"]
    shw, shh = F["shelf_box_mm"]["halfWidth"], F["shelf_box_mm"]["halfHeight"]
    inner = F["radii_mm"]["de"] + ln["clear"]  # lane half-width: the engine's widest collider + clearance
    wall = ln["wall"]
    x_end = xsh - shw
    x_start = xcar - 12.0
    bay_y = F["de_bay"]["y"]
    bay_w0, bay_w1 = xde - 11.0, xde + 11.0
    bay_bot = bay_y - inner - wall
    floor = unary_union([
        sbox(x_start - wall - 1.0, ly - inner - 3, x_end, ly + inner + 3),
        sbox(bay_w0 - 2, bay_bot - 2, bay_w1 + 2, ly - inner),
        sbox(x_end - 0.01, ly - shh, xsh + shw, ly + shh),
    ]).intersection(sbox(-half + 2, -half + 2, half - 2, half - 2))
    cuts = []
    xb, xa = F["first_carry"]["carrier_stops_at"]["x"], F["second_carry"]["carrier_stops_at"]["x"]
    cuts.append(sbox(xb - 0.35, ly - inner, xb + 0.35, ly + inner))  # BLOCKED here (engine, De in the lane)
    for dx in (-0.9, 0.9):
        cuts.append(sbox(xa + dx - 0.35, ly - inner, xa + dx + 0.35, ly + inner))  # ARRIVED (engine, lane clear)
    skin2d = floor.difference(unary_union(cuts))
    skin = prism2d(skin2d, z0, z_top)
    rib_h = ln["wall_h"]
    ribs = []
    rb = lambda x0, x1, y0, y1: prism2d(sbox(x0, y0, x1, y1), z_top, z_top + rib_h)
    ribs.append(rb(x_start, x_end, ly + inner, ly + inner + wall))
    ribs.append(rb(x_start, bay_w0, ly - inner - wall, ly - inner))
    ribs.append(rb(bay_w1, x_end, ly - inner - wall, ly - inner))
    ribs.append(rb(bay_w0 - wall, bay_w0, bay_bot, ly - inner))
    ribs.append(rb(bay_w1, bay_w1 + wall, bay_bot, ly - inner))
    ribs.append(rb(bay_w0 - wall, bay_w1 + wall, bay_bot, bay_bot + wall))
    ribs.append(rb(x_start - wall, x_start + 0.5, ly - inner - wall, ly + inner + wall))
    # oDivi's shelf (engine collider box) = a solid dock with the carry slot on top
    c = P["chip"]
    dock_h = ln["dock_h"]
    dock = prism2d(sbox(xsh - shw, ly - shh, xsh + shw, ly + shh), z_top, z_top + dock_h)
    slot = box(xsh - (c["foot_w"] / 2 + 0.3), xsh + (c["foot_w"] / 2 + 0.3), ly - (c["foot_t"] / 2 + 0.3), ly + (c["foot_t"] / 2 + 0.3), z_top + dock_h - c["foot_h"] - 0.2, z_top + dock_h + 0.5)
    dock = cut(dock, slot)
    px, py = F["pillar"]["x"], F["pillar"]["y"]
    pw, ph = F["pillar_box_mm"]["halfWidth"], F["pillar_box_mm"]["halfHeight"]
    pillar = prism2d(sbox(px - pw, py - ph, px + pw, py + ph), z0, z_top + ln["pillar_h"])
    seats = [dict(div="odivi-carrier", x=xcar, y=ly, heading=0.0), dict(div="de", x=xde, y=ly, heading=180.0), dict(div="de", x=xde, y=bay_y, heading=180.0, bay=True)]
    bosses = [key_boss(P, s["div"], s["x"], s["y"], s["heading"], z_top) for s in seats]
    skin = fuse([skin, *ribs, dock, pillar, *bosses])
    slab = box(-half, half, -half, half, 0, z0)
    return dict(slab=slab, skin=skin, seats=seats)


def chip(P):
    c = P["chip"]
    w, t, h, fw, ft, fh = c["w"], c["t"], c["h"], c["foot_w"], c["foot_t"], c["foot_h"]
    foot = box(-fw / 2, fw / 2, -ft / 2, ft / 2, 0, fh + 0.2)
    ch = 1.0  # shoulder: 45°+ chamfer from foot size to full body size (no ledge to bridge)
    shoulder = hull([(x, y, fh) for x in (-fw / 2, fw / 2) for y in (-ft / 2, ft / 2)] + [(x, y, fh + ch) for x in (-w / 2, w / 2) for y in (-t / 2, t / 2)])
    body = hull([(-w / 2, -t / 2, fh + ch), (w / 2, -t / 2, fh + ch), (-w / 2, t / 2, fh + ch), (w / 2, t / 2, fh + ch),
                 (-w / 2, -t / 2, fh + h * 0.55), (w / 2, -t / 2, fh + h * 0.55), (-w / 2, t / 2, fh + h * 0.55), (w / 2, t / 2, fh + h * 0.55),
                 (0, -t / 2, fh + h), (0, t / 2, fh + h)])
    s = fuse([foot, shoulder, body])
    win = hull([(-2.4, -9, fh + 8.0), (2.4, -9, fh + 8.0), (0, -9, fh + 11.6), (0, -9, fh + 4.4), (-2.4, 9, fh + 8.0), (2.4, 9, fh + 8.0), (0, 9, fh + 11.6), (0, 9, fh + 4.4)])
    return cut(s, win)  # a print-head diamond (45° roof), printed standing on its foot


def spark(P):
    pts = []
    for k in range(8):
        r = 7.5 if k % 2 == 0 else 2.5
        a = math.radians(90 + k * 45)
        pts.append((r * math.cos(a), r * math.sin(a)))
    return prism2d(Polygon(pts), 0, 3.0)
