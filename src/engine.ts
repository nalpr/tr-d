/**
 * tr-d's one door into the real final-beast engine, vendored UNMODIFIED from
 * nalpr/final-beast@9023e16 under ../vendor/final-beast (vendor/final-beast.sha256 checks it).
 * Headless subset only (no Pixi): tr-d never draws, it MEASURES. Every name here is used by
 * tools/derive.ts or src/troy3/model.ts; docs/ENGINE-USE.md lists where.
 */
export { emptyWorld, WorldRejected, type WorldDocument, type WorldNode } from "../vendor/final-beast/src/world-document";
export { WorldExecution } from "../vendor/final-beast/src/world-execution";
export { constructionPoint } from "../vendor/final-beast/src/world-construction";
export { transformAt } from "../vendor/final-beast/src/spatial-affine";
export { makePath, movePathControl, pathControlPoint, PathRejected, type PathSpec } from "../vendor/final-beast/src/path-geometry";
export type { Area } from "../vendor/final-beast/src/areas";
export { startSimulationSession } from "../vendor/final-beast/src/simulation";
export { compileMotionSimulation, motionBinding, type MotionState } from "../vendor/final-beast/src/motion";
export { compileColliders, CollisionRejected } from "../vendor/final-beast/src/collision-geometry";
export { openRapierCollisionQueries, type CollisionQueries, type RapierQueryModule } from "../vendor/final-beast/src/collision-query";
