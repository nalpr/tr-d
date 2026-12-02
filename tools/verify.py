"""tr-d verification: meshes are solid + manifold, parts FIT by the stated clearance, the engine's laws hold on the physical parts."""
import json, math, os, sys, itertools
import numpy as np, trimesh
from shapely.geometry import Polygon, Point
from shapely.affinity import rotate, translate
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = json.load(open(f"{ROOT}/params.json"))
G = json.load(open(f"{ROOT}/build/geometry.json"))
M = json.load(open(f"{ROOT}/build/parts.json"))
SL = json.load(open(f"{ROOT}/build/slice.json"))
PARTS = M["parts"]
load = lambda n: trimesh.load(f"{ROOT}/out/stl/{n}.stl")
out = {"meshes": {}, "fit": {}, "laws": {}, "keys": {}}
fails = []
def check(ok, msg):
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok: fails.append(msg)

# ---------------------------------------------------------------- 1. meshes
print("== meshes (trimesh + FreeCAD Mesh + PrusaSlicer)")
for n, v in PARTS.items():
    m = load(n)
    comps = m.split(only_watertight=False)
    wt = bool(m.is_watertight); wc = bool(m.is_winding_consistent); vol = float(m.volume)
    ok = wt and wc and vol > 0 and not v["fc_self_intersections"] and not v["fc_non_manifold"] and v["fc_solid"] and v["valid"]
    out["meshes"][n] = dict(watertight=wt, winding_consistent=wc, volume_mm3=round(vol, 2), bodies=len(comps), fc_self_intersections=v["fc_self_intersections"], fc_non_manifold=v["fc_non_manifold"], occt_valid=v["valid"],
                            bbox_mm=v["bbox_mm"], facets=len(m.faces), slicer_time=SL["parts"][n]["time"], slicer_grams=SL["parts"][n]["grams"], auto_support_max_z=SL["parts"][n]["auto_support_max_z"])
    check(ok, f"{n:30s} watertight={wt} winding={wc} vol={vol:9.1f} bodies={len(comps)} selfint={v['fc_self_intersections']} nonmanifold={v['fc_non_manifold']}")
    check(SL["parts"][n]["auto_support_max_z"] <= 2.0, f"{n:30s} supportless: slicer's auto-support (45 deg) only ever wants material at z <= {SL['parts'][n]['auto_support_max_z']} mm (the bridged key pocket)")

# ---------------------------------------------------------------- 2. fit
print("== fit (boolean interference with manifold3d, after placing each piece on its seat)")
FLOOR = M["floor"]; ZP = M["zp"]
def asm(plate):
    key = {"ring": "ring", "reshape-allowed": "reshape-allowed", "reshape-refused": "reshape-refused", "forge": "forge"}[plate]
    slab = load(f"plate-{key}-slab"); slab.apply_translation([0, 0, FLOOR + PARTS[f"plate-{key}-slab"]["zmin_model"]])
    skin = load(f"plate-{key}-skin"); skin.apply_translation([0, 0, FLOOR + PARTS[f"plate-{key}-skin"]["zmin_model"]])
    return trimesh.util.concatenate([slab, skin])
def place(name, x, y, heading, z=ZP, dx=0.0, dy=0.0):
    m = load(f"div-{name}")
    m.apply_transform(trimesh.transformations.rotation_matrix(math.radians(heading - 90), [0, 0, 1]))
    m.apply_translation([x + dx, y + dy, z])
    return m
def overlap(a, b):
    try:
        i = trimesh.boolean.intersection([a, b], engine="manifold")
        return float(i.volume) if len(i.faces) else 0.0
    except Exception as e:
        return float("nan")
