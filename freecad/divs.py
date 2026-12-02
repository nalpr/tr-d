"""The Divis, in Nima's geometry: faceted, a bit scary, no hands or legs, one colour each, supportless.
Every piece: flat bottom with a keyed pocket (clearance-fitted to its plate boss), +Y is the front."""
import math
from lib import *

DE_JITTER = [1.0, 0.9, 1.04, 0.86, 1.0, 0.93, 1.03]


def Rk(Rb, n):
    return Rb - 2.4 / math.cos(math.pi / n)


def seat_key(P, name):
    d = P["divs"][name]
    s = P["seat"]
    return key_polygon(d["n"], Rk(d["Rb"], d["n"]), DE_JITTER if name == "de" else None, s["lug_w"], s["lug_out"])


def key_components(P, name):
    d = P["divs"][name]
    s = P["seat"]
    R = Rk(d["Rb"], d["n"])
    pg = Polygon([(x, y) for x, y, _ in ngon(d["n"], R, jitter=DE_JITTER if name == "de" else None)])
    top = max(y for x, y in pg.exterior.coords)
    lug = sbox(-s["lug_w"] / 2, top - 1.0, s["lug_w"] / 2, top + s["lug_out"])
    return [pg.convex_hull, lug]


def pocket_cutter(P, key):
    s = P["seat"]
    c = s["clearance"]
    pk = key.buffer(c, join_style=2)
    ent = hull2d(key.buffer(c + s["entrance_chamfer"] + 0.6, join_style=2), -0.6, pk, s["entrance_chamfer"])
    return fuse([prism2d(pk, -0.6, s["pocket_depth"]), ent])


def spike(cx, cy, cz, base_r, tip, n=3, rot=0.0):
    pts = [(cx + base_r * math.cos(math.radians(rot + k * 360 / n)), cy + base_r * math.sin(math.radians(rot + k * 360 / n)), cz) for k in range(n)]
    return hull(pts + [tip])


def lodivi(P):
    Rb = P["divs"]["lodivi"]["Rb"]
    body = hull(ngon(9, Rb, 0) + ngon(9, Rb + 0.7, 7) + ngon(9, 8.0, 18))
    parts = [body]
    for k in range(9):  # the crown of desire: nine spikes, leaning out (<= 20 deg from vertical)
        a = math.radians(90 + 20 + k * 40)
        r0, r1 = 6.6, 11.2
        base = [(r0 * math.cos(a) + 2.0 * math.cos(a + 1.5708) * s, r0 * math.sin(a) + 2.0 * math.sin(a + 1.5708) * s, 17.0) for s in (-1, 1)]
        base.append((7.6 * math.cos(a), 7.6 * math.sin(a), 17.0))
        tall = 31.5 if k % 3 == 0 else 28.0
        parts.append(hull(base + [(r1 * math.cos(a), r1 * math.sin(a), tall)]))
    s = fuse(parts)
    zc, h, w, y0, y1 = 8.6, 5.0, 5.0, 3.0, 13.0
    k = 1.25  # roof rises 1.25 mm per mm outward (51 deg): self-supporting
    mouth = hull([(-w, y0, zc), (w, y0, zc), (0, y0, zc + h), (0, y0, zc - h),
                  (-(w + (y1 - y0) * 0.8), y1, zc), (w + (y1 - y0) * 0.8, y1, zc), (0, y1, zc + h + (y1 - y0) * k), (0, y1, zc - h - (y1 - y0) * k)])
    s = cut(s, mouth)
    for x in (-3.8, 3.8):
        s = cut(s, cone_cut((x, 9.7, 14.6), (0, -1, 0), 3.4, 2.3))
    return s


def tidivi(P):
    stem = hull(ngon(8, 9.2, 0) + ngon(8, 8.6, 6))
    head = hull(ngon(8, 8.6, 6) + ngon(8, 12.4, 14) + ngon(8, 12.4, 19) + ngon(8, 8.0, 26) + ngon(8, 3.0, 31))
    s = fuse([stem, head])
    s = cut(s, cone_cut((0, 12.6, 16.5), (0, -1, 0), 6.5, 4.3))  # the one big eye (cone wall 56 deg: self-supporting)
    for sx in (-1, 1):  # two antenna thorns, leaning out
        s = fuse([s, hull([(sx * 4.5, -1, 26), (sx * 4.5, 1.5, 26), (sx * 7.5, 0, 26), (sx * 9.5, 0.2, 37)])])
    return s


