"""tr-d generator (run: freecadcmd freecad/build.py). Inputs: params.json + build/geometry.json (from tools/derive.ts,
i.e. the real final-beast engine). Outputs: freecad/tr-d.FCStd, out/stl/*.stl, out/3mf/*.3mf, build/parts.json."""
import json, os, sys, math, time
HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd() + "/freecad"
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import FreeCAD as App, Part, Mesh, MeshPart
from FreeCAD import Vector as V
from lib import *
import divs as D
import board as B

t0 = time.time()
P = json.load(open(f"{ROOT}/params.json"))
G = json.load(open(f"{ROOT}/build/geometry.json"))
os.makedirs(f"{ROOT}/out/stl", exist_ok=True)
os.makedirs(f"{ROOT}/out/3mf", exist_ok=True)
doc = App.newDocument("tr_d")

# ---------------------------------------------------------------- parameters (Spreadsheet) + parametric frame
sh = doc.addObject("Spreadsheet::Sheet", "Params")
rows = [("plate_size", P["plate"]["size"]), ("plate_thick", P["plate"]["slab"] + P["plate"]["skin"]), ("tray_clear", P["tray"]["clearance"]),
        ("tray_wall", P["tray"]["wall"]), ("tray_floor", P["tray"]["floor"]), ("tray_rim", P["tray"]["rim_above_floor"]), ("notch_w", P["tray"]["notch_w"]), ("notch_floor", P["tray"]["notch_floor"]),
        ("seat_clear", P["seat"]["clearance"]), ("scale_mm_per_unit", P["scale_mm_per_unit"])]
for i, (k, v) in enumerate(rows, 1):
    sh.set(f"A{i}", k)
    sh.set(f"B{i}", str(v))
    sh.setAlias(f"B{i}", k)
doc.recompute()
outer = doc.addObject("Part::Box", "TrayOuter")
outer.setExpression("Length", "Params.plate_size + 2 * (Params.tray_clear + Params.tray_wall)")
outer.setExpression("Width", "Params.plate_size + 2 * (Params.tray_clear + Params.tray_wall)")
outer.setExpression("Height", "Params.tray_floor + Params.tray_rim")
outer.setExpression(".Placement.Base.x", "-(Params.plate_size + 2 * (Params.tray_clear + Params.tray_wall)) / 2")
outer.setExpression(".Placement.Base.y", "-(Params.plate_size + 2 * (Params.tray_clear + Params.tray_wall)) / 2")
pocket = doc.addObject("Part::Box", "TrayPocket")
pocket.setExpression("Length", "Params.plate_size + 2 * Params.tray_clear")
pocket.setExpression("Width", "Params.plate_size + 2 * Params.tray_clear")
pocket.setExpression("Height", "Params.tray_rim + 1")
pocket.setExpression(".Placement.Base.x", "-(Params.plate_size + 2 * Params.tray_clear) / 2")
pocket.setExpression(".Placement.Base.y", "-(Params.plate_size + 2 * Params.tray_clear) / 2")
pocket.setExpression(".Placement.Base.z", "Params.tray_floor")
notch = doc.addObject("Part::Box", "TrayNotchX")
notch.setExpression("Length", "Params.plate_size")
notch.setExpression("Width", "Params.notch_w")
notch.setExpression("Height", "Params.tray_rim + 1")
notch.setExpression(".Placement.Base.x", "-Params.plate_size / 2")
notch.setExpression(".Placement.Base.y", "-Params.notch_w / 2")
notch.setExpression(".Placement.Base.z", "Params.tray_floor")
tray_cut = doc.addObject("Part::Cut", "TrayBody")
tray_cut.Base = outer
tray_cut.Tool = pocket
doc.recompute()
# the finger notches go through the rim at +x/-x only: a second box wide enough to reach the rim walls
notch2 = doc.addObject("Part::Box", "TrayNotchWide")
notch2.setExpression("Length", "Params.plate_size + 2 * (Params.tray_clear + Params.tray_wall) + 2")
notch2.setExpression("Width", "Params.notch_w")
notch2.setExpression("Height", "Params.tray_rim + 1")
notch2.setExpression(".Placement.Base.x", "-(Params.plate_size + 2 * (Params.tray_clear + Params.tray_wall) + 2) / 2")
notch2.setExpression(".Placement.Base.y", "-Params.notch_w / 2")
notch2.setExpression(".Placement.Base.z", "Params.notch_floor")
tray_final = doc.addObject("Part::Cut", "Frame")
tray_final.Base = tray_cut
tray_final.Tool = notch2
doc.recompute()
tray_shape = tray_final.Shape.copy()

# ---------------------------------------------------------------- parts
parts = []  # dict(name, shape, color, group, note, print_rot)


