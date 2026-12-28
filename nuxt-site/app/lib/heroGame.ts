// The small game at the top of the home page: one Queen's Fleet frigate
// against one Corsair on the sea cloth, with an island, a rock and a reef.
//
// The rules are the web game's own (public/game/, bundled as
// virtual:cnc-engine by nuxt.config.ts): how far a click is, how a ship
// turns, which holes the cannon fits, where a ball goes, what a hit does and
// how the other captain plays. The ships are the printed parts, put together
// by lib/shipAssembly.ts. This file only sets the table and draws it.
//
// Scene units are millimetres, Y up, with the cloth at y = 0. A table point
// (x, y) in centimetres is (10x, 0, 10y), as in lib/game3d.ts.
//
// Until someone joins in, both ships play themselves. The first click, tap or
// key takes the white one. Frames are only drawn while something moves.
import * as THREE from 'three'
import { engine, type Ship, type Shot } from 'virtual:cnc-engine'
import { data, createAssemblyKit, placeMatrix, loadGeometry, type ShipRig, type Vec3 } from './shipAssembly'
import { isCoarse } from './deviceTier'

const MM = 10
const YOU = 1
const THEM = 2
const HULL_TO_SCENE = new THREE.Matrix4().set(0, 1, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 1)
const deg = THREE.MathUtils.degToRad

type Pose = { x: number, y: number, h: number }
type Layout = { w: number, h: number, you: Pose, them: Pose, island: [number, number], rock: [number, number], reef: [number, number], pitch: number, fov: number }

// The table is as big as the picture has room for, with every piece at its
// printed size. The two start with their guns on each other, sailing past, so
// after a shot or two you have to come about. The pieces were placed by
// playing a few thousand games: somewhere you can sail always gives a shot.
export const LAYOUTS: Record<'wide' | 'tall', Layout> = {
  wide: { w: 46, h: 37, you: { x: 28.7, y: 9.9, h: deg(128) }, them: { x: 15.1, y: 27.2, h: deg(311) }, island: [36.4, 30.2], rock: [6.4, 28.7], reef: [13.4, 8.7], pitch: 43, fov: 30 },
  tall: { w: 34, h: 40, you: { x: 23.1, y: 10.1, h: deg(129) }, them: { x: 9.5, y: 26.7, h: deg(309) }, island: [9.1, 10.9], rock: [6.8, 33.2], reef: [23.2, 21.1], pitch: 47, fov: 30 }
}

export type HeroEvent =
  | { type: 'busy', busy: boolean }
  | { type: 'shot', by: 'you' | 'them', what: 'miss' | 'island' | 'rock' | 'reef' | 'mast' | 'cargo' | 'dead' | 'sunk' }
  | { type: 'over', won: boolean }
  | { type: 'aim', good: boolean }
  | { type: 'reset' }
  | { type: 'auto', auto: boolean }
  | { type: 'tooSlow' }

export type HeroOptions = {
  layout: 'wide' | 'tall'
  /** The box the picture fills. The canvas covers `host`, and the table lines up with this box. */
  stage: HTMLElement
  /** Less movement: no camera lean, and quicker moves. */
  still: boolean
  /** Both ships play themselves until someone joins in. */
  auto: boolean
  /** Start with the self-playing stopped. */
  held: boolean
  onEvent: (e: HeroEvent) => void
}

type Piece = { meshes: THREE.Object3D[], home: { o: THREE.Object3D, parent: THREE.Object3D, matrix: THREE.Matrix4 }[], pivot: THREE.Group | null }
type Boat = {
  key: string
  root: THREE.Group
  sway: THREE.Group
  rig: ShipRig
  roles: Map<string, Piece>
  hull: THREE.BufferGeometry[]
  frame: THREE.Matrix4
}

const ease = (t: number) => (t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2)
const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v))