def dedivi(P, c):
    """ONE rigid body, TWO pegs `c` mm apart (the engine's chord between DeDiVi's two face points)."""
    half = c / 2.0
    L = lambda sx: hull([(sx * (half + 5.0), -6.2, 0), (sx * (half + 5.0), 6.2, 0), (sx * (half - 4.0), -6.2, 0), (sx * (half - 4.0), 6.2, 0),
                         (-sx * 0.3, -1.6, 30), (-sx * 0.3, 1.6, 30), (sx * 1.0, -1.6, 30), (sx * 1.0, 1.6, 30)])
    s = fuse([L(-1), L(1)])  # two triangular masses leaning together, a triangular void between them, a flat 2 mm ridge at 30 mm
    s = fuse([s, hull([(-0.8, -1.2, 30.0), (0.8, -1.2, 30.0), (-0.8, 1.2, 30.0), (0.8, 1.2, 30.0), (0, 0, 42.0)])])  # the crest sits on the ridge
    for sx in (-1, 1):  # two faces: front = big angry cones, back = small deep ones
        x0 = sx * (half + 1.0)
        s = cut(s, cone_cut((x0, 6.0, 8.0), (0, -1, 0), 3.4, 2.2))
        s = cut(s, cone_cut((x0, -6.0, 8.0), (0, 1, 0), 2.6, 1.7))
    return s


def odivi(P):
    s = fuse([hull(ngon(4, 10.2, 0) + ngon(4, 10.2, 16)), hull(ngon(4, 8.4, 16) + ngon(4, 8.4, 24))])
    for sx in (-1, 1):
        s = fuse([s, spike(sx * 4.1, 0.0, 24.0, 2.4, (sx * 4.9, 0.0, 34.0), n=4, rot=45)])
    for z in (4.6, 10.4):  # compartments, bridged at 3.2 mm
        for x in (-3.8, 0.0, 3.8):
            s = cut(s, box(x - 1.6, x + 1.6, -12, 12, z, z + 3.2))
    return s


def carrier(P):
    s = hull(ngon(10, 8.8, 0) + ngon(10, 10.2, 8) + ngon(10, 8.6, 15) + ngon(10, 7.2, 19))
    snout = hull([(-3.2, 6.4, 2.3), (3.2, 6.4, 2.3), (-3.2, 6.4, 11), (3.2, 6.4, 11), (-1.8, 8.6, 6.4), (1.8, 8.6, 6.4), (-1.8, 8.6, 11), (1.8, 8.6, 11)])  # a brow inside the engine's 8.8 mm collider circle
    s = fuse([s, snout])
    c = P["chip"]
    # the saddle slot on the back: the print's foot drops in here and is carried
    s = cut(s, box(-(c["foot_w"] / 2 + 0.3), c["foot_w"] / 2 + 0.3, -(c["foot_t"] / 2 + 0.3), c["foot_t"] / 2 + 0.3, 19 - c["foot_h"] - 0.2, 19.5))
    for x in (-4.2, 4.2):
        s = cut(s, cone_cut((x, 10.2, 12.2), (0, -1, 0), 3.4, 2.3))
    return s


def cudivi(P):
    s = hull(ngon(5, 9.6, 0) + ngon(5, 10.2, 8) + ngon(5, 7.4, 17))
    s = fuse([s, hull([(-1.2, 2.5, 15), (1.2, 2.5, 15), (-1.2, -6.0, 15), (1.2, -6.0, 15), (-1.2, -5.5, 33), (1.2, -5.5, 33)])])  # dorsal fin
    for sx in (-1, 1):  # pectoral fins: rooted in the body, 51 deg undersides
        s = fuse([s, hull([(sx * 6.0, -1.5, 4.3), (sx * 6.0, 2.5, 4.3), (sx * 6.0, -1.5, 15.0), (sx * 6.0, 2.5, 15.0), (sx * 14.8, 0.5, 15.2)])])
    # the chomp line: a V groove with a 51 deg roof (self-supporting)
    y0, y1, zc, h = 3.6, 12.0, 9.0, 3.2
    k = 1.25
    s = cut(s, hull([(-6.4, y0, zc), (6.4, y0, zc), (-6.4, y0, zc + h), (6.4, y0, zc + h), (-6.4, y1, zc + h + (y1 - y0) * k), (6.4, y1, zc + h + (y1 - y0) * k),
                     (-6.4, y1, zc - 2 - (y1 - y0)), (6.4, y1, zc - 2 - (y1 - y0)), (-6.4, y0, zc - 2), (6.4, y0, zc - 2)]))
    return s


