"""Printability from a REAL slicer (PrusaSlicer 2.9 CLI), Ender-3 V3 KE-like profile: 0.4 nozzle, 0.2 layers, 3 perimeters,
15% infill, PLA 1.24 g/cm3, 220x220 bed. For every STL:
  A) slice with NO supports -> time + grams (the estimate we report)
  B) slice with AUTO SUPPORTS at 45 deg -> where would the slicer even want a support? (max Z of any support extrusion)
A part is 'supportless' if B only wants material at/below the pocket ceiling (Z <= 2.0 mm: the bridged key pocket) or nothing."""
import glob, json, os, re, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs("/tmp/trd-slice", exist_ok=True)
BASE = ["prusa-slicer", "--export-gcode", "--center", "110,110", "--nozzle-diameter", "0.4", "--layer-height", "0.2", "--first-layer-height", "0.2",
        "--filament-diameter", "1.75", "--filament-density", "1.24", "--fill-density", "15%", "--perimeters", "3", "--top-solid-layers", "4", "--bottom-solid-layers", "4",
        "--bed-shape", "0x0,220x0,220x220,0x220", "--perimeter-speed", "100", "--external-perimeter-speed", "60", "--infill-speed", "150", "--solid-infill-speed", "120",
        "--top-solid-infill-speed", "80", "--first-layer-speed", "30", "--travel-speed", "250", "--bridge-speed", "40", "--max-volumetric-speed", "12",
        "--filament-max-volumetric-speed", "12"]
PROFILE = "PrusaSlicer 2.9.2, 0.4 nozzle, 0.2 mm layers, 3 perimeters, 4 top/bottom, 15% infill, PLA 1.24 g/cm3, perimeters 100 / external 60 / infill 150 / solid 120 mm/s, 12 mm3/s max flow"
res = {"profile": PROFILE, "parts": {}}
for f in sorted(glob.glob(f"{ROOT}/out/stl/*.stl")):
    n = os.path.basename(f)[:-4]
    g0, g1 = f"/tmp/trd-slice/{n}.gcode", f"/tmp/trd-slice/{n}.sup.gcode"
    subprocess.run(BASE + ["--output", g0, f], capture_output=True, text=True)
    subprocess.run(BASE + ["--support-material", "--support-material-auto", "--support-material-threshold", "45", "--output", g1, f], capture_output=True, text=True)
    t = open(g0).read()
    tm = re.search(r"estimated printing time \(normal mode\) = (.*)", t)
    gr = re.search(r"total filament used \[g\] = ([\d.]+)", t)
    br = len(re.findall(r";TYPE:Bridge infill", t))
    # support extrusions: max Z
    z = zmax = 0.0
    cur = None
    nsup = 0
    for line in open(g1):
        if line.startswith(";TYPE:"): cur = line.strip()
        m = re.match(r"G1 .*Z([\d.]+)", line)
        if m: z = float(m.group(1))
        if cur and "Support material" in cur and line.startswith("G1") and " E" in line:
            nsup += 1; zmax = max(zmax, z)
    res["parts"][n] = dict(time=tm.group(1) if tm else "?", grams=float(gr.group(1)) if gr else None, bridge_blocks=br, auto_support_extrusions=nsup, auto_support_max_z=round(zmax, 2))
    print(f"{n:32s} {res['parts'][n]['time']:>11s} {res['parts'][n]['grams']:>6} g  bridge-blocks={br:2d}  auto-support: {nsup:4d} moves, max z {zmax:.1f}")
json.dump(res, open(f"{ROOT}/build/slice.json", "w"), indent=1)
