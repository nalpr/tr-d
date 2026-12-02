# What tr-d does not do, and what is soft

* **Nothing has been physically printed.** Fit is verified by boolean interference on the exact meshes and PrusaSlicer's own support analysis. Real printers differ: tune `seat.clearance` (0.25-0.35) if pockets are tight or loose. Time and grams are slicer estimates.
* **Tall, narrow pieces tip.** DeDiVi (42 mm, 12.4 mm deep) and oDiVi (34 mm on 14 mm) stand on a 1.4 mm key only. Add a drop of Blu-Tack if the table is bumped. De's "self-righting wobble" is not modelled (his base is a flat keyed foot).
* **Keys are shape keys, and some cross-seatings are loose-possible**: a pocket can swallow a smaller boss (5 pairs, listed by `tools/verify.py`: LODiVi over DiViS or the carrier; TiDiVi over oDiVi, DiViS or the carrier). They do not lock (they wobble) but they sit. The seat colour pips and the guide are the discipline. A future print could add a second lug.
* **The Vault is not a plate.** Troy 3's third place is not built; it needed the Vault document tile and a different mechanic.
* **Plate = slab + colour skin on one bed**: needs a filament change at 0.8 mm, or two jobs and glue. One-colour printing works too (use a marker on the pips).
* **Carrier/De contact point vs engine circles:** the engine uses circles at the base; the printed bodies bulge, but the first mesh contact in the lane measured at the engine's stop (-10.0016 mm, to 0.25 mm resolution), because the carrier's brow was kept inside its 8.8 mm collider.
* **Reshape variants are a hand swap**, not a continuous reshape. The REFUSED plate's horn control was chosen by search to make the misfit larger than the clearance (2.28 mm), not taken from play.
* The lore keeps two open conflicts (see RULES.md); tr-d does not resolve them.
