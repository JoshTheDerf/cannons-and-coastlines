// The web game's rules (public/game/), as nuxt.config.ts bundles them for
// lib/heroGame.ts. Only what the home page uses is described here.
declare module 'virtual:cnc-engine' {
  export type Pose = { x: number, y: number, h: number }
  export type Ship = Pose & { id: string, owner: number, len: number, moveCount: number, stage: string | null, touchPrev: number[], placed: boolean, fit: number }
  export type Shot = { h: number, elev: 'flat' | 'lob', z?: number }
  type Path = { legs: unknown[], total: number }
  type Slot = { z: number, sock: number | string }
  type Plan = { start: Pose, end: Pose, moved: number, planned: number, stoppedBy: string | null }
  type Action = { t: string, [k: string]: unknown }
  type GameEvent =
    | { e: 'move', from: Pose, plan: Plan }
    | { e: 'shot', origin: { x: number, y: number }, shot: Shot, stopS: number, kind: string, x: number, y: number, target?: string, res?: string, lost?: number }
    | { e: 'msg' }
  type Terrain = { type: 'island' | 'rock' | 'reef', x: number, y: number, r: number, owner: number | null, id: number }
  type Game = {
    phase: string, winner: number | null
    table: { shape: 'rect', w: number, h: number }
    terrain: Terrain[], bag: string[]
    players: Record<number, { ships: Ship[], coins: Record<string, number> }>
  }
  export const engine: {
    readonly G: Game
    CLICK_LEN: number
    TERRAIN_DEFS: Record<string, { r: number }>
    FACTION_DEFS: Record<string, { len: number }>
    newGame(opts: { seats: { faction: string, name: string }[], table: string, setup: string }): Game
    beginTurn(): void
    act(p: number, a: Record<string, unknown>): { ok: boolean, err?: string, events: GameEvent[] }
    isDead(s: Ship): boolean
    pivotFor(s: Ship): number
    pivotPose(s: { len: number }, from: Pose, h: number): Pose
    planMove(s: Ship, h: number, clicks: number, pivot: number): Plan
    fittingLayout(s: Ship): { kind: string }[]
    shipSlots(s: Ship): Slot[]
    slotWorld(s: Ship, slot: Slot): Pose
    aimedShot(h: number, elev: string, z: number): Shot
    traceShot(src: { ship: Ship }, x: number, y: number, shot: Shot): { kind: string, s: number, path: Path }
    shotPath(x: number, y: number, shot: Shot): Path
    pathAt(path: Path, s: number): { x: number, y: number, z: number }
    angleDiff(a: number, b: number): number
    headingTo(dx: number, dy: number): number
    poseGap(s: Ship, pose: Pose): { gap: number }
    aiBestShot(s: Ship, opts: { noIsland: boolean }): { slotIdx: number, elev: 'flat' | 'lob', ev: number } | null
    aiShipTurn(s: Ship, roles: Record<string, never>): Action
    aiSailOn(s: Ship, roles: Record<string, never>): Action
  }
}
