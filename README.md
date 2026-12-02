# tr-d

**The 3D-printed Troy 3.** A 156 mm tabletop game in real millimetres, parametric in FreeCAD, with the eight divs as one-colour, supportless pieces and the same laws as Troy 3's engine. *Different instincts. Same direction.*

Live site: https://nalpr.github.io/tr-d/ · Troy 3: https://nalpr.github.io/troy-3/ · Engine: `nalpr/final-beast@9023e16` (vendored unmodified, checksummed)

* **`PRINT-GUIDE.md`**: one page: sizes, colours, settings, tolerances, assembly, play.
* **`RULES.md`**: how each engine law is a physical fit. **`ENGINE-USE.md`**: exactly which final-beast APIs the geometry comes from. **`FRICTION.md`**: what is soft or missing.
* **`out/beds/*.3mf`**: 6 print jobs for a 220 mm bed. **`out/stl`, `out/3mf`**: 19 parts, per piece and per colour, z=0, print-ready. **`freecad/tr-d.FCStd`**: the parametric model (Spreadsheet `Params` drives the frame).

## Regenerate from scratch
```
bun install
mkdir -p .rapier && cp ../troy-3/.rapier/rapier.mjs .rapier/   # Troy 3's pinned Rapier (not vendored; sha-checked)
bun run derive                    # final-beast → build/geometry.json
freecadcmd freecad/build.py       # → freecad/tr-d.FCStd, out/stl, out/3mf, build/parts.json  (~30 s)
python3 tools/slice.py            # PrusaSlicer 2.9.2 estimates + support check (optional)
python3 tools/beds.py             # six bed layouts
python3 tools/verify.py           # watertight / manifold / fit / law checks → build/verify.json
python3 tools/render.py           # renders → /workspace/tr-d-shots
```
Needs: bun, FreeCAD 1.0 (`freecadcmd`), python3 with trimesh, manifold3d, shapely, scipy, matplotlib. All dimensions live in `params.json`.

## Parts (mm)
frame 162.4×162.4×4.4 · 4 plates 156×156 · TiDiVi 22.9×22.9×37 blue · LODiVi 22.1×21.7×31.5 red · oDiVi 14.4×14.4×34 orange · ODiVi (carrier) 20.4×19.4×19 green · cudivi 29.6×18.1×33 teal · De 20×18.5×38.9 beige · DiViS 19.2×16.6×33 white · DeDiVi 28.3×12.4×42 purple · chip, spark (gold).
