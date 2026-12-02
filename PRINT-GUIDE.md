# tr-d: print and assembly guide (one page)

**What it is.** The physical counterpart of [Troy 3](https://nalpr.github.io/troy-3/): a 156 mm tabletop where the same laws hold with your hands. Real mm, FDM, no supports, one colour per piece. *Different instincts. Same direction.*

**Printer assumed:** Ender-3 V3 KE class, 220 × 220 mm bed, 0.4 mm nozzle, PLA. Nothing here needs more.

## Print list (6 beds, `out/beds/*.3mf`, each object carries its colour; per-piece STL/3MF in `out/stl`, `out/3mf`)
| Bed | What | Size (mm) | Colour | Est. time / PLA* |
|---|---|---|---|---|
| 1 | **frame** (open frame, holds a plate) | 162.4 × 162.4 × 4.4 | charcoal | 22 min / 9 g |
| 2–5 | **plate** = slab + colour skin: RING, RESHAPE-ALLOWED, RESHAPE-REFUSED, FORGE | 156 × 156 × 2.0 (forge 4.6) | slab charcoal; skin white / lime / red / magenta | slab 1h12 / 24 g; skin 31–38 min / 8 g |
| 6 | the divs + chip + spark | see below | one colour each | ~2h35 / 26 g |

Divs (W × D × H): LODiVi 22.1×21.7×31.5 red · TiDiVi 22.9×22.9×37 blue · oDiVi 14.4×14.4×34 orange · ODiVi-carrier 20.4×19.4×19 green · cudivi 29.6×18.1×33 teal · De 20.0×18.5×38.9 beige · DiViS 19.2×16.6×33 white · **DeDiVi** (the two-faced Evil Tutor; one piece, two faces) 28.3×12.4×42 purple · chip 12.4×4.6×18.2 gold · spark 15×15×3 gold.
\*PrusaSlicer 2.9.2 estimates (0.2 mm layers, 3 perimeters, 15 % infill, PLA 1.24 g/cm³). **Nothing has been printed yet.** Whole set ≈ 10 h, ≈ 165 g. Minimal playable set (frame + RING + the 8 pieces) ≈ 4½ h, ≈ 67 g. The 0.8 mm slab is the heaviest line; print 1 slab and swap skins if you want less.

## Settings
0.2 mm layers · 3 perimeters · 15 % infill · **supports OFF** · brim off · bed-flat orientation as in the 3MFs (never rotate a div). Plate skins are registered on the slab in the 3MF (skin starts at z 0.8 mm): in the slicer insert a **filament change at z = 0.8 mm**, or print the skin as its own job and glue it down with a dab of CA. The chip prints upright.

## Tolerances and fit (all in `params.json`, regenerate with one command)
* **Seat clearance 0.30 mm** per side: a 1.4 mm key boss on the plate, a 1.8 mm pocket under each div (0.4 mm entrance chamfer). Verified by boolean interference: every div seats with 0 mm³ overlap, moves freely 0.25 mm in 8 directions and is blocked at 0.50 mm.
* **Frame 0.40 mm per side** around a plate; plates drop in and lift out by the 18 mm notches.
* Pockets are a **bridged 1.8 mm ceiling**; the slicer's own 45° support test only asks for material at z ≤ 1.6 mm (that bridge) on any piece. Every wall is at least 45° from vertical.
* If your printer is tight, raise `seat.clearance` to 0.35 and re-run; if sloppy, drop to 0.25.

## Assemble
1. Drop a plate into the frame. 2. Seat each div by colour on its key (each key is a different polygon with a lug: sides 9/8/4/10/5/7/6). 3. DiViS' **DeDiVi** bridges the two round pegs at the top of the RING plate. 4. Spark on LOOK.

## Play: the engine's laws, in your hands (full text in RULES.md)
* **Touching is not belonging.** De rests loose on the limbo pad. He belongs only when his keyed base is dropped on the FAIL seat.
* **The family rides the reshape.** Swap in the lime plate: every div re-seats where the engine put it. DeDiVi still bridges (18.33 mm).
* **The lock refuses.** Swap in the red plate: its pegs are 16.05 mm apart (misfit 2.28 mm). DeDiVi will not seat. The engine refused that same edit.
* **FORGE:** slide the carrier along the lane. It stops against De at x = -10.0 mm. Move De to the bay; now it reaches the shelf at x = 48.0 mm and the chip drops into the dock.
