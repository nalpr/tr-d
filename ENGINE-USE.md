# How tr-d uses final-beast

Engine: `nalpr/final-beast@9023e16ecc0c76c90ad8fdcc97e80eb45b4a2f58`, **vendored unmodified** in `vendor/final-beast/` (per-file sha256 in `vendor/final-beast.sha256`; check with `cd vendor/final-beast && sha256sum -c ../final-beast.sha256`). Rapier is **not** vendored: `.rapier/rapier.mjs` is copied from Troy 3 and pinned by hash in `src/troy3/rapier.ts` (git-ignored; see README for the one-line copy).

`bun run derive` (`tools/derive.ts`) loads Troy 3's World model (snapshot of troy-3 `f446d18` in `src/troy3/`, headless: no Pixi) through the engine and writes `build/geometry.json`. Nothing on the board is drawn by hand where the engine can answer. A real run makes these calls (counts from `geometry.json → engine_calls`):

| Engine API | Calls | What it decides on the table |
|---|---|---|
| `makePath`, `PathGeometry.in({kind:"local"})` | 3 | The RING closed loop (4 quadratic arcs, R = 250 units → 324.645 mm) and the two reshaped loops. |
| `PathMetric.sample` by **proportion** (wrap) | 1464 | The 480-point plate outline with tangents, and the eight stations (`stationAt(i)`). Seat x, y and heading of every div. |
| `PathMetric.sample` by **distance** (reject) | 6 | DeDiVi's two face points at 26 u and 118 u from the seam → the two round pegs and the 18.334 mm chord. |
| `pathControlPoint`, `movePathControl` | 12 / 4 | The four horns. Reshape variants: horns 1, 2, 3 move (allowed), horn 0 moves (refused). |
| `WorldExecution.open / read / prepare / preview / commit` | 1 open, 3 prepare, 1 preview | The World authority. **Reshape ALLOWED**: the edit is accepted and the family rides it. **Reshape REFUSED**: `WorldRejected` with reason `relationship`, because DeDiVi's two joints pin the chord. De: 8 edges, touching adds 0 (still 8), an explicit `attach` makes 9. |
| `constructionPoint` | 1 | Live anchors: where a station / div / face point *is* inside the World. |
| `compileColliders`, `compileMotionSimulation`, `motionBinding`, `startSimulationSession` + `openRapierCollisionQueries` | 1 / 2 / – / 2 | The Forge carry on real Rapier: first carry stops at x = −10.0016 mm (`carrier×de`), second carry (De moved +170 u by a committed `move` edit, as Troy 3's own test does) stops at x = 47.9985 mm (`carrier×shelf`). Collider radii (carrier 8.8, De 9.2 mm) become the lane width and the base radii; the shelf and pillar boxes become the dock and the pillar. |

Edit kinds exercised: `{kind:"path"}`, `{kind:"move"}`, `{kind:"attach"}`.

Result numbers are asserted in `derive.ts`: allowed = ACCEPTED, refused = REFUSED. The refused control (horn 0 → (−130, −290) u) was *searched* so that the chord moves 2.28 mm, enough to defeat a 0.30 mm clearance.

**Not used:** the Pixi layer, the Vault world's rendering, audio. The Vault is not a plate in this version (see FRICTION.md).
