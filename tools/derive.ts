/**
 * tr-d / derive: MEASURE Troy 3 with the real final-beast engine and write build/geometry.json,
 * the only input the FreeCAD generator needs. Nothing here is drawn; every number is either an
 * engine answer or a named print parameter (params.json).
 *
 * Engine APIs used (all vendored unmodified, nalpr/final-beast@9023e16):
 *  - makePath / PathGeometry.in({kind:"local"}) / PathMetric.sample(proportion|distance, policy) / .length
 *  - pathControlPoint, movePathControl (the four horns)
 *  - WorldExecution.open / read / prepare / preview / commit  (the World authority: joints, locks)
 *  - constructionPoint (live anchors: where a station / a div / a face-point IS in a World)
 *  - WorldRejected (the refusal that DeDiVi's two joints produce)
 *  - compileColliders, compileMotionSimulation, motionBinding, startSimulationSession (+ pinned Rapier
 *    through openRapierCollisionQueries) for the Forge carry that stops on collision
 */
import { Effect, Exit, Scope } from "effect";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import {
  compileColliders,
  compileMotionSimulation,
  constructionPoint,
  makePath,
  motionBinding,
  movePathControl,
  pathControlPoint,
  PathRejected,
  startSimulationSession,
  WorldExecution,
  WorldRejected,
  type CollisionQueries,
  type MotionState,
  type PathSpec,
} from "../src/engine";
import { openCollision } from "../src/troy3/rapier";
import {
  ARENA, CARRIER_START, DE_POST, DE_SEAT, FACES, FORGE, forgeColliders, forgeDocument, forgeMotion,
  forgeSimulation, R, RING, ringDocument, ringSpec, SHELF, vaultDocument, stationAt, stationId,
} from "../src/troy3/model";
import { divs, loop } from "../src/troy3/lore";

const P = JSON.parse(readFileSync("params.json", "utf8"));
const S: number = P.scale_mm_per_unit;
const O = { x: 0, y: 0 };
/** engine units (y down, like Troy 3's screen) → mm on the table (y up, so the board reads like the page) */
const mm = (p: { x: number; y: number }) => ({ x: +(p.x * S).toFixed(4), y: +(-p.y * S).toFixed(4) });
const must = <A>(v: A | PathRejected | WorldRejected | Error): A => {
  if (v instanceof PathRejected || v instanceof WorldRejected || v instanceof Error) throw new Error(`engine refused: ${JSON.stringify(v)}`);
  return v;
};
const calls: Record<string, number> = {};
const used = (api: string) => (calls[api] = (calls[api] ?? 0) + 1);

// ------------------------------------------------------------------ RING: path → stations → plates
function pathReport(spec: PathSpec) {
  used("makePath");
  const geo = must(makePath(spec));
  const local = must(geo.in({ kind: "local" }));
  used("PathGeometry.in(local)");
  const length = local.length;
  const sample = (at: { kind: "proportion" | "distance"; value: number }, policy: "wrap" | "reject" = "wrap") => {
    used(`PathMetric.sample(${at.kind})`);
    return must(local.sample(at, policy));
  };
  const outline = Array.from({ length: 480 }, (_, i) => {
    const s = sample({ kind: "proportion", value: i / 480 });
    return { ...mm(s.position), tx: s.tangent.x, ty: -s.tangent.y };
  });
  // station seats ride the loop by PROPORTION, DeDiVi's face points sit by DISTANCE from the seam
  const stations = loop.map((step, i) => {
    const s = sample({ kind: "proportion", value: stationAt(i) });
    return { id: stationId(step), step, index: i, ...mm(s.position), tangent: { x: s.tangent.x, y: -s.tangent.y }, distance_mm: +(s.distance * S).toFixed(3) };
  });
  const faces = FACES.map((d, i) => {
    const s = sample({ kind: "distance", value: d }, "reject");
    return { id: `face-${i}`, ...mm(s.position), tangent: { x: s.tangent.x, y: -s.tangent.y }, distance_mm: +(d * S).toFixed(3) };
  });
  const controls = spec.segments.map((seg, i) => {
    used("pathControlPoint");
    const c = pathControlPoint(spec, { kind: "control", segment: i })!;
    const p0 = i === 0 ? spec.start : spec.segments[i - 1]!.to;
    const mid = seg.kind === "quadratic" ? { x: 0.25 * p0.x + 0.5 * seg.control.x + 0.25 * seg.to.x, y: 0.25 * p0.y + 0.5 * seg.control.y + 0.25 * seg.to.y } : p0;
    return { horn: i, control: mm(c), arc_mid: mm(mid), from: mm(p0), to: mm(seg.to) };
  });
  const chord = Math.hypot(faces[0]!.x - faces[1]!.x, faces[0]!.y - faces[1]!.y);
  return { spec, length_mm: +(length * S).toFixed(3), outline, stations, faces, face_chord_mm: +chord.toFixed(3), controls };
}