asm_by = {a["plate"]: a for a in M["assembly"]}
F_SHELF = (G["forge"]["shelf"]["x"], G["forge"]["shelf"]["y"])
for plate in ("ring", "reshape-allowed", "reshape-refused", "forge"):
    pl = asm(plate)
    a = asm_by[plate]
    for s in a["seats"]:
        if s.get("bay"): pass
        v0 = overlap(place(s["div"], s["x"], s["y"], s["heading"]), pl)
        # lateral play: shift by 0.25 (inside the 0.30 clearance) in 8 directions -> still free; by 0.45 -> some direction collides
        free = all(overlap(place(s["div"], s["x"], s["y"], s["heading"], dx=0.25 * math.cos(t), dy=0.25 * math.sin(t)), pl) < 0.5 for t in np.linspace(0, 2 * math.pi, 8, endpoint=False))
        blocked = any(overlap(place(s["div"], s["x"], s["y"], s["heading"], dx=0.5 * math.cos(t), dy=0.5 * math.sin(t)), pl) > 0.5 for t in np.linspace(0, 2 * math.pi, 8, endpoint=False))
        out["fit"][f"{plate}/{s['div']}{'/bay' if s.get('bay') else ''}"] = dict(overlap_mm3=round(v0, 4), free_at_0_25=free, blocked_at_0_50=blocked)
        check(v0 < 0.5 and free and blocked, f"{plate:16s} {s['div']:14s} seats: overlap {v0:.3f} mm3, free at 0.25 mm, blocked at 0.50 mm")
    if a["lock"]:
        L = a["lock"]
        dd = lambda dx=0, dy=0: place("dedivi", L["x"], L["y"], L["heading"], dx=dx, dy=dy)
        # DeDiVi's frame: bar along the chord direction; its front is +Y. place() rotates local +Y -> heading, so heading = chord_dir + 90 - 90 = chord_dir? use chord dir directly
        m = load("div-dedivi"); m.apply_transform(trimesh.transformations.rotation_matrix(math.radians(L["heading"]), [0, 0, 1])); m.apply_translation([L["x"], L["y"], ZP])
        v0 = overlap(m, pl)
        out["fit"][f"{plate}/dedivi"] = dict(overlap_mm3=round(v0, 4), chord_mm=round(L["chord"], 3))
        if plate == "reshape-refused":
            check(v0 > 1.0, f"{plate:16s} dedivi REFUSED: best-fit placement (centred, chord-aligned) collides, overlap {v0:.2f} mm3; bridge is {asm_by['ring']['lock']['chord']:.3f} mm, bosses are {L['chord']:.3f} mm apart")
        else:
            free = all(overlap(trimesh.util.concatenate([m]).copy().apply_translation([0.25 * math.cos(t), 0.25 * math.sin(t), 0]), pl) < 0.5 for t in np.linspace(0, 2 * math.pi, 8, endpoint=False))
            check(v0 < 0.5 and free, f"{plate:16s} dedivi seats: overlap {v0:.3f} mm3, free at 0.25 mm, chord {L['chord']:.3f} mm")


# frame holds every plate with the stated clearance; the chip drops into the dock slot
fr = load("frame")
for plate in ("ring", "reshape-allowed", "reshape-refused", "forge"):
    pl = asm(plate); v = overlap(fr, pl)
    gap = (fr.bounds[1][0] - fr.bounds[0][0] - 2 * P["tray"]["wall"]) - (pl.bounds[1][0] - pl.bounds[0][0])
    out["fit"][f"frame/{plate}"] = dict(overlap_mm3=round(v, 4), side_clearance_mm=round(gap / 2, 3))
    check(v < 0.01 and abs(gap / 2 - P["tray"]["clearance"]) < 0.01, f"frame holds plate {plate}: overlap {v:.3f} mm3, clearance per side {gap/2:.2f} mm (stated {P['tray']['clearance']})")
fg = asm("forge"); zd = fg.bounds[1][2]
ch = load("chip-print"); ch.apply_translation([F_SHELF[0], F_SHELF[1], zd - P["chip"]["foot_h"] - 0.2])
v = overlap(ch, fg); out["fit"]["chip/dock"] = dict(overlap_mm3=round(v, 4))
check(v < 0.01, f"chip drops into the dock slot on the forge plate: overlap {v:.3f} mm3")

# ---------------------------------------------------------------- 3. keys: which cross-seatings are physically blocked
print("== keys: can a div sit on another div's seat? (2D: boss must fit inside the pocket at some rotation)")
import sys; sys.path.insert(0, f"{ROOT}/freecad")
names = ["lodivi", "tidivi", "odivi", "cudivi", "divis", "de", "odivi-carrier"]
def key_poly(name):
    # rebuild the same 2D key as the generator (shapely only, no FreeCAD)
    from shapely.geometry import box as sbox
    from shapely.ops import unary_union
    d = P["divs"][name]; s = P["seat"]
    R = d["Rb"] - 2.4 / math.cos(math.pi / d["n"])
    J = [1.0, 0.9, 1.04, 0.86, 1.0, 0.93, 1.03] if name == "de" else None
    pts = [(R * (J[k] if J else 1) * math.cos(math.radians(90 - 180 / d["n"] + k * 360 / d["n"])), R * (J[k] if J else 1) * math.sin(math.radians(90 - 180 / d["n"] + k * 360 / d["n"]))) for k in range(d["n"])]
    pg = Polygon(pts); top = max(y for x, y in pts)
    return unary_union([pg, sbox(-s["lug_w"] / 2, top - 1.0, s["lug_w"] / 2, top + s["lug_out"])]).buffer(0)
