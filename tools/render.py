"""Software renderer (no GL needed): painter's algorithm + flat shading over the real STLs. Saves PNGs to /workspace/tr-d-shots."""
import json, math, os, sys
import numpy as np, trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/workspace/tr-d-shots"
os.makedirs(OUT, exist_ok=True)
meta = json.load(open(f"{ROOT}/build/parts.json"))
G = json.load(open(f"{ROOT}/build/geometry.json"))
for _k, _v in meta["parts"].items():
    if _v["color"] == "#1c1f26": _v["color"] = "#3b4254"  # render-only: charcoal reads on the dark backdrop
BG = "#0b0d12"


def load(name):
    m = trimesh.load(f"{ROOT}/out/stl/{name}.stl")
    return m


def rotz(m, deg):
    m = m.copy()
    m.apply_transform(trimesh.transformations.rotation_matrix(math.radians(deg), [0, 0, 1]))
    return m


def hexrgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def draw(items, az, el, path, size=(9, 9), title=None, zoom=1.0, center=None, ortho=True, cam_dist=None, labels=None, extra=None):
    """items: list of (mesh, hexcolor). Camera: azimuth/elevation (deg)."""
    a, e = math.radians(az), math.radians(el)
    fwd = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])  # from target to camera
    up = np.array([0, 0, 1.0])
    right = np.cross(up, fwd); right /= np.linalg.norm(right)
    upv = np.cross(fwd, right)
    light = np.array([0.35, -0.55, 0.8]); light /= np.linalg.norm(light)
    polys, cols, depth, layers = [], [], [], []
    items = [(it[0], it[1], it[2] if len(it) > 2 else 2) for it in items]
    allv = np.vstack([it[0].vertices for it in items])
    c = allv.mean(0) if center is None else np.array(center)
    for m, color, layer in items:
        v = m.vertices - c
        tri = v[m.faces]
        n = m.face_normals
        shade = np.clip(n @ light, 0, 1) * 0.65 + 0.35
        shade = shade * (0.85 + 0.15 * np.clip(n @ fwd, 0, 1))
        base = hexrgb(color)
        for t, s, nn in zip(tri, shade, n):
            if nn @ fwd < -0.02:
                continue
            xy = np.stack([t @ right, t @ upv], 1)
            polys.append(xy)
            cols.append(np.clip(base * s, 0, 1))
            depth.append((t @ fwd).mean()); layers.append(layer)
    order = np.lexsort((np.array(depth), np.array(layers)))
    _xy = np.vstack(polys); _w = _xy[:, 0].max() - _xy[:, 0].min() + 6; _h = _xy[:, 1].max() - _xy[:, 1].min() + 6
    size = (size[0], max(2.5, size[0] * _h / _w + 0.5)) if zoom == 1.0 else size
    fig, ax = plt.subplots(figsize=size, dpi=140)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    pc = PolyCollection([polys[i] for i in order], facecolors=[cols[i] for i in order], edgecolors=[cols[i] for i in order], linewidths=0.25, antialiaseds=False)
    ax.add_collection(pc)
    allxy = np.vstack(polys)
    mx = np.abs(allxy).max() / zoom
    ax.set_xlim(allxy[:, 0].min() - 3, allxy[:, 0].max() + 3) if zoom == 1.0 else ax.set_xlim(-mx, mx)
    ax.set_ylim(allxy[:, 1].min() - 3, allxy[:, 1].max() + 3) if zoom == 1.0 else ax.set_ylim(-mx, mx)
    ax.set_aspect("equal")
    ax.axis("off")
    if extra:
        extra(ax, right, upv, c); ax.set_xlim(-116, 116); ax.set_ylim(-116, 116); size = None
    if title:
        fig.text(0.03, 0.965, title, color="#9be31a", fontsize=11, family="monospace", va="top")
    fig.savefig(path, facecolor=BG, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    print("wrote", path, len(polys), "polys")


def assembled(plate_name):
    items = []
    asm = {a["plate"]: a for a in meta["assembly"]}
    a = asm[plate_name]
    fl = meta["floor"]
    tray = load("frame")
    items.append((tray, meta["parts"]["frame"]["color"], 0))
    pn = {"ring": "ring", "reshape-allowed": "reshape-allowed", "reshape-refused": "reshape-refused", "forge": "forge"}[plate_name]
    for part in ("slab", "skin"):
        m = load(f"plate-{pn}-{part}")
        m.apply_translation([0, 0, fl + meta["parts"][f"plate-{pn}-{part}"]["zmin_model"]])
        items.append((m, meta["parts"][f"plate-{pn}-{part}"]["color"], 0 if part == "slab" else 1))
    for s in a["seats"]:
        m = load(f"div-{s['div']}")
        m = rotz(m, s["heading"] - 90)
        m.apply_translation([s["x"], s["y"], s["z"]])
        items.append((m, meta["parts"][f"div-{s['div']}"]["color"], 2))
    if a["lock"]:
        m = load("div-dedivi")
        m = rotz(m, a["lock"]["heading"])
        # bar centre is at the chord midpoint; front faces outward
        m.apply_translation([a["lock"]["x"], a["lock"]["y"], meta["zp"]])
        items.append((m, meta["parts"]["div-dedivi"]["color"], 2))
    return items



FL, ZP = meta["floor"], meta["zp"]
col = lambda n: meta["parts"][n]["color"]
def at(name, x, y, heading, z=None, dz=0.0):
    m = rotz(load(name), heading - 90)
    m.apply_translation([x, y, (ZP if z is None else z) + dz])
    return m

def pose(plate_name, only=None, dzs=None, plate_dz=(0, 0, 0)):
    """assembled('plate') items with optional exploded z offsets. plate_dz = (frame, slab, skin)."""
    out = []
    for m, c, layer in assembled(plate_name):
        out.append((m, c, layer))
    return out

def hero():
    items = assembled("ring")
    # De moves to the limbo pad (touching is not belonging); spark on LOOK
    items = [it for it in items if not np.allclose(it[0].bounds.mean(0)[:2], (-50, 0), atol=6)] if False else items
    return items

def ring_scene(de_in_limbo=True):
    items = []
    a = {x["plate"]: x for x in meta["assembly"]}["ring"]
    for m, c, l in assembled("ring")[:3]: items.append((m, c, l))
    for s in a["seats"]:
        if s["div"] == "de" and de_in_limbo:
            items.append((at("div-de", 0, 0, 180), col("div-de"), 2)); continue
        items.append((at(f"div-{s['div']}", s["x"], s["y"], s["heading"]), col(f"div-{s['div']}"), 2))
    L = a["lock"]
    m = rotz(load("div-dedivi"), L["heading"]); m.apply_translation([L["x"], L["y"], meta["zp"]]); items.append((m, col("div-dedivi"), 2))
    sp = load("token-spark"); sp.apply_translation([22, 22, 0.8]); items.append((sp, col("token-spark"), 1))
    return items

def forge_scene(state):
    items = assembled("forge")[:3]
    skin = items[2][0]; z_dock = skin.bounds[1][2]
    F = G["forge"]
    if state == "blocked":
        items.append((at("div-odivi-carrier", F["first_carry"]["carrier_stops_at"]["x"], -8, 0), col("div-odivi-carrier"), 2))
        items.append((at("div-de", F["de_post"]["x"], F["de_post"]["y"], 180), col("div-de"), 2))
    else:
        items.append((at("div-odivi-carrier", F["second_carry"]["carrier_stops_at"]["x"], -8, 0), col("div-odivi-carrier"), 2))
        items.append((at("div-de", F["de_bay"]["x"], F["de_bay"]["y"], 180), col("div-de"), 2))
    ch = load("chip-print"); ch.apply_translation([F["shelf"]["x"], F["shelf"]["y"], z_dock - P_CHIP_FOOT - 0.2]); items.append((ch, col("chip-print"), 2))
    return items

import json as _j
P = _j.load(open(f"{ROOT}/params.json")); P_CHIP_FOOT = P["chip"]["foot_h"]

def exploded():
    items = []
    a = {x["plate"]: x for x in meta["assembly"]}["ring"]
    base = assembled("ring")
    for (m, c, l), dz in zip(base[:3], (0, 14, 28)):
        m = m.copy(); m.apply_translation([0, 0, dz]); items.append((m, c, l))
    for s in a["seats"]:
        m = at(f"div-{s['div']}", s["x"], s["y"], s["heading"], dz=52); items.append((m, col(f"div-{s['div']}"), 2))
    L = a["lock"]; m = rotz(load("div-dedivi"), L["heading"]); m.apply_translation([L["x"], L["y"], meta["zp"] + 74]); items.append((m, col("div-dedivi"), 2))
    sp = load("token-spark"); sp.apply_translation([22, 22, 0.8 + 40]); items.append((sp, col("token-spark"), 1))
    return items

def trio():
    items = []
    for k, (plate, off) in enumerate((("ring", -175), ("reshape-allowed", 0), ("reshape-refused", 175))):
        for m, c, l in assembled(plate):
            m = m.copy(); m.apply_translation([off, 0, 0]); items.append((m, c, l))
    return items

def bed_items(name):
    s = trimesh.load(f"{ROOT}/out/beds/{name}.3mf")
    items = []
    for n, g in s.geometry.items():
        layer = 0 if n.endswith("slab") or n == "frame" else 1 if n.endswith("skin") else 2
        items.append((g, col(n), layer))
    return items

def bedrect(ax, right, upv, c):
    import matplotlib.patches as mp
    pts = np.array([[0, 0, 0], [220, 0, 0], [220, 220, 0], [0, 220, 0]]) - c
    xy = np.stack([pts @ right, pts @ upv], 1)
    ax.add_patch(mp.Polygon(xy, closed=True, fill=False, edgecolor="#3a4252", linewidth=1.2))

if __name__ == "__main__":
    O = OUT
    draw(ring_scene(), 35, 36, f"{O}/01-hero-ring-assembled.png", title="tr-d  /  RING  -  De waits in limbo, the spark on LOOK", zoom=1.0)
    draw(ring_scene(), 270, 89.5, f"{O}/02-ring-topdown.png", title="tr-d  /  RING top view: seats from the engine's PathMetric.sample")
    draw(trio(), 270, 52, f"{O}/03-reshape-trio.png", size=(14, 6), title="base  |  reshape ALLOWED (engine: accepted)  |  reshape REFUSED (engine: relationship)")
    draw(trio(), 270, 89.5, f"{O}/03b-reshape-trio-topdown.png", size=(14, 5), title="DeDiVi's bridge: 18.33 mm | 18.33 mm | refused plate pegs at 16.05 mm")
    draw(forge_scene("blocked"), 282, 38, f"{O}/04-forge-first-carry-blocked.png", size=(11, 7), title="FORGE  -  first carry stops at x = -10.0 mm: carrier x de")
    draw(forge_scene("arrived"), 282, 38, f"{O}/05-forge-second-carry-arrived.png", size=(11, 7), title="FORGE  -  De moved to the bay, carrier arrives at the shelf, x = 48.0 mm")
    draw(exploded(), 35, 24, f"{O}/06-exploded.png", size=(10, 12), title="tr-d exploded: frame / slab / colour skin / divs / DiViS' lock")
    # divs lineup + one render per piece
    names = ["lodivi", "tidivi", "dedivi", "odivi", "odivi-carrier", "cudivi", "de", "divis"]
    items, x = [], 0
    for n in names:
        m = load(f"div-{n}"); b = m.bounds; m.apply_translation([x - b[0][0], -(b[0][1] + b[1][1]) / 2, 0]); items.append((m, col(f"div-{n}"), 2)); x += m.extents[0] + 8
    draw(items, 270, 12, f"{O}/07-divs-lineup.png", size=(14, 4), title="the divs: geometric, no hands, no legs, one colour each")
    os.makedirs(f"{O}/pieces", exist_ok=True)
    for n in names + []:
        m = load(f"div-{n}"); draw([(m, col(f"div-{n}"), 2)], 40, 22, f"{O}/pieces/{n}.png", size=(4, 4.6), title=n)
    for n in ("chip-print", "token-spark"):
        draw([(load(n), col(n), 2)], 40, 28, f"{O}/pieces/{n}.png", size=(4, 4), title=n)
    # beds: as printed on the bed
    for b in ("bed-1-frame", "bed-2-plate-ring", "bed-3-plate-reshape-allowed", "bed-4-plate-reshape-refused", "bed-5-plate-forge", "bed-6-divs-and-tokens"):
        items = bed_items(b)
        draw(items, 270, 89.9, f"{O}/{b.replace('bed-', 'bed-')}-topdown.png", size=(6.2, 6.2), center=(110, 110, 0), zoom=1.0 if False else 1.0, title=b + "  (220 x 220 mm bed)", extra=bedrect)
