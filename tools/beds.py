"""Lay the parts out on 220x220 beds (Ender-3 V3 KE) and write one 3MF per print job, each object carrying its filament colour.
Beds: 1 frame · 2-5 one plate each (slab + colour skin as two objects) · 6 divs + tokens. STLs stay per piece in out/stl."""
import json, os, zipfile, numpy as np, trimesh
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
meta = json.load(open(f"{ROOT}/build/parts.json"))["parts"]
BED = 220.0
os.makedirs(f"{ROOT}/out/beds", exist_ok=True)
load = lambda n: trimesh.load(f"{ROOT}/out/stl/{n}.stl")


def center_xy(m, x, y, z=0.0):
    m = m.copy()
    b = m.bounds
    m.apply_translation([x - (b[0][0] + b[1][0]) / 2, y - (b[0][1] + b[1][1]) / 2, z - b[0][2]])
    return m


def write_3mf(path, objs):
    """objs: [(name, trimesh, '#rrggbb')] with positions already on the bed."""
    cols = sorted({c for _, _, c in objs})
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>',
           '<basematerials id="1">' + "".join(f'<base name="{c}" displaycolor="{c.upper()}FF"/>' for c in cols) + "</basematerials>"]
    items = []
    for i, (name, m, c) in enumerate(objs, 2):
        v = "".join(f'<vertex x="{x:.5f}" y="{y:.5f}" z="{z:.5f}"/>' for x, y, z in m.vertices)
        t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{d}"/>' for a, b, d in m.faces)
        xml.append(f'<object id="{i}" name="{name}" type="model" pid="1" pindex="{cols.index(c)}"><mesh><vertices>{v}</vertices><triangles>{t}</triangles></mesh></object>')
        items.append(f'<item objectid="{i}"/>')
    xml.append("</resources><build>" + "".join(items) + "</build></model>")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/3dmodel.model", "".join(xml))


beds = {}
beds["bed-1-frame"] = [("frame", center_xy(load("frame"), 110, 110), meta["frame"]["color"])]
for key in ("ring", "reshape-allowed", "reshape-refused", "forge"):
    slab = center_xy(load(f"plate-{key}-slab"), 110, 110)
    skin_raw = load(f"plate-{key}-skin")
    skin = skin_raw.copy()
    # keep the skin registered over the slab: same xy as in the model, sitting on top of the slab
    sb = meta[f"plate-{key}-slab"]
    skin.apply_translation([110, 110, sb["bbox_mm"][2]])
    n = {"ring": 2, "reshape-allowed": 3, "reshape-refused": 4, "forge": 5}[key]
    beds[f"bed-{n}-plate-{key}"] = [(f"plate-{key}-slab", slab, meta[f"plate-{key}-slab"]["color"]), (f"plate-{key}-skin", skin, meta[f"plate-{key}-skin"]["color"])]
# divs + tokens: shelf packing
names = ["div-tidivi", "div-lodivi", "div-dedivi", "div-cudivi", "div-de", "div-odivi", "div-odivi-carrier", "div-divis", "chip-print", "token-spark"]
GAP = 6.0
x = y = GAP + 6
rowh = 0
objs = []
for n in names:
    m = load(n)
    w, d = m.extents[0], m.extents[1]
    if x + w > BED - 8:
        x = GAP + 6
        y += rowh + GAP
        rowh = 0
    objs.append((n, center_xy(m, x + w / 2, y + d / 2), meta[n]["color"]))
    x += w + GAP
    rowh = max(rowh, d)
beds["bed-6-divs-and-tokens"] = objs
json_out = {}
for k, o in beds.items():
    write_3mf(f"{ROOT}/out/beds/{k}.3mf", o)
    lo = np.min([m.bounds[0] for _, m, _ in o], 0)
    hi = np.max([m.bounds[1] for _, m, _ in o], 0)
    assert lo[0] >= 0 and lo[1] >= 0 and hi[0] <= BED and hi[1] <= BED, (k, lo, hi)
    json_out[k] = [dict(name=n, color=c, min=m.bounds[0].round(2).tolist(), max=m.bounds[1].round(2).tolist()) for n, m, c in o]
    print(k, "fits the 220 bed:", lo[:2].round(1), hi[:2].round(1))
json.dump(json_out, open(f"{ROOT}/build/beds.json", "w"), indent=1)