keys = {n: key_poly(n) for n in names}
clr = P["seat"]["clearance"]
nest = []
for a_, b_ in itertools.permutations(names, 2):
    pocket = keys[a_].buffer(clr, join_style=2)
    fits = any(rotate(keys[b_], ang, origin=(0, 0)).within(pocket) for ang in range(0, 360, 3))
    if fits: nest.append((a_, b_))
out["keys"] = dict(nesting_pairs=nest, note="(a, b): a's pocket can swallow b's boss at some rotation, so a could sit (loosely) on b's seat")
print(f"WARN {len(nest)} cross-seatings are LOOSE-possible (pocket swallows a smaller boss; it will not lock, wobbles): {nest}")
out["keys"]["clearance_mm"] = clr

# ---------------------------------------------------------------- 4. engine laws on the physical parts
print("== laws")
R = G["plates"]
ch = {k: R[k]["face_chord_mm"] for k in ("base", "allowed", "refused")}
out["laws"]["lock"] = dict(chord_mm=ch, engine_verdicts={k: R[k]["verdict"] for k in ("base", "allowed", "refused")}, engine_reason_refused=R["refused"]["reason"],
                           misfit_refused_mm=round(abs(ch["refused"] - ch["base"]), 3), clearance_mm=clr)
check(abs(ch["allowed"] - ch["base"]) < 1e-3 and R["allowed"]["verdict"] == "ACCEPTED", f"allowed reshape keeps DeDiVi's chord ({ch['allowed']} == {ch['base']} mm) and the ENGINE accepted it")
check(R["refused"]["verdict"] == "REFUSED" and abs(ch["refused"] - ch["base"]) > 2 * clr, f"refused reshape changes the chord by {abs(ch['refused']-ch['base']):.2f} mm (> 2 x {clr} clearance) and the ENGINE refused it ({R['refused']['reason']})")
check(G["de_law"]["edges_after_touch"] == G["de_law"]["edges_before"] and G["de_law"]["edges_after_attach"] == G["de_law"]["edges_before"] + 1, "engine: touching De to the seat adds no joint; an explicit attach adds exactly one")
F = G["forge"]
carrier_stop, de_post = F["first_carry"]["carrier_stops_at"]["x"], F["de_post"]["x"]
check(abs((de_post - carrier_stop) - (F["radii_mm"]["carrier"] + F["radii_mm"]["de"])) < 0.01, f"engine: first carry stops at x={carrier_stop} mm, exactly collider radii {F['radii_mm']['carrier']}+{F['radii_mm']['de']} = {F['radii_mm']['carrier']+F['radii_mm']['de']:.1f} mm from De")
check(F["first_carry"]["obstruction"] == "carrier×de" and F["second_carry"]["obstruction"] == "carrier×shelf", f"engine: obstruction {F['first_carry']['obstruction']} then {F['second_carry']['obstruction']} (De moved to the bay)")
inner = F["radii_mm"]["de"] + P["lane"]["clear"]
check(2 * inner < F["radii_mm"]["carrier"] * 2 + F["radii_mm"]["de"] * 2, f"lane inner width {2*inner:.1f} mm < carrier + De side by side ({2*(F['radii_mm']['carrier']+F['radii_mm']['de']):.1f} mm): the carrier cannot pass De in the lane")
# real contact distance carrier vs De in the lane (full meshes, 1 mm steps)
car = load("div-odivi-carrier"); de_ = load("div-de")
car.apply_transform(trimesh.transformations.rotation_matrix(math.radians(0 - 90), [0, 0, 1])); de_.apply_transform(trimesh.transformations.rotation_matrix(math.radians(180 - 90), [0, 0, 1]))
de_.apply_translation([de_post, 0, 0])
gap = None
for x in np.arange(carrier_stop - 6, carrier_stop + 6, 0.25):
    c = car.copy(); c.apply_translation([x, 0, 0])
    if overlap(c, de_) > 0.01:
        gap = x; break
out["laws"]["forge_contact"] = dict(engine_stop_x=carrier_stop, first_mesh_contact_x=gap, note="bodies bulge wider than their bases, so the printed pieces touch slightly before the engine's circles")
print("   carrier meets De at x =", gap, "(engine circles:", carrier_stop, ")")
json.dump(out, open(f"{ROOT}/build/verify.json", "w"), indent=1)
print("\nFAILS:", len(fails))
for f in fails: print("  -", f)
sys.exit(1 if fails else 0)