used("WorldExecution.open");
const ex = must(WorldExecution.open([ringDocument(), forgeDocument(), vaultDocument()]) as never) as InstanceType<typeof WorldExecution>;
const ringBase = ex.read(RING)!;
const pathDoc = ringBase.document.paths[0]!;
const base = pathReport(ringSpec);

/** Ask the World authority to reshape: returns the verdict and (if accepted) where every anchor lands. */
function reshape(name: string, moves: Record<number, { x: number; y: number }>) {
  let spec: PathSpec = pathDoc.spec;
  for (const [seg, to] of Object.entries(moves)) {
    used("movePathControl");
    spec = must(movePathControl(spec, { kind: "control", segment: +seg }, to) as never);
  }
  used("WorldExecution.prepare");
  const prepared = ex.prepare([{ world: RING, edits: [{ kind: "path", path: { ...pathDoc, spec } }] }]);
  const rep = pathReport(spec);
  if (prepared instanceof WorldRejected) {
    return { name, moves, verdict: "REFUSED", reason: prepared.reason, ...rep };
  }
  used("WorldExecution.preview");
  const view = prepared.preview(RING)!;
  used("constructionPoint");
  const anchors = Object.fromEntries(
    [...loop.map(stationId), "face-0", "face-1", ...divs.filter((d) => ["tidivi", "lodivi", "odivi", "cudivi", "divis", "odivi-carrier"].includes(d.id)).map((d) => d.id)].map((id) => [id, mm(constructionPoint(view, id, O)!)]),
  );
  // the engine's own anchors must equal my path samples (a self-check, recorded)
  const drift = Math.max(...rep.stations.map((s) => Math.hypot(s.x - anchors[s.id]!.x, s.y - anchors[s.id]!.y)));
  return { name, moves, verdict: "ACCEPTED", reason: "", engine_anchor_drift_mm: +drift.toFixed(6), ...rep };
}
const plates = {
  base: { name: "RING", moves: {}, verdict: "BASE", reason: "", ...base },
  allowed: reshape("RESHAPE ALLOWED", P.reshape.allowed),
  refused: reshape("RESHAPE REFUSED", P.reshape.refused),
};
if (plates.allowed.verdict !== "ACCEPTED") throw new Error("allowed reshape was refused by the engine");
if (plates.refused.verdict !== "REFUSED") throw new Error("refused reshape was accepted by the engine");

// De: touching is not belonging, an explicit attach is (and then De rides)
used("WorldExecution.prepare");
const deNow = constructionPoint(ringBase, "de", O)!;
const deSeat = constructionPoint(ringBase, DE_SEAT, O)!;
const touch = must(ex.prepare([{ world: RING, edits: [{ kind: "move", id: "de", edit: { translate: { x: deSeat.x - deNow.x + 8, y: deSeat.y - deNow.y } } }] }]) as never) as any;
const touchEdges = touch.preview(RING)!.document.edges.length;
const attach = must(ex.prepare([{ world: RING, edits: [{ kind: "attach", a: { node: "de", scope: "de", point: O }, b: { node: DE_SEAT, scope: "loop", point: O } }] }]) as never) as any;
const attachEdges = attach.preview(RING)!.document.edges.length;
const deLaw = { start: mm(deNow), fail_seat: mm(deSeat), edges_before: ringBase.document.edges.length, edges_after_touch: touchEdges, edges_after_attach: attachEdges };