def add(name, shape, color, group, note="", rot=None, obj_label=None):
    parts.append(dict(name=name, shape=shape, color=P["colors"][color], group=group, note=note, rot=rot))


add("frame", tray_shape, "charcoal", "frame", "open frame: one plate sits inside it, swap plates by the finger notches")

plates = {}
for key, pname, skin_color in (("base", "ring", "white"), ("allowed", "reshape-allowed", "acid"), ("refused", "reshape-refused", "red")):
    r = B.ring_plate(P, G, G["plates"][key])
    plates[pname] = r
    add(f"plate-{pname}-slab", r["slab"], "charcoal", f"plate-{pname}", "charcoal base layer, 0.8 mm")
    add(f"plate-{pname}-skin", r["skin"], skin_color, f"plate-{pname}", "colour layer 0.6 mm + seat bosses (change filament at layer 5 of 0.2)")
fr = B.forge_plate(P, G)
plates["forge"] = fr
add("plate-forge-slab", fr["slab"], "charcoal", "plate-forge", "charcoal base layer, 0.8 mm")
add("plate-forge-skin", fr["skin"], "magenta", "plate-forge", "colour layer + lane ribs + dock + seat bosses")

base_lock = plates["ring"]["lock"]
colors = {"lodivi": "red", "tidivi": "blue", "dedivi": "purple", "odivi": "orange", "odivi-carrier": "green", "cudivi": "teal", "de": "beige", "divis": "white"}
for name in ["lodivi", "tidivi", "odivi", "odivi-carrier", "cudivi", "de", "divis"]:
    add(f"div-{name}", D.finish(P, name), colors[name], "divs", "")
add("div-dedivi", D.finish(P, "dedivi", base_lock["chord"]), "purple", "divs", f"pegs {base_lock['chord']:.3f} mm apart (the engine's chord)")
add("chip-print", B.chip(P), "gold", "tokens", "print foot-up", rot=("x", 180))
add("token-spark", B.spark(P), "gold", "tokens", "")

# ---------------------------------------------------------------- document objects + meshes
meta = {}
for p in parts:
    obj = doc.addObject("Part::Feature", p["name"])
    obj.Shape = p["shape"]
    obj.Label = p["name"]
doc.recompute()


def mesh_of(shape, rot=None):
    s = shape.copy()
    if rot:
        s.rotate(V(0, 0, 0), V(1, 0, 0) if rot[0] == "x" else V(0, 1, 0), rot[1])
    bb = s.BoundBox
    s.translate(V(0, 0, -bb.ZMin))  # sit on the bed
    return MeshPart.meshFromShape(Shape=s, LinearDeflection=0.02, AngularDeflection=0.2, Relative=False), s


for p in parts:
    m, s = mesh_of(p["shape"], p["rot"])
    m.write(f"{ROOT}/out/stl/{p['name']}.stl")
    m.write(f"{ROOT}/out/3mf/{p['name']}.3mf")
    bb = s.BoundBox
    meta[p["name"]] = dict(zmin_model=round(p["shape"].BoundBox.ZMin, 4), color=p["color"], group=p["group"], note=p["note"], volume_mm3=round(p["shape"].Volume, 2), valid=p["shape"].isValid(),
                           closed=p["shape"].isClosed() if hasattr(p["shape"], "isClosed") else None, solids=len(p["shape"].Solids),
                           bbox_mm=[round(bb.XLength, 2), round(bb.YLength, 2), round(bb.ZLength, 2)], facets=m.CountFacets, fc_self_intersections=bool(m.hasSelfIntersections()), fc_non_manifold=bool(m.hasNonManifolds()), fc_invalid_neighbourhood=bool(m.hasInvalidNeighbourhood()), fc_solid=bool(m.isSolid()))

# assembled placement (for renders): coordinates in mm, z=0 at tray bottom
asm = []
floor = P["tray"]["floor"]
zp = floor + P["plate"]["slab"] + P["plate"]["skin"]
for pname, pr in plates.items():
    asm.append(dict(plate=pname, seats=[dict(div=s["div"], x=s["x"], y=s["y"], heading=s["heading"], z=zp, bay=s.get("bay", False)) for s in pr["seats"]],
                    lock=pr.get("lock") and dict(x=pr["lock"]["mid"][0], y=pr["lock"]["mid"][1], heading=pr["lock"]["dir"], chord=pr["lock"]["chord"])))
json.dump(dict(parts=meta, assembly=asm, zp=zp, floor=floor, seconds=round(time.time() - t0, 1)), open(f"{ROOT}/build/parts.json", "w"), indent=1)

doc.saveAs(f"{ROOT}/freecad/tr-d.FCStd")
print("TRD_DONE", len(parts), "parts", round(time.time() - t0, 1), "s")