export async function createHeroGame(host: HTMLElement, opts: HeroOptions) {
  const L = LAYOUTS[opts.layout]
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true })
  renderer.toneMapping = THREE.NeutralToneMapping
  renderer.toneMappingExposure = 1.05
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = THREE.PCFShadowMap
  const canvas = renderer.domElement
  canvas.setAttribute('aria-hidden', 'true')

  const scene = new THREE.Scene()
  const camera = new THREE.PerspectiveCamera(L.fov, 1, 50, 6000)
  const cx = L.w * MM / 2, cz = L.h * MM / 2

  // Lit like the site's other pictures: a warm lamp up and to the left.
  scene.add(new THREE.HemisphereLight('#ffffff', '#7894ba', 2.2))
  const sun = new THREE.DirectionalLight('#fff0da', 2.1)
  sun.position.set(cx - 260, 700, cz - 230)
  sun.target.position.set(cx, 0, cz)
  sun.castShadow = true
  sun.shadow.mapSize.setScalar(isCoarse() ? 1536 : 2048)
  Object.assign(sun.shadow.camera, { left: -330, right: 330, top: 330, bottom: -330, near: 200, far: 1400 })
  sun.shadow.radius = 5
  sun.shadow.bias = -0.0006
  sun.shadow.normalBias = 0.5
  scene.add(sun, sun.target)

  // ── The cloth ──────────────────────────────────────────────────────
  // The cloth is the page's own background, drawn again as a real surface.
  // Each point of it takes the color the page has behind it with the camera
  // at rest, so there is no seam, and it still turns with the camera.
  const cloth = {
    map: { value: null as THREE.Texture | null },
    rest: { value: new THREE.Matrix4() },
    size: { value: new THREE.Vector2(1, 1) },
    origin: { value: new THREE.Vector2() },
    tile: { value: new THREE.Vector2(1400, 1050) }
  }
  const flat = new THREE.PlaneGeometry(6000, 6000).rotateX(-Math.PI / 2)
  const clothMesh = new THREE.Mesh(flat, new THREE.ShaderMaterial({
    uniforms: cloth,
    depthWrite: false,
    vertexShader: 'varying vec3 vP; void main() { vP = (modelMatrix * vec4(position, 1.)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.); }',
    fragmentShader: `uniform sampler2D map; uniform mat4 rest; uniform vec2 size, origin, tile; varying vec3 vP;
      void main() {
        vec4 c = rest * vec4(vP, 1.);
        vec2 px = origin + (c.xy / c.w * vec2(.5, -.5) + .5) * size;
        gl_FragColor = vec4(texture2D(map, vec2(px.x, -px.y) / tile).rgb, 1.);
      }`
  }))
  clothMesh.position.set(cx, 0, cz)
  clothMesh.renderOrder = -2
  const shade = new THREE.Mesh(flat, new THREE.ShadowMaterial({ color: '#061326', opacity: 0.55, depthWrite: false }))
  shade.position.set(cx, 0.1, cz)
  shade.receiveShadow = true
  shade.renderOrder = -1
  scene.add(clothMesh, shade)

  // ── The pieces ─────────────────────────────────────────────────────
  const kit = createAssemblyKit({ meshUrl: u => u.replace('/assets/previews/', '/assets/previews/game/') })
  // The plastics in the site's pictures (scripts/blender/render_site.py).
  const COLORS = { 'blue-grey': '#aebccd', 'black-hull': '#4c4c55', 'black': '#424249', 'wood': '#7d5230', 'white': '#e9e5da', 'green': '#76b05e', 'rock': '#ec8745', 'reef': '#e0a7b4', 'neon-green': '#7ee04a' }
  for (const [k, c] of Object.entries(COLORS)) {
    kit.material(k).color.set(c)
    kit.sailMaterial(k).color.set(c)
  }
  // Metal needs something to reflect, and there's nothing here but cloth.
  Object.assign(kit.material('gunmetal'), { metalness: 0, roughness: 0.42 }).color.set('#3b3b42')
  const plain = (color: string) => new THREE.MeshStandardMaterial({ color, roughness: 0.45, side: THREE.DoubleSide })
  const gold = plain('#dba632'), ink = plain('#303036')
  const own = (n: string) => loadGeometry(kit.meshUrl(`/assets/previews/${n}.glb`))

  const solid = (o: THREE.Object3D) => o.traverse((m) => { m.castShadow = m.receiveShadow = true })

  async function boat(key: string): Promise<Boat> {
    const [rig, mast, field, emblem] = await Promise.all([
      kit.buildShip(key, null, ['coin-brace-for-impact', 'movement-wheel']),
      own('flags/flag-mast'), own(`flags/flag-${key}-field`), own(`flags/flag-${key}-emblem`)
    ])
    const box = new THREE.Box3()
    for (const m of rig.hull) { m.geometry.computeBoundingBox(); box.union(m.geometry.boundingBox!) }
    const c = box.getCenter(new THREE.Vector3())
    const frame = new THREE.Group()
    frame.matrixAutoUpdate = false
    frame.matrix.copy(HULL_TO_SCENE).multiply(new THREE.Matrix4().makeTranslation(-c.x, -c.y, 0.5))
    frame.add(rig.group)

    // Both masts have the slot; the back one flies the press-out flag.
    const at = data.ships[key]!.placements.filter(p => p.part === 'mast').map(p => p.at!).sort((a, b) => a[0] - b[0])
    const back = rig.masts.length - 1
    rig.masts.forEach((m, i) => {
      m.mesh.geometry = mast
      m.mesh.matrix.makeTranslation(...at[i]!)
    })
    const [f, e] = key === 'corsairs' ? [ink, gold] : [gold, ink]
    const flag = [new THREE.Mesh(field, f), new THREE.Mesh(emblem, e)]
    for (const m of flag) {
      m.matrixAutoUpdate = false
      m.matrix.makeTranslation(at[back]![0], at[back]![1], at[back]![2] + data.parts.mast!.height!)
      rig.group.add(m)
    }

    const roles = new Map<string, Piece>()
    const piece = (name: string, meshes: THREE.Object3D[]) => roles.set(name, {
      meshes, pivot: null, home: meshes.map(o => ({ o, parent: o.parent!, matrix: o.matrix.clone() }))
    })
    rig.masts.forEach((m, i) => piece(`mast:${i}`, [m.mesh, ...m.sails, ...(i === back ? flag : [])]))
    rig.cargo.forEach((m, i) => piece(`cargo:${i}`, [m.mesh]))

    const root = new THREE.Group(), sway = new THREE.Group()
    sway.add(frame)
    root.add(sway)
    solid(root)
    scene.add(root)
    return { key, root, sway, rig, roles, hull: rig.hull.map(m => m.geometry), frame: frame.matrix.clone() }
  }

  async function terrain(part: string, color: string, at: [number, number], turn: number) {
    const m = await kit.buildPart(part, color)
    const frame = new THREE.Group()
    frame.matrixAutoUpdate = false
    frame.matrix.copy(HULL_TO_SCENE)
    frame.add(m)
    const g = new THREE.Group()
    g.add(frame)
    g.position.set(at[0] * MM, 0, at[1] * MM)
    g.rotation.y = turn
    solid(g)
    scene.add(g)
    return { g, frame, m }
  }

  const tex = new THREE.TextureLoader().loadAsync('/assets/images/site/sea-calm.webp')
  const [you, them, isle, , , pole, field, emblem, ballGeom] = await Promise.all([
    boat('queens-fleet'), boat('corsairs'),
    terrain('island', 'green', L.island, 0.5), terrain('rock1', 'rock', L.rock, 0.6), terrain('reef', 'reef', L.reef, 0),
    own('flags/flag-mast-short'), own('flags/flag-queens-fleet-field'), own('flags/flag-queens-fleet-emblem'), own('parts/cannonball')
  ])
  const t = await tex
  t.wrapS = t.wrapT = THREE.RepeatWrapping
  t.generateMipmaps = false
  t.minFilter = THREE.LinearFilter
  cloth.map.value = t
  cloth.tile.value.set(1400, 1400 * t.image.height / t.image.width)

  // The island flies your flag, planted in the hole in the middle.
  {
    const pos = isle.m.geometry.getAttribute('position')
    let top = 0
    for (let i = 0; i < pos.count; i++) if (Math.hypot(pos.getX(i), pos.getY(i)) < 4) top = Math.max(top, pos.getZ(i))
    const g = new THREE.Group()
    g.position.set(0, 0, top - 8)
    g.rotation.z = Math.PI / 2 - 0.5
    const f = new THREE.Mesh(field, gold), e = new THREE.Mesh(emblem, ink)
    f.position.z = e.position.z = data.parts['mast-short']!.height!
    g.add(new THREE.Mesh(pole, kit.material('wood')), f, e)
    isle.frame.add(g)
    solid(g)
  }

  // ── The ball ───────────────────────────────────────────────────────
  // It flies flat face first, with the cone behind (+Z is forward here).
  const ballMesh = (() => {
    const g = ballGeom.clone()
    g.computeBoundingBox()
    const c = g.boundingBox!.getCenter(new THREE.Vector3())
    g.translate(-c.x, -c.y, -c.z).rotateY(Math.PI)
    const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: '#7ee04a', roughness: 0.4, emissive: '#2c6a10', emissiveIntensity: 0.5 }))
    m.castShadow = true
    m.visible = false
    scene.add(m)
    return m
  })()
  const Z = new THREE.Vector3(0, 0, 1)
  function putBall(x: number, y: number, z: number, dir: THREE.Vector3, roll = 0) {
    ballMesh.visible = true
    ballMesh.position.set(x * MM, z * MM + 5, y * MM)
    ballMesh.quaternion.setFromUnitVectors(Z, dir.normalize())
    if (roll) ballMesh.rotateZ(roll)
  }

  // ── Aiming ─────────────────────────────────────────────────────────
  // A row of dots along the way the gun points, at the height the ball
  // flies, gold when the shot would hit.
  const DOTS = 14
  const dots = new THREE.InstancedMesh(new THREE.SphereGeometry(1.7, 12, 8), new THREE.MeshBasicMaterial({ color: '#ffffff', toneMapped: false }), DOTS)
  dots.frustumCulled = false
  scene.add(dots)
  const HOT = new THREE.Color('#ffc94d'), COLD = new THREE.Color('#dbe6f2')

  // Where a sail would leave you: a pale copy of the hull, and a dot a click.
  const ghostMat = new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: 0.8, transparent: true, opacity: 0.5, depthWrite: false })
  const ghost = new THREE.Group()
  {
    const f = new THREE.Group()
    f.matrixAutoUpdate = false
    f.matrix.copy(you.frame)
    // One layer of see-through, so the inside of the hull doesn't show.
    const first = new THREE.MeshBasicMaterial({ colorWrite: false })
    for (const g of you.hull) {
      const a = new THREE.Mesh(g, first), b = new THREE.Mesh(g, ghostMat)
      a.renderOrder = 1
      b.renderOrder = 2
      f.add(a, b)
    }
    ghost.add(f)
    ghost.visible = false
    scene.add(ghost)
  }
  // Where someone clicked, while the turn under way ends.
  const mark = new THREE.Mesh(new THREE.RingGeometry(6, 9, 32).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#ffc94d', depthWrite: false, toneMapped: false }))
  mark.visible = false
  scene.add(mark)
  const track = new THREE.InstancedMesh(new THREE.CircleGeometry(2.6, 20).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#ffffff', transparent: true, opacity: 0.8, depthWrite: false, toneMapped: false }), 3)
  track.frustumCulled = false
  track.position.y = 0.6
  track.visible = false
  scene.add(track)

  // ── The game ───────────────────────────────────────────────────────
  let G = engine.G
  const mine = () => G.players[YOU]!.ships[0] as Ship | undefined
  const theirs = () => G.players[THEM]!.ships[0] as Ship | undefined
  const boatOf = (s: { owner: number }) => (s.owner === YOU ? you : them)
  type Aim = { slotIdx: number, elev: 'flat' | 'lob', good: boolean }
  let aim: Aim | null = null

  // Who has the white ship. `quiet` lasts to the end of a turn that began
  // before the visitor joined in: nothing in it is about them.
  let auto = opts.auto, quiet = opts.auto, held = opts.auto && opts.held
  let hurry = false
  let next: (() => void) | null = null
  const tell = (e: HeroEvent) => { if (!quiet) opts.onEvent(e) }

  /** Somewhere else to start, so no two of the battles they play alone are the same. */
  function anyStart(): [Pose, Pose] | null {
    const a = mine()!, b = theirs()!
    for (let i = 0; i < 400; i++) {
      for (const s of [a, b]) Object.assign(s, { x: Math.random() * L.w, y: Math.random() * L.h, h: Math.random() * Math.PI * 2 })
      const d = Math.hypot(a.x - b.x, a.y - b.y)
      if (d > 15 && d < 26 && engine.poseGap(a, a).gap > 1.6 && engine.poseGap(b, b).gap > 1.6) return [{ x: a.x, y: a.y, h: a.h }, { x: b.x, y: b.y, h: b.h }]
    }
    return null
  }

  function newTable(anywhere = false) {
    G = engine.newGame({ seats: [{ faction: 'queens_fleet', name: 'You' }, { faction: 'corsairs', name: 'Corsairs' }], table: 'rect', setup: 'custom' })
    G.table = { shape: 'rect', w: L.w, h: L.h }
    G.terrain = [
      { type: 'island', x: L.island[0], y: L.island[1], r: engine.TERRAIN_DEFS.island!.r, owner: YOU, id: 0 },
      { type: 'rock', x: L.rock[0], y: L.rock[1], r: engine.TERRAIN_DEFS.rock!.r, owner: null, id: 1 },
      { type: 'reef', x: L.reef[0], y: L.reef[1], r: engine.TERRAIN_DEFS.reef!.r, owner: null, id: 2 }
    ]
    // One ship each, and no coins.
    for (const [p, at] of [[YOU, L.you], [THEM, L.them]] as const) {
      const seat = G.players[p]!
      seat.ships.length = 1
      Object.assign(seat.ships[0]!, at, { placed: true })
      for (const k of Object.keys(seat.coins)) seat.coins[k] = 0
    }
    G.bag = []
    if (anywhere && !anyStart()) { Object.assign(mine()!, L.you); Object.assign(theirs()!, L.them) }
    G.phase = 'play'
    engine.beginTurn()
  }

  function putBoat(b: Boat, p: Pose) {
    b.root.position.set(p.x * MM, 0, p.y * MM)
    b.root.rotation.y = -p.h
  }

  /** Plug the ship's cannon into the hole this slot is. */
  function putGun(b: Boat, sock: number) {
    const s = data.ships[b.key]!.sockets!.cannon![sock]
    const gun = b.rig.cannons[0]?.mesh
    if (s && gun) gun.matrix.copy(placeMatrix(s.at, s.rotZ ?? 0, data.parts.cannon!.anchor as Vec3))
  }

  /** The gun with the best chance at the other ship, or failing that the one pointing nearest to it. */
  function bestAim(ship: Ship, foe = theirs()): Aim {
    const shot = engine.aiBestShot(ship, { noIsland: true })
    if (shot) return { slotIdx: shot.slotIdx, elev: shot.elev, good: shot.ev > 4 }
    let best = 0, off = Infinity
    if (foe) {
      engine.shipSlots(ship).forEach((sl, i) => {
        const w = engine.slotWorld(ship, sl)
        const d = Math.abs(engine.angleDiff(engine.headingTo(foe.x - w.x, foe.y - w.y), w.h))
        if (d < off) { off = d; best = i }
      })
    }
    return { slotIdx: best, elev: 'flat', good: false }
  }

  const M4 = new THREE.Matrix4()
  function drawAim(ship: Ship, a: Aim | null) {
    dots.visible = !!a
    if (!a) return
    const sl = engine.shipSlots(ship)[a.slotIdx]!, w = engine.slotWorld(ship, sl)
    const tr = engine.traceShot({ ship }, w.x, w.y, engine.aimedShot(w.h, a.elev, sl.z))
    const end = Math.min(tr.s, 44), step = 2.6
    for (let i = 0; i < DOTS; i++) {
      const s = 1.6 + i * Math.max(step, end / DOTS)
      const p = engine.pathAt(tr.path, s)
      const k = s < end ? 1 - 0.45 * (i / DOTS) : 0
      M4.makeScale(k, k, k).setPosition(p.x * MM, p.z * MM + 5, p.y * MM)
      dots.setMatrixAt(i, M4)
    }
    dots.instanceMatrix.needsUpdate = true
    ;(dots.material as THREE.MeshBasicMaterial).color.copy(a.good ? HOT : COLD)
  }

  function showAim() {
    const s = mine()
    if (!s || busy || auto || G.phase !== 'play') { drawAim(s as Ship, null); return }
    aim = bestAim(s)
    putGun(you, engine.shipSlots(s)[aim.slotIdx]!.sock as number)
    drawAim(s, aim)
    tell({ type: 'aim', good: aim.good })
  }

  // ── Moving pictures ────────────────────────────────────────────────
  type Anim = { t: number, ms: number, step: ((p: number) => void) | null, done: () => void }
  const anims = new Set<Anim>()
  const pace = opts.still ? 0.6 : 1
  function run(ms: number, step: ((p: number) => void) | null) {
    return new Promise<void>((done) => {
      anims.add({ t: 0, ms: ms * pace, step, done })
      wake(!!step)
    })
  }
  const wait = (ms: number) => run(ms, null)

  async function sailTo(b: Boat, from: Pose, plan: { start: Pose, end: Pose, moved: number, planned: number, stoppedBy: string | null }) {
    const turn = engine.angleDiff(plan.start.h, from.h)
    // The bow swings about the rudder, then the wheel clicks along.
    if (Math.abs(turn) > 0.01) {
      const ship = { len: engine.FACTION_DEFS[b.key.replace('-', '_')]!.len }
      await run(200 + Math.abs(turn) * 280, p => putBoat(b, engine.pivotPose(ship, from, from.h + turn * ease(p))))
    }
    const len = plan.moved, dx = plan.end.x - plan.start.x, dy = plan.end.y - plan.start.y
    for (let d = 0; d < len - 1e-4;) {
      const seg = Math.min(engine.CLICK_LEN, len - d), a = d
      await run(110 + 200 * seg / engine.CLICK_LEN, (p) => {
        const k = (a + seg * ease(p)) / len
        putBoat(b, { x: plan.start.x + dx * k, y: plan.start.y + dy * k, h: plan.end.h })
      })
      d += seg
    }
    if (plan.stoppedBy && plan.moved < plan.planned - 0.05) await rock(b, 0.05, 0)
    putBoat(b, plan.end)
  }

  /** A knock that settles: `roll` about the keel, `pitch` over the bow. */
  function rock(b: Boat, pitch: number, roll: number, ms = 380) {
    return run(ms, (p) => {
      const k = Math.sin(p * Math.PI * 3) * (1 - p) * (1 - p)
      b.sway.rotation.set(pitch * k, 0, roll * k)
    })
  }

  const V = new THREE.Vector3(), D = new THREE.Vector3()
  async function flyBall(o: { x: number, y: number }, shot: Shot, stopS: number) {
    const path = engine.shotPath(o.x, o.y, shot)
    // A little slower than life, so the eye can follow it.
    await run(260 + stopS * 17, (p) => {
      const s = stopS * (1 - Math.pow(1 - p, 1.35))
      const a = engine.pathAt(path, s), b = engine.pathAt(path, s + 0.4)
      if (Math.hypot(b.x - a.x, b.y - a.y) > 1e-4) D.set(b.x - a.x, (b.z - a.z) * 0.9, b.y - a.y)
      putBall(a.x, a.y, a.z, D, s * 0.35)
    })
    return D.clone()
  }

  /** After a hit the ball drops back onto the cloth. It can't hit anything else. */
  function dropBall(dir: THREE.Vector3) {
    const a = ballMesh.position.clone(), side = Math.random() < 0.5 ? -1 : 1
    const back = new THREE.Vector3(-dir.x, 0, -dir.z).normalize().applyAxisAngle(new THREE.Vector3(0, 1, 0), side * (0.5 + Math.random() * 0.6))
    return run(620, (p) => {
      const d = 34 * (1 - (1 - p) * (1 - p))
      const fall = p < 0.45 ? 1 - (p / 0.45) ** 2 : 0
      const hop = p < 0.45 ? Math.sin(p / 0.45 * Math.PI) * 5 : Math.sin((p - 0.45) / 0.55 * Math.PI) * 4 * (1 - p)
      putBall((a.x + back.x * d) / MM, (a.z + back.z * d) / MM, Math.max(0, (a.y - 5) * fall + hop) / MM, V.copy(back).setY(-0.05), p * 7)
    })
  }

  /** Put a set of meshes on one pivot in the scene, at the middle of their foot. */
  function liftOff(meshes: THREE.Object3D[]) {
    const box = new THREE.Box3()
    for (const m of meshes) { m.updateWorldMatrix(true, false); box.expandByObject(m, true) }
    const g = new THREE.Group()
    box.getCenter(g.position)
    g.position.y = box.min.y
    scene.add(g)
    g.updateMatrixWorld(true)
    for (const m of meshes) g.attach(m)
    return g
  }

  /** A fitting comes off, lies on the cloth, and whoever shot it off takes it. */
  async function loseFitting(b: Boat, role: string, dir: THREE.Vector3, taker: number) {
    const piece = b.roles.get(role)
    if (!piece) return
    const g = piece.pivot = liftOff(piece.meshes)
    const from = g.position.clone()
    // It falls the way the ball was going. A mast ends up lying on its sail.
    const d = V.set(dir.x, 0, dir.z).normalize().clone()
    const bow = new THREE.Vector3(Math.sin(-b.root.rotation.y), 0, -Math.cos(b.root.rotation.y))
    const end = new THREE.Quaternion()
    if (role.startsWith('mast')) {
      const was = new THREE.Matrix4().makeBasis(bow.clone().cross(new THREE.Vector3(0, 1, 0)), new THREE.Vector3(0, 1, 0), bow.clone().negate())
      const up = new THREE.Vector3(0, 1, 0)
      const is = new THREE.Matrix4().makeBasis(d.clone().cross(up), d, up)
      end.setFromRotationMatrix(is.multiply(was.invert()))
    } else end.setFromAxisAngle(new THREE.Vector3(d.z, 0, -d.x), Math.PI / 2)
    // How high its pivot sits once it lies flat.
    g.quaternion.copy(end)
    g.updateMatrixWorld(true)
    const rest = from.y - new THREE.Box3().setFromObject(g, true).min.y
    g.quaternion.identity()
    const start = g.quaternion.clone(), out = role.startsWith('mast') ? 26 : 42
    await run(720, (p) => {
      const k = Math.min(1, p / 0.62)
      g.quaternion.slerpQuaternions(start, end, k * k)
      const y = p < 0.62 ? from.y + (rest - from.y) * k * k + Math.sin(k * Math.PI) * 12 : rest + Math.abs(Math.sin((p - 0.62) / 0.38 * Math.PI)) * 4
      g.position.set(from.x + d.x * out * ease(p), y, from.z + d.z * out * ease(p))
    })
    take(g, taker, 900)
  }

  /** The prize goes off the table to the player who won it. */
  async function take(g: THREE.Group, taker: number, after: number) {
    await wait(after)
    const a = g.position.clone(), z = taker === YOU ? cz + 620 : -520
    await run(620, (p) => {
      const k = p * p
      g.position.set(a.x, a.y + 90 * ease(Math.min(1, p * 1.6)), a.z + (z - a.z) * k)
    })
    g.visible = false
  }

  function restore() {
    for (const b of [you, them]) {
      for (const piece of b.roles.values()) {
        for (const h of piece.home) { h.parent.add(h.o); h.o.matrix.copy(h.matrix) }
        piece.pivot?.removeFromParent()
        piece.pivot = null
      }
      scene.add(b.root)
      b.root.visible = true
      b.root.scale.setScalar(1)
      b.sway.rotation.set(0, 0, 0)
    }
  }

  // ── Turns ──────────────────────────────────────────────────────────
  let busy = false
  let dead = false
  function setBusy(v: boolean) {
    busy = v
    hover = null
    ghost.visible = track.visible = false
    if (v) dots.visible = false
    else showAim()
    tell({ type: 'busy', busy: v })
    wake()
  }

  async function play(p: number, a: Record<string, unknown>) {
    const res = engine.act(p, a)
    for (const e of res.events) {
      if (dead) return
      if (e.e === 'move') await sailTo(p === YOU ? you : them, e.from, e.plan)
      if (e.e === 'shot') {
        const b = p === YOU ? you : them, foe = p === YOU ? them : you
        rock(b, 0, 0.03, 260)
        const dir = await flyBall(e.origin, e.shot, e.stopS)
        const by = p === YOU ? 'you' as const : 'them' as const
        if (e.kind === 'ship' && e.target) {
          const side = Math.sign(dir.x * Math.cos(foe.root.rotation.y) - dir.z * Math.sin(foe.root.rotation.y)) || 1
          rock(foe, 0, -0.13 * side)
          dropBall(dir)
          if (e.res === 'sunk') {
            tell({ type: 'shot', by, what: 'sunk' })
            // The shooter keeps the hull.
            await wait(500)
            await take(foe.root, p, 0)
          } else if (e.lost != null) {
            const ship = foe === you ? mine()! : theirs()!
            const lay = engine.fittingLayout(ship), kind = lay[e.lost]!.kind
            const role = `${kind}:${lay.slice(0, e.lost).filter(f => f.kind === kind).length}`
            tell({ type: 'shot', by, what: e.res === 'dead' ? 'dead' : kind as 'mast' | 'cargo' })
            await loseFitting(foe, role, dir, p)
          }
        } else {
          const what = e.kind === 'terrain' ? G.terrain.reduce((n, t) => (Math.hypot(t.x - e.x, t.y - e.y) < Math.hypot(n.x - e.x, n.y - e.y) ? t : n)).type : 'miss'
          tell({ type: 'shot', by, what: what as 'miss' })
          if (e.kind === 'terrain') await dropBall(dir)
          else await wait(200)
        }
      }
    }
  }

  /** Your turn is one action and the sail forward. Then the Corsair has theirs. With no action given, the white ship's captain picks one. */
  async function turn(a?: Record<string, unknown>) {
    if (busy || dead || G.phase !== 'play') return
    setBusy(true)
    if (a) {
      await play(YOU, a)
      // A ship that fires still clicks forward.
      const s = mine()
      if (s && G.phase === 'play' && s.stage === 'click') await play(YOU, { t: 'move', ship: s.id, h: s.h, clicks: 1 })
      if (G.phase === 'play') engine.act(YOU, { t: 'endTurn' })
    } else await captain(YOU, 0.3)
    if (G.phase === 'play' && !dead) {
      await wait(a ? 260 : 700 + Math.random() * 500)
      // The web game's captain rarely misses at this range. This one passes up
      // a chance now and then, so most people win.
      await captain(THEM, 0.5)
    }
    if (dead) return
    if (quiet && !auto) return handOver()
    if ((G.phase as string) === 'over') {
      setBusy(false)
      tell({ type: 'over', won: G.winner === YOU })
    } else {
      ballMesh.visible = false // picked up at the end of the turn
      setBusy(false)
    }
  }

  /** The web game's captain plays a ship's turn, passing up `skip` of the shots. */
  async function captain(p: number, skip: number) {
    const s = p === YOU ? mine() : theirs()
    if (!s) return
    // They came to fight, so they leave the island alone.
    s.touchPrev = []
    ballMesh.visible = false
    let a = engine.aiShipTurn(s, {})
    if (a.t === 'fire' && Math.random() < skip) a = engine.isDead(s) ? { t: 'pass', ship: s.id } : engine.aiSailOn(s, {})
    if (a.t === 'fire') {
      putGun(boatOf(s), engine.shipSlots(s)[a.slot as number]!.sock as number)
      if (p === YOU) drawAim(s, { slotIdx: a.slot as number, elev: a.elev as 'flat', good: true })
      wake()
      await wait(p === YOU ? 650 : 240)
      dots.visible = false
    }
    await play(p, a)
    if (G.phase === 'play' && s.stage === 'click' && !dead) await play(p, engine.aiSailOn(s, {}))
    if (G.phase === 'play') engine.act(p, { t: 'endTurn' })
  }

  // ── Playing by themselves ──────────────────────────────────────────
  let loop = 0
  async function playAlone() {
    const id = ++loop
    const on = () => auto && id === loop && !dead
    let turns = 0
    while (on()) {
      if (G.phase !== 'play' || turns > 16) {
        await wait(1500)
        if (!on()) return
        await deal(true)
        turns = 0
      }
      await wait(900 + Math.random() * 900)
      if (!on()) return
      await turn()
      turns++
    }
  }

  /** Fade the ships out, set the table again and fade them in. */
  async function deal(anywhere: boolean) {
    setBusy(true)
    await run(350, (p) => { canvas.style.opacity = String(1 - p) })
    lay(anywhere)
    await run(450, (p) => { canvas.style.opacity = String(p) })
    canvas.style.opacity = ''
    if (dead) return
    if (quiet && !auto) return handOver()
    setBusy(false)
  }

  /** The visitor joins in, and `what` is what they did. The turn under way hurries to its end first. */
  function join(what: () => void, spot?: { x: number, y: number }) {
    if (!auto) return
    auto = held = false
    loop++
    next = what
    opts.onEvent({ type: 'auto', auto: false })
    if (spot) {
      mark.position.set(spot.x * MM, 0.7, spot.y * MM)
      mark.visible = true
    }
    if (!busy) return void handOver()
    hurry = true
    opts.onEvent({ type: 'busy', busy: true })
    wake()
  }

  async function handOver() {
    // Nobody wants a ship that's losing: they get a fresh pair.
    const s = mine(), foe = theirs()
    if (G.phase !== 'play' || !s || !foe || engine.isDead(s) || s.fit < foe.fit) {
      busy = true
      hurry = true
      await run(350, (p) => { canvas.style.opacity = String(1 - p) })
      lay(false)
      await run(450, (p) => { canvas.style.opacity = String(p) })
      canvas.style.opacity = ''
      if (dead) return
    }
    ballMesh.visible = mark.visible = false
    hurry = quiet = false
    setBusy(false)
    const n = next
    next = null
    n?.()
  }

  // Left alone for a while, they go back to playing by themselves.
  const LONG = 45000
  let lastTouch = performance.now()
  const touched = () => { lastTouch = performance.now() }
  const watch = setInterval(() => {
    if (!opts.auto || auto || dead) return
    if (busy || !seen || document.hidden) return touched()
    if (performance.now() - lastTouch < LONG) return
    showCourse(null)
    auto = quiet = true
    ballMesh.visible = dots.visible = false
    opts.onEvent({ type: 'auto', auto: true })
    wake()
    playAlone()
  }, 3000)

  function fire() {
    touched()
    if (auto) return join(fire)
    const s = mine()
    if (!s || !aim) return
    turn({ t: 'fire', ship: s.id, source: 'ship', slot: aim.slotIdx, elev: aim.elev })
  }

  function lay(anywhere: boolean) {
    restore()
    newTable(anywhere)
    ballMesh.visible = false
    putBoat(you, mine()!)
    putBoat(them, theirs()!)
    putGun(them, engine.shipSlots(theirs()!)[bestAim(theirs()!, mine()).slotIdx]!.sock as number)
    putGun(you, engine.shipSlots(mine()!)[bestAim(mine()!).slotIdx]!.sock as number)
  }

  function reset() {
    touched()
    lay(false)
    setBusy(false)
    tell({ type: 'reset' })
  }

  // ── Steering ───────────────────────────────────────────────────────
  type Course = { h: number, clicks: number }
  let hoverGood = false
  let hover: Course | null = null
  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2(), ground = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0)

  function aimRay(e: { clientX: number, clientY: number }) {
    const r = canvas.getBoundingClientRect()
    ndc.set((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2)
    ray.setFromCamera(ndc, camera)
  }
  const onThem = () => !!theirs() && ray.intersectObject(them.root, true).length > 0

  /** The point of the table under the pointer. Off to the side of it is the page, not the sea. */
  function seaPoint() {
    const p = ray.ray.intersectPlane(ground, V)
    if (!p) return null
    const x = p.x / MM, y = p.z / MM
    return x < -3 || y < -6 || x > L.w + 6 || y > L.h + 4 ? null : { x, y }
  }

  /** The course that takes your ship toward a point. */
  function courseTo(at = seaPoint()): Course | null {
    const s = mine()
    if (!s || !at || engine.isDead(s)) return null
    const { x, y } = at
    const d = Math.hypot(x - s.x, y - s.y)
    if (d < 2.5) return null
    return { h: engine.headingTo(x - s.x, y - s.y), clicks: clamp(Math.round(d / engine.CLICK_LEN), 1, s.moveCount) }
  }

  function showCourse(c: Course | null) {
    hover = c
    const s = mine()
    if (!c || !s || busy) {
      hoverGood = false
      if (ghost.visible) { ghost.visible = track.visible = false; if (!busy && s) drawAim(s, aim); wake() }
      return
    }
    const plan = engine.planMove(s, c.h, c.clicks, engine.pivotFor(s))
    ghost.visible = track.visible = true
    ghost.position.set(plan.end.x * MM, 0, plan.end.y * MM)
    ghost.rotation.y = -plan.end.h
    for (let i = 0; i < 3; i++) {
      const d = Math.min((i + 1) * engine.CLICK_LEN, plan.moved), on = i < c.clicks && (i + 1) * engine.CLICK_LEN <= plan.moved + 0.05
      const f = { x: Math.sin(plan.end.h), y: -Math.cos(plan.end.h) }
      const k = on ? 1 : 0
      M4.makeScale(k, k, k).setPosition((plan.start.x + f.x * d) * MM, 0, (plan.start.y + f.y * d) * MM)
      track.setMatrixAt(i, M4)
    }
    track.instanceMatrix.needsUpdate = true
    // Show the gun you'd have from there.
    const was = { x: s.x, y: s.y, h: s.h }
    Object.assign(s, plan.end)
    const a = bestAim(s)
    drawAim(s, a)
    Object.assign(s, was)
    hoverGood = a.good
    ghostMat.color.copy(a.good ? HOT : COLD)
    wake()
  }

  function sail(c: Course) {
    const s = mine()
    if (s && !engine.isDead(s)) turn({ t: 'move', ship: s.id, h: c.h, clicks: c.clicks })
  }

  // ── Camera ─────────────────────────────────────────────────────────
  // At rest it frames the table in the picture's box. It leans a couple of
  // degrees after the pointer, so you see round the ships.
  const lean = { x: 0, y: 0, tx: 0, ty: 0 }
  const target = new THREE.Vector3(cx, 0, cz)
  let dist = 1000
  function placeCamera(yaw: number, pitch: number) {
    const cp = Math.cos(pitch)
    camera.position.set(target.x + dist * cp * Math.sin(yaw), target.y + dist * Math.sin(pitch), target.z + dist * cp * Math.cos(yaw))
    camera.lookAt(target)
    camera.updateMatrixWorld(true)
  }
  /** Back off until the table and the masts standing on it fit the picture's box. */
  function frameTable(aspect: number) {
    camera.clearViewOffset()
    camera.aspect = aspect
    camera.updateProjectionMatrix()
    const pts: THREE.Vector3[] = []
    for (const x of [0, L.w * MM]) for (const [y, z] of [[0, 0], [60, 0], [0, L.h * MM], [60, L.h * MM]]) pts.push(new THREE.Vector3(x, y, z))
    target.set(cx, 0, cz)
    let lo = 300, hi = 5000
    for (let i = 0; i < 26; i++) {
      dist = (lo + hi) / 2
      placeCamera(0, deg(L.pitch))
      let top = -9, bottom = 9, side = 0
      for (const p of pts) { V.copy(p).project(camera); top = Math.max(top, V.y); bottom = Math.min(bottom, V.y); side = Math.max(side, Math.abs(V.x)) }
      // Keep the table in the middle, top to bottom.
      target.z -= (top + bottom) / 2 * dist * Math.tan(deg(L.fov / 2)) / Math.sin(deg(L.pitch))
      if ((top - bottom) / 2 < 0.98 && side < 0.98) hi = dist
      else lo = dist
    }
    placeCamera(0, deg(L.pitch))
  }

  let W = 0, H = 0
  function resize() {
    const r = host.getBoundingClientRect(), s = opts.stage.getBoundingClientRect()
    if (!r.width || !r.height || !s.width) return
    W = r.width
    H = r.height
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, isCoarse() ? 2 : 1.75))
    renderer.setSize(W, H, false)
    frameTable(s.width / s.height)
    // The canvas shows more than the box: the same view, carried on past its edges.
    camera.setViewOffset(s.width, s.height, r.left - s.left, r.top - s.top, W, H)
    camera.updateProjectionMatrix()
    cloth.rest.value.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
    cloth.size.value.set(W, H)
    cloth.origin.value.set(r.left + window.scrollX, r.top + window.scrollY)
    if (canvas.isConnected) draw()
  }

  // ── Frames ─────────────────────────────────────────────────────────
  let raf = 0, last = 0, seen = true
  let slow = 0, drawn = 0
  let dirty = true
  function draw() {
    dirty = false
    placeCamera(lean.x * deg(3), deg(L.pitch) + lean.y * deg(1.6))
    renderer.render(scene, camera)
  }
  function wake(change = true) {
    dirty ||= change
    if (raf || dead || !seen || document.hidden || !canvas.isConnected) return
    last = 0
    raf = requestAnimationFrame(tick)
  }
  function tick(now: number) {
    raf = 0
    if (!seen || document.hidden) return
    const dt = last ? Math.min(60, now - last) : 16
    // Twenty frames in a row over 40 ms: draw fewer pixels.
    slow = last && now - last > 40 ? slow + 1 : 0
    if (slow > 20 && renderer.getPixelRatio() > 1) {
      slow = 0
      renderer.setPixelRatio(1)
    } else if (slow > 60 && auto && !held) {
      // Still too much for this device, so it stops until someone wants to play.
      slow = 0
      held = true
      opts.onEvent({ type: 'tooSlow' })
    }
    last = now
    if (!held) {
      const gone = dt * (hurry ? 5 : quiet ? 0.85 : 1)
      for (const a of [...anims]) {
        a.t += gone
        const p = Math.min(1, a.t / a.ms)
        if (a.step) { a.step(p); dirty = true }
        if (p >= 1) { anims.delete(a); a.done() }
      }
    }
    const k = 1 - Math.exp(-dt / 130)
    lean.x += (lean.tx - lean.x) * k
    lean.y += (lean.ty - lean.y) * k
    const leaning = Math.abs(lean.tx - lean.x) + Math.abs(lean.ty - lean.y) > 0.002
    // While it plays itself a phone draws 30 frames a second, to save its battery.
    if ((dirty || leaning) && !(auto && isCoarse() && now - drawn < 28)) {
      drawn = now
      draw()
    }
    const moving = dirty || leaning || (!held && anims.size > 0)
    // Finishing one step starts the next in a microtask, so look again after it.
    if (moving) raf = requestAnimationFrame(tick)
    else Promise.resolve().then(() => Promise.resolve()).then(() => { if (dirty || (!held && anims.size)) { if (!raf && seen && !document.hidden) raf = requestAnimationFrame(tick) } })
  }

  // ── Hands on ───────────────────────────────────────────────────────
  let pending: PointerEvent | null = null
  function onMove(e: PointerEvent) {
    if (e.pointerType !== 'mouse') return
    touched()
    if (!opts.still) {
      const r = canvas.getBoundingClientRect()
      lean.tx = clamp((e.clientX - r.left) / r.width * 2 - 1, -1, 1)
      lean.ty = clamp((e.clientY - r.top) / r.height * 2 - 1, -1, 1)
    }
    if (!pending) {
      requestAnimationFrame(() => {
        const ev = pending
        pending = null
        if (!ev || dead) return
        aimRay(ev)
        if (auto) { host.style.cursor = seaPoint() || onThem() ? 'pointer' : ''; return }
        if (busy || G.phase !== 'play') return
        const foe = onThem()
        const c = foe ? null : courseTo()
        host.style.cursor = foe || c ? 'pointer' : ''
        showCourse(c)
      })
    }
    pending = e
    wake()
  }
  function onLeave() {
    lean.tx = lean.ty = 0
    pending = null
    host.style.cursor = ''
    showCourse(null)
    wake()
  }
  // A click, not a press: on a phone a drag still scrolls the page.
  function onClick(e: MouseEvent) {
    touched()
    if (auto) {
      aimRay(e)
      if (onThem()) return join(fire)
      const at = seaPoint()
      if (at) join(() => { const c = courseTo(at); if (c) sail(c) }, at)
      return
    }
    if (busy || G.phase !== 'play') return
    aimRay(e)
    if (onThem()) return fire()
    const c = courseTo()
    if (c) sail(c)
  }
  /** Turn the course being set by `by` (a key press). */
  function steer(by: number) {
    touched()
    if (auto) return join(() => steer(by))
    // Keys pressed before the ship is theirs all count.
    if (next) { const n = next; next = () => { n(); steer(by) }; return }
    const s = mine()
    if (!s || busy || G.phase !== 'play' || engine.isDead(s)) return
    const h = (hover?.h ?? s.h) + by
    showCourse({ h, clicks: s.moveCount })
  }
  function go() {
    touched()
    if (auto) return join(go)
    if (next) { const n = next; next = () => { n(); go() }; return }
    const s = mine()
    if (s && !busy && G.phase === 'play') sail(hover ?? { h: s.h, clicks: s.moveCount })
  }

  host.addEventListener('pointermove', onMove)
  host.addEventListener('pointerleave', onLeave)
  host.addEventListener('click', onClick)
  const sizes = new ResizeObserver(resize)
  sizes.observe(host)
  sizes.observe(opts.stage)
  const sight = new IntersectionObserver(([e]) => { seen = !!e?.isIntersecting; if (seen) wake() })
  sight.observe(host)
  const onShow = () => wake()
  document.addEventListener('visibilitychange', onShow)

  reset()
  resize()
  // Shaders build on the side, so the page doesn't stutter as it starts.
  dots.visible = ghost.visible = track.visible = mark.visible = ballMesh.visible = true
  await renderer.compileAsync(scene, camera)
  ghost.visible = track.visible = mark.visible = ballMesh.visible = false
  showAim()
  draw()
  host.appendChild(canvas)
  if (auto) playAlone()

  return {
    fire, reset, steer, go,
    /** Stop or carry on the self-playing. */
    hold(v: boolean) {
      if (!auto) return
      held = v
      slow = 0
      wake()
    },
    /** For scripts that film or test it. */
    state: () => ({ auto, held, fit: [mine()?.fit ?? 0, theirs()?.fit ?? 0], busy, over: G.phase === 'over', won: G.winner === YOU, good: !!aim?.good, hoverGood }),
    ballAt() {
      if (!ballMesh.visible) return null
      const r = canvas.getBoundingClientRect(), p = ballMesh.position.clone().project(camera)
      return { x: r.left + (p.x + 1) / 2 * r.width, y: r.top + (1 - p.y) / 2 * r.height }
    },
    aim(by: number, clicks = 3) { const s = mine(); if (s) showCourse({ h: s.h + by, clicks }) },
    /** The still picture shown before this loads (scripts/site/hero_poster.mjs): the box alone, on nothing. */
    picture(w: number, h: number) {
      lay(false)
      clothMesh.visible = dots.visible = false
      renderer.setPixelRatio(1)
      renderer.setSize(w, h, false)
      frameTable(w / h)
      renderer.render(scene, camera)
      const url = canvas.toDataURL('image/png')
      clothMesh.visible = true
      resize()
      showAim()
      draw()
      return url
    },
    destroy() {
      dead = true
      cancelAnimationFrame(raf)
      clearInterval(watch)
      anims.clear()
      sizes.disconnect()
      sight.disconnect()
      document.removeEventListener('visibilitychange', onShow)
      host.removeEventListener('pointermove', onMove)
      host.removeEventListener('pointerleave', onLeave)
      host.removeEventListener('click', onClick)
      host.style.cursor = ''
      canvas.remove()
      kit.dispose()
      renderer.dispose()
    }
  }
}

export type HeroGame = Awaited<ReturnType<typeof createHeroGame>>