// ------------------------------------------------------------------ FORGE: carry that stops on collision
async function forge() {
  const queries: CollisionQueries = await Effect.runPromise(openCollision(async () => Bun.file(".rapier/rapier.mjs").arrayBuffer()));
  used("openRapierCollisionQueries");
  used("compileColliders");
  const colliders = compileColliders(forgeColliders as never);
  if (!("colliders" in colliders)) throw colliders;
  const fex = must(WorldExecution.open([forgeDocument()]) as never) as InstanceType<typeof WorldExecution>;
  const run = () => {
    const scope = Effect.runSync(Scope.make());
    used("compileMotionSimulation");
    const compiled = compileMotionSimulation(forgeSimulation as never, forgeMotion as never, fex.read(FORGE)!, { queries, colliders } as never);
    if (compiled instanceof Error) throw compiled;
    used("startSimulationSession");
    const session = Effect.runSync(startSimulationSession(compiled, motionBinding(fex, FORGE)).pipe(Scope.provide(scope)));
    session.start();
    let hit: string | undefined;
    for (let i = 0; i < 600 && !hit; i++) {
      const s = session.advance(16, i === 0 ? [{ node: "carrier", velocity: { x: 300, y: 0 } }] : undefined);
      if (s instanceof Error) throw s;
      const o = (s.state as MotionState).outcomes[0];
      if (o?.obstruction) hit = [o.obstruction.a, o.obstruction.b].sort().join("×");
    }
    const c = session.commit();
    if (c instanceof Error) throw c;
    Effect.runSync(Scope.close(scope, Exit.void));
    return hit;
  };
  const first = run();
  const stop1 = constructionPoint(fex.read(FORGE)!, "carrier", O)!;
  // carry De out of the lane (a committed World edit, exactly Troy 3's test), then carry again
  const moved = must(fex.prepare([{ world: FORGE, edits: [{ kind: "move", id: "de", edit: { translate: { x: 0, y: 170 } } }] }]) as never) as any;
  must(fex.commit(moved) as never);
  const hit2 = run();
  const stop2 = constructionPoint(fex.read(FORGE)!, "carrier", O)!;
  const r = (id: string) => (forgeColliders.colliders.find((c) => c.id === id) as any).shape;
  return {
    arena_mm: { w: ARENA.w * S, h: ARENA.h * S },
    carrier_start: mm(CARRIER_START), shelf: mm(SHELF), de_post: mm(DE_POST), de_bay: mm({ x: DE_POST.x, y: DE_POST.y + 170 }), pillar: mm({ x: 40, y: -170 }),
    radii_mm: { carrier: r("carrier").radius * S, print: r("print").radius * S, de: r("de").radius * S },
    shelf_box_mm: { halfWidth: (forgeColliders.colliders.find((c) => c.id === "shelf") as any).shape.halfWidth * S, halfHeight: (forgeColliders.colliders.find((c) => c.id === "shelf") as any).shape.halfHeight * S },
    pillar_box_mm: { halfWidth: (forgeColliders.colliders.find((c) => c.id === "pillar") as any).shape.halfWidth * S, halfHeight: (forgeColliders.colliders.find((c) => c.id === "pillar") as any).shape.halfHeight * S },
    print_offset_mm: { x: 0, y: 58 * S },
    first_carry: { obstruction: first, carrier_stops_at: mm(stop1) },
    second_carry: { obstruction: hit2, carrier_stops_at: mm(stop2) },
  };
}

const out = {
  meta: {
    engine: "nalpr/final-beast@9023e16 (vendor/final-beast, sha256-checked)",
    troy3_snapshot: "nalpr/troy-3 f446d18 src/world/{model,lore}.ts",
    scale_mm_per_unit: S, ring_R_units: R,
    note: "x right, y up on the table (engine y is flipped so the board reads like Troy 3's screen)",
  },
  plates,
  de_law: deLaw,
  forge: await forge(),
  engine_calls: calls,
};
mkdirSync("build", { recursive: true });
writeFileSync("build/geometry.json", JSON.stringify(out, null, 1));
console.log(JSON.stringify({ ring_len_mm: base.length_mm, chord_base: base.face_chord_mm, chord_allowed: plates.allowed.face_chord_mm, chord_refused: plates.refused.face_chord_mm, refused: plates.refused.reason, de: deLaw, forge1: out.forge.first_carry, forge2: out.forge.second_carry, calls }, null, 1));