def de(P):
    Rb = 9.2
    j = DE_JITTER
    a = hull(ngon(7, Rb, 0, jitter=j) + ngon(7, Rb + 0.4, 9, jitter=j))
    b = hull(ngon(7, Rb + 0.4, 9, jitter=j) + ngon(7, 8.0, 18, dx=2.6, dy=1.2, jitter=j, rot=9))  # the crooked axis
    c = hull(ngon(7, 8.0, 18, dx=2.6, dy=1.2, jitter=j, rot=9) + ngon(7, 5.6, 26, dx=-1.4, dy=2.2, jitter=j, rot=-14))
    s = fuse([a, b, c])
    s = cut(s, hull([(-3.0, 9.8, 16.6), (14, 9.8, 16.6), (-3.0, 9.8, 11.0), (14, 9.8, 11.0), (-3.0, 6.6, 12.6), (14, 6.6, 12.6), (-3.0, 14, 20.4), (14, 14, 20.4), (-3.0, 14, 8.0), (14, 14, 8.0)]))  # an interrupted groove
    for (bx, by, tx, ty, th) in ((-3.8, 3.4, -4.6, 5.6, 8.5), (1.0, 3.4, 1.9, 5.4, 6.0)):  # mismatched stalk eyes, rooted on the crooked top
        base = (bx, by, 26.0)
        tip = (tx, ty, 26.0 + th)
        stalk = hull([(base[0] + dx, base[1] + dy, base[2]) for dx in (-1.1, 1.1) for dy in (-1.1, 1.1)] + [(tip[0] + dx, tip[1] + dy, tip[2]) for dx in (-1.1, 1.1) for dy in (-1.1, 1.1)])
        eye = hull([(tip[0] - 2.4, tip[1], tip[2] + 1.2), (tip[0] + 2.4, tip[1], tip[2] + 1.2), (tip[0], tip[1] - 2.4, tip[2] + 1.2), (tip[0], tip[1] + 2.4, tip[2] + 1.2), (tip[0], tip[1], tip[2] + 4.4), (tip[0], tip[1], tip[2] - 2.2)])
        s = fuse([s, stalk, eye])
    return s


def divis(P):
    # an isometric cube with one eye and a print slot (Seven Monsters / glyph lineage)
    s = hull(ngon(6, 9.2, 0) + ngon(6, 9.6, 6) + ngon(6, 9.6, 22) + ngon(6, 4.2, 29))
    s = cut(s, cone_cut((0, 9.3, 17.6), (0, -1, 0), 5.3, 3.5))
    s = cut(s, box(-4.2, 4.2, 4.0, 14, 5.2, 7.2))  # the print slot: a bridged 8.4 mm mouth
    for k in (1, 3):  # two small horns at the cube's back corners
        a = math.radians(90 - 180 / 6 + k * 60 + 90)
        s = fuse([s, spike(5.4 * math.cos(a), 5.4 * math.sin(a), 22.0, 1.8, (7.2 * math.cos(a), 7.2 * math.sin(a), 33.0), n=3)])
    return s


BUILD = {"lodivi": lodivi, "tidivi": tidivi, "odivi": odivi, "odivi-carrier": carrier, "cudivi": cudivi, "de": de, "divis": divis}


def finish(P, name, c=None):
    """Body (+ keyed pocket cut). DeDiVi gets two round pockets at the engine-derived chord."""
    s = P["seat"]
    if name == "dedivi":
        body = dedivi(P, c)
        rp = round_poly(s["round_boss_r"]).buffer(s["clearance"])
        ent = round_poly(s["round_boss_r"] + s["clearance"] + s["entrance_chamfer"] + 0.6)
        ent2 = round_poly(s["round_boss_r"] + s["clearance"])
        cutters = []
        for sx in (-1, 1):
            cutters += [prism2d(strans(rp, sx * c / 2, 0), -0.6, s["pocket_depth"]), hull2d(strans(ent, sx * c / 2, 0), -0.6, strans(ent2, sx * c / 2, 0), s["entrance_chamfer"])]
        return cut(body, *cutters)
    body = BUILD[name](P)
    key = seat_key(P, name)
    return cut(body, pocket_cutter(P, key))
