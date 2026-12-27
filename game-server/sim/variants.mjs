// Rule variants for the simulator: the place to try an idea.
//
// A variant is a named change to the rulebook. Name one on the command line
// (`--variants deploy`), give it arguments after colons (`deploy:18`), and
// stack several with `+` (`deploy:12+dash`). Each entry is a spec, or a
// function from its arguments to a spec. A spec can have:
//
//   label        short name for the tables
//   rule         the rule as it would read in the rulebook
//   opts         extra newGame options (winds, stalemate)
//   table        play on this table instead of the scenario's (a TABLES id)
//   patch        [{ find, replace }] exact-once edits to the engine source,
//                for a change in the middle of a function
//   apply(X)     runs once on the variant's own engine: set constants
//                (X.VP_PRIZE_FITTING = 6) or wrap functions (wrap(X, 'beginTurn', ...))
//   afterSetup(X) runs after each newGame, before the first action
//
// X is every top-level name in the engine (see engine.mjs): constants,
// rule functions, the computer captain's functions and X.G, the game.
// When a rule changes what a good move is, teach the computer about it too
// (wrap aiEvalPose for where to sail, set X.__simIslandValue for which
// islands to go for), or the test measures a computer that ignores it.

/** Replace obj[name] with make(original). */
export function wrap(obj, name, make) {
  const orig = obj[name];
  if (typeof orig !== 'function') throw new Error(`wrap: ${name} is not a function`);
  obj[name] = make(orig);
}

/** The round the game is in (1 = everyone's first turn). */
export const roundOf = X => Math.floor((X.G.turn - 1) / X.G.order.length) + 1;

const IN = 2.54;
const HIT = ['fitting', 'dead', 'sunk'];

/** May ship s deploy at pose ps under the deploy limits (cfg in cm), with these enemy ships already down? */
export function deployOk(X, s, ps, cfg, enemies) {
  if (cfg.clear && X.islands().some(t => X.shoreGap(s, t, ps) < cfg.clear)) return false;
  if (cfg.gap && enemies.some(e => X.segSegDist(X.shipSeg(s, ps), X.shipSeg(e)) - s.wid / 2 - e.wid / 2 < cfg.gap)) return false;
  return true;
}

/** Add `bonus(p)` points to every seat's score, wherever the engine scores. */
function addScore(X, bonus) {
  wrap(X, 'scoreBreakdown', orig => () => {
    const sc = orig();
    for (const p of X.G.order) { const b = bonus(p); sc[p].base += b; sc[p].total += b; sc[p].extra = (sc[p].extra || 0) + b; }
    return sc;
  });
}

import { v9 } from './v09.mjs';
export const VARIANTS = {
  // The v0.9 rule mixes; the switches are listed in v09.mjs.
  v9,
  // Not a rule: a clumsier table. Shots spray wider and the captain picks its moves less carefully.
  clumsy: (deg = 10, fog = 12) => ({ label: `Clumsy ${deg}/${fog}`, rule: 'Players who miss more and sail less precisely.', patch: [{ find: 'return sc + rand() * 1.5;', replace: `return sc + rand() * ${fog};` }], apply(X) { X.SPREAD_MAX = deg * Math.PI / 180; X.MUZZLE_V_SD = 0.15; } }),
  // The recommended v0.9. v09:<switches> adds to it, a leading x drops one (v09:xsalv).
  v09: (extra = '') => {
    let k = 'alt.salv.wreck.auto.coin.rv.mc2.fav.qfit3.stnone.vp7.rel.rev1.qmc4.stmc3.trmc5.imc6.ilmc6.trstart2.istart4.mix2.ilnr.nohome.noigun.nohold.shop.fsplus.p210200.land2.lam40.sd30.wake.wk.cpt4.one.brh.brd2.ilstart3.cw15.norc.sc2.shsc0.trl3.qstart0.ststart1.strict.any.out'.split('.');
    for (const e of String(extra).split('.').filter(Boolean)) { const n = e.replace(/^x/, '').replace(/-?\d+$/, ''); k = k.filter(q => q.replace(/-?\d+$/, '') !== n); if (e === n || !e.startsWith('x')) k.push(e); }
    return v9(k.join('.'));
  },

  reload: { label: 'Reload', rule: 'Leave the cannon in the ship after it fires. On its next turn that ship clears the cannon and cannot fire.', apply(X) {
    wrap(X, 'beginTurn', o => () => { o(); for (const s of X.G.players[X.G.active].ships) { s.reload = !!s.firedLast; s.firedLast = false; } });
    wrap(X.ACTIONS, 'fire', o => (p, a) => { const s = X.shipById(a.ship); const v = o(p, a); if (s) s.firedLast = true; return v; });
    wrap(X, 'aiBestShot', o => (s, k) => (s.reload ? null : o(s, k))); } },
  reload3: { label: 'Reload, not Industry', rule: 'Reload, but The Industry never has to.', apply(X) {
    wrap(X, 'beginTurn', o => () => { o(); for (const s of X.G.players[X.G.active].ships) { s.reload = !!s.firedLast && s.guns !== 'industry'; s.firedLast = false; } });
    wrap(X.ACTIONS, 'fire', o => (p, a) => { const s = X.shipById(a.ship); const v = o(p, a); if (s) s.firedLast = true; return v; });
    wrap(X, 'aiBestShot', o => (s, k) => (s.reload ? null : o(s, k))); } },
  // The Industry reloads each gun on its own, so its bow gun and turret can take turns.
  reload2: { label: 'Reload, Industry per gun', rule: 'Reload, but The Industry reloads each gun separately.', apply(X) {
    wrap(X, 'beginTurn', o => () => { o(); for (const s of X.G.players[X.G.active].ships) { s.reload = !!s.firedLast; s.reSlot = s.firedSlot; s.firedLast = false; } });
    wrap(X.ACTIONS, 'fire', o => (p, a) => { const s = X.shipById(a.ship); const v = o(p, a); if (s) { s.firedLast = true; s.firedSlot = a.source === 'island' ? -1 : a.slot | 0; } return v; });
    wrap(X, 'aiLanes', o => (s, k) => { const L = o(s, k); return s.reload && s.guns === 'industry' ? L.filter(l => l.source === 'island' || (l.slotIdx ?? l.slot) !== s.reSlot) : L; });
    wrap(X, 'aiBestShot', o => (s, k) => (s.reload && s.guns !== 'industry' ? null : o(s, k))); } },

  fts: { label: 'Fire, then steer', rule: 'A ship may fire first, the way it is already pointing. Then it steers and sails as normal.', patch: [
      { find: 'const h = canSteer(s) ? normAngle(+a.h || 0) : s.h;', replace: 'const h = canSteer(s) || (s.stage === "click" && s.shotsDone > 0 && !isDead(s)) ? normAngle(+a.h || 0) : s.h;' },
      { find: "  const run = aiBestMove(s, roles[s.id], 1, s.moveCount, true);\n  return { t: 'move', ship: s.id, h: s.h, clicks: run ? run.clicks : 1 };", replace: "  const st = !(s.shotsDone > 0); const run = aiBestMove(s, roles[s.id], 1, s.moveCount, st);\n  return { t: 'move', ship: s.id, h: run && !st ? run.h : s.h, clicks: run ? run.clicks : 1 };" },
      { find: '  if (shipShot && shipShot.ev >= 2) {\n    const straight = aiBestMove(ship, goal, 1, ship.moveCount, true);', replace: '  if (shipShot && shipShot.ev >= 0.6) { return aiFireAction(ship, shipShot);\n    const straight = aiBestMove(ship, goal, 1, ship.moveCount, true);' },
    ] },
  minclick: (d = 1) => ({ label: `Sail at least Move-${d}`, rule: `A ship must sail at least its Move Count less ${d}.`, apply(X) { wrap(X, 'aiBestMove', o => (s, g, lo, hi, st) => o(s, g, Math.max(lo, hi - d), hi, st)); } }),
  drift: { label: 'Wrecks drift', rule: 'A ship dead in the water still drifts one click forward each turn.', apply(X) { wrap(X, 'beginTurn', o => () => { o(); for (const s of X.G.players[X.G.active].ships) if (X.isDead(s) && s.placed) { const pl = X.planMove(s, s.h, 1, X.pivotFor(s)); s.x = pl.end.x; s.y = pl.end.y; } }); } },
  nodead: { label: 'Last fitting sinks', rule: 'A ship sinks when it loses its last fitting. No dead ships.', apply(X) { wrap(X, 'applyHit', o => (s, by) => { const r = o(s, by); if (r === 'dead') { X.sinkShip(s); if (typeof by === 'number' && by !== s.owner) X.takePrize(by, s, 'hull'); return 'sunk'; } return r; }); } },
  isl: (v = 2) => ({ label: `Islands score ${v}`, rule: `Islands score ${v}.`, apply(X) { X.VP_ISLAND = v; X.__simIslandValue = () => 3 * (v - 1); } }),
  windy: (k = 2, foul = 0) => ({ label: `Wind +${k}/-${foul}`, rule: `Trade Winds, with +${k} sailing with it and -${foul} against.`, opts: { winds: true }, apply(X) { wrap(X, 'windDelta', o => h => { const d = o(h); return d > 0 ? k : d < 0 ? -foul : 0; }); } }),
  hop: (v = 2) => ({ label: `Treasure chest +${v}`, rule: `A chest sits on one island. End your turn touching it with no enemy there and score ${v}. Move it to the farthest island.`,
    afterSetup(X) { const c = X.tableCenter(); X.G.chest = X.islands().slice().sort((a, b) => X.dist(a.x, a.y, c.x, c.y) - X.dist(b.x, b.y, c.x, c.y))[0]?.id; X.G.chestP = {}; },
    apply(X) { const at = () => X.islands().find(t => t.id === X.G.chest);
      wrap(X, 'endTurnBookkeeping', o => () => { const p = X.G.active, t = X.G.chestP && at(); if (t && X.G.players[p].ships.some(s => !X.isDead(s) && X.shipTouchesTerrain(s, t)) && !X.opponents(p).some(q => X.defendersAt(t, q).length)) { X.G.chestP[p] = (X.G.chestP[p] || 0) + 1; X.G.chest = X.islands().slice().sort((a, b) => X.dist(b.x, b.y, t.x, t.y) - X.dist(a.x, a.y, t.x, t.y))[0].id; } return o(); });
      addScore(X, p => v * ((X.G.chestP || {})[p] || 0));
      wrap(X, 'aiPlanIslands', o => p => { const r = o(p), t = at(); if (t) { const f = X.G.players[p].ships.filter(s => !X.isDead(s)).sort((a, b) => X.dist(a.x, a.y, t.x, t.y) - X.dist(b.x, b.y, t.x, t.y))[0]; if (f) r[f.id] = 'isl:' + t.id; } return r; }); } }),

  colours: (n = 1) => ({ label: `New fleet +${n}`, rule: `Your first prize from each enemy fleet is worth ${n} extra.`, apply(X) {
      wrap(X, 'takePrize', o => (by, ship, k) => { const v = o(by, ship, k); const C = X.G.cols = X.G.cols || {}; (C[by] = C[by] || {})[ship.owner] = 1; return v; });
      addScore(X, p => n * Object.keys((X.G.cols || {})[p] || {}).length);
      wrap(X, 'aiIntel', o => p => { const r = o(p); if (!r.__c) { r.__c = 1; for (const q of Object.keys(r.focus)) if (!((X.G.cols || {})[p] || {})[q]) r.focus[q] *= 1 + 0.6 * n; } return r; });
    } }),

  crossing: (v = 2, w = 0.6) => ({ label: `Crossing +${v} (${w})`, rule: `Sail a ship off the far side of the table and score ${v}. It comes back on from your own edge next turn.`,
    afterSetup(X) { X.G.st = {}; X.G.cross = {}; const c = X.tableCenter(); for (const p of X.G.order) { const sh = X.G.players[p].ships; let x = sh.reduce((a, b) => a + b.x, 0) / sh.length - c.x, y = sh.reduce((a, b) => a + b.y, 0) / sh.length - c.y; const L = Math.hypot(x, y); X.G.st[p] = { x: x / L, y: y / L, R: L, at: Object.fromEntries(sh.map(q => [q.id, { x: q.x, y: q.y, h: q.h }])), slots: sh.map(q => ({ x: q.x, y: q.y, h: q.h })) }; } },
    apply(X) {
      const prog = (p, ps) => { const st = X.G.st && X.G.st[p]; if (!st) return null; const c = X.tableCenter(); return st.R - ((ps.x - c.x) * st.x + (ps.y - c.y) * st.y); };
      const far = (p, ps) => { const st = X.G.st && X.G.st[p]; return st && prog(p, ps) > st.R * 1.45; };
      const noseGap = (s, ps) => { const f = X.fwdVec(ps.h); return X.edgeDist(ps.x + f.x * s.len / 2, ps.y + f.y * s.len / 2); };
      wrap(X, 'aiEvalPose', o => (s, ps, goal) => { let v = o(s, ps, goal); const pr = prog(s.owner, ps); if (pr == null || (goal && typeof goal === 'object')) return v; v += w * pr; if (far(s.owner, ps)) { v += X.aiEdgeRisk(s, ps); if (noseGap(s, ps) < 5) v += 40; } return v; });
      wrap(X, 'act', o => (p, a) => { const r = o(p, a); if (!r.ok || X.G.phase !== 'play') return r;
        for (const s of X.G.players[p] ? X.G.players[p].ships : []) { if (X.isDead(s) || !s.placed || !far(p, s) || noseGap(s, s) >= 5) continue;
          const slot = X.G.st[p].slots.find(q => X.allShips().every(e => e === s || X.dist(e.x, e.y, q.x, q.y) > 11)); if (!slot) continue;
          s.x = slot.x; s.y = slot.y; s.h = slot.h; s.touchPrev = []; X.G.cross[p] = (X.G.cross[p] || 0) + 1; }
        return r; });
      addScore(X, p => v * ((X.G.cross || {})[p] || 0));
    } }),

  awayisl: (pen = 1) => ({ label: `Own island scores 0`, rule: 'Your nearest island pays you coins but scores you nothing.', afterSetup(X) {
      const left = X.islands().slice(); X.G.homeIsl = {};
      for (const p of X.G.order) { const sh = X.G.players[p].ships; const c = { x: sh.reduce((a, b) => a + b.x, 0) / sh.length, y: sh.reduce((a, b) => a + b.y, 0) / sh.length };
        left.sort((a, b) => X.dist(a.x, a.y, c.x, c.y) - X.dist(b.x, b.y, c.x, c.y)); const t = left.shift(); if (t) X.G.homeIsl[p] = t.id; } },
    apply(X) { addScore(X, p => { const t = X.G.homeIsl && X.islands().find(t => t.id === X.G.homeIsl[p]); return t && t.owner === p ? -1 : 0; });
      X.__simIslandValue = (t, p) => (X.G.homeIsl && X.G.homeIsl[p] === t.id ? -4 : 3); } }),
  landfall: (n = 1) => ({ label: `Landfall +${n}`, rule: 'The first time you raise your flag on each island is a point you keep.', apply(X) {
      wrap(X.ACTIONS, 'raise', o => (p, a) => { const v = o(p, a); const L = X.G.land = X.G.land || {}; (L[p] = L[p] || {})[a.island] = 1; return v; });
      addScore(X, p => n * Object.keys((X.G.land || {})[p] || {}).length);
      X.__simIslandValue = (t, p) => (((X.G.land || {})[p] || {})[t.id] ? 0 : 4 * n); } }),

  mastspeed: { label: 'Masts are speed', rule: 'Each mast shot off costs a click (never below 1).', apply(X) {
    const upd = s => { const lay = X.fittingLayout(s), m = X.fitMaskOf(s); const lost = lay.filter((f, i) => !m[i] && (f.kind === 'mast' || f.kind === 'stack')).length; s.moveCount = Math.max(1, X.FACTION_DEFS[s.build].moveCount - lost); };
    X.LOSS_RANK.mast = 0; X.LOSS_RANK.stack = 0; X.LOSS_RANK.cargo = 1; X.LOSS_RANK.turret = 0;
    for (const f of ['loseFitting', 'gainFitting', 'oneFitting']) wrap(X, f, o => (s, ...r) => { const v = o(s, ...r); upd(s); return v; });
  } },
  flagprize: (n = 1) => ({ label: `Flag prizes +${n}`, rule: 'Take an island from an enemy and you keep their flag as a prize, worth a point.', apply(X) {
    wrap(X.ACTIONS, 'raise', o => (p, a) => { const t = X.islands().find(t => t.id === a.island); const was = t && t.owner; const v = o(p, a); if (was && was !== p) { (X.G.flagP = X.G.flagP || {})[p] = (X.G.flagP[p] || 0) + 1; } return v; });
    addScore(X, p => n * ((X.G.flagP || {})[p] || 0));
    X.__simIslandValue = (t, p) => (t.owner && t.owner !== p ? 3 * n + 1 : 0);
  } }),
  quickflag: { label: 'Raise flag on arrival', rule: 'A ship touching an island may raise its flag, no waiting turn.', patch: [{ find: "if (!ship.touchPrev.includes(t.id)) return 'Touch it at the end of a turn first.';", replace: '' }] },
  attack: (n = 4) => ({ label: `AI raids islands +${n}`, rule: 'No rule change. The computer values enemy islands more.', apply(X) { X.__simIslandValue = (t, p) => (t.owner && t.owner !== p ? n : 0); } }),
  ships: (d = -1, vp = 10) => ({ label: `Ships ${d}, first to ${vp}`, rule: `${d} ships a fleet, first to ${vp}.`, apply(X) { for (const f of Object.values(X.FACTION_DEFS)) f.shipCount += d; X.VICTORY_POINTS = vp; } }),
  vp: (v = 7) => ({ label: `First to ${v}`, rule: `First to ${v}.`, apply(X) { X.VICTORY_POINTS = v; } }),
  baseline: { label: 'Rulebook v0.6', rule: 'The rules as printed.' },

  // ─── Close the distance ──────────────────────────────

  // clear: keep this many inches of water between a deployed ship and any
  // island. gap: keep this many inches from every ship already deployed by
  // another fleet (fleets deploy in turn order). The 'deployer' style
  // (styles.mjs) reads X.__simDeploy to game the same limits.
  deploy: (inches = 12, clear = 0, gap = 0) => ({
    label: `Deploy ${inches}" in${clear ? `, ${clear}" off isl` : ''}${gap ? `, ${gap}" apart` : ''}`,
    rule: `Deploy your fleet anywhere up to ${inches}" in from your stretch of table edge, facing straight in.${clear ? ` No ship within ${clear}" of an island.` : ''}${gap ? ` No ship within ${gap}" of another fleet's ships (fleets deploy in turn order).` : ''}`,
    apply(X) {
      X.__simDeploy = { depth: inches * IN, clear: clear * IN, gap: gap * IN };
      // Each ship sails straight in from its edge spot, stopping short of
      // anything in the way, and backs off until it keeps its distances.
      wrap(X, 'autoDeploy', orig => p => {
        orig(p);
        const enemies = X.allShips().filter(e => e.owner !== p);
        for (const s of X.G.players[p].ships) {
          const sl = X.planSlide(s, s, s.h, inches * IN), f = X.fwdVec(s.h);
          const at = d => ({ x: s.x + f.x * d, y: s.y + f.y * d, h: s.h });
          let d = Math.max(0, sl.moved - (sl.stoppedBy ? 2 : 0));
          while (d > 0 && !deployOk(X, s, at(d), X.__simDeploy, enemies)) d = Math.max(0, d - 1);
          Object.assign(s, at(d));
        }
      });
    },
  }),

  deploytouch: {
    label: 'Deployed touching counts',
    rule: 'A ship deployed touching an island counts as touching it at the end of your previous turn, so it may Raise Flag on its first turn.',
    afterSetup(X) { for (const s of X.allShips()) s.touchPrev = X.touchingIslands(s); },
  },

  ceasefire: (rounds = 1) => ({
    label: `Ceasefire rnd ${rounds === 1 ? '1' : `1-${rounds}`}`,
    rule: `Nobody fires or boards in the first ${rounds === 1 ? 'round' : `${rounds} rounds`}.`,
    apply(X) {
      const quiet = () => roundOf(X) <= rounds;
      wrap(X.ACTIONS, 'fire', orig => (p, a) => { X.need(!quiet(), 'Hold your fire: the opening is a ceasefire.'); return orig(p, a); });
      wrap(X, 'aiBestShot', orig => (ship, opts) => (quiet() ? null : orig(ship, opts)));
      wrap(X, 'coinTargets', orig => (p, id) => (quiet() && id === 'boarding' ? [] : orig(p, id)));
    },
  }),

  dash: (rounds = 2, bonus = 2) => ({
    label: `Opening run +${bonus}×${rounds}`,
    rule: `Opening Run: for the first ${rounds} round${rounds > 1 ? 's' : ''}, every ship's Move Count is ${bonus} higher.`,
    apply(X) {
      wrap(X, 'beginTurn', orig => () => {
        const extra = roundOf(X) <= rounds ? bonus : 0;
        for (const s of X.G.players[X.G.active].ships) s.moveCount = X.FACTION_DEFS[s.build].moveCount + extra;
        orig();
      });
    },
  }),

  speed: (n = 1) => ({
    label: `Move Count +${n}`,
    rule: `Every fleet's Move Count goes up by ${n}.`,
    apply(X) { for (const f of Object.values(X.FACTION_DEFS)) f.moveCount += n; },
  }),

  winds: { label: 'Trade Winds', rule: 'The Trade Winds variant from the rulebook: +1 / -1 Move Count with and against the wind.', opts: { winds: true } },

  // Islands nearer or further from the edge than the rulebook's 12". With
  // max, every island also sits no more than max" in (a ring near the rim).
  isledge: (inches = 6, max = 0) => ({
    label: `Islands ${inches}${max ? `-${max}` : ''}" from edge`,
    rule: `Place islands at least ${inches}" from every table edge (instead of 12")${max ? `, and no more than ${max}" from the nearest edge` : ''}.`,
    apply(X) {
      X.islandEdgeMin = () => { const sz = X.tableSize(); return Math.min(inches * IN, Math.min(sz.w, sz.h) / 2 - 9); };
      if (max) wrap(X, 'islandSpotProblem', orig => (x, y, r) => orig(x, y, r) || (X.edgeDist(x, y) - r > max * IN ? 'Too far from the edge.' : null));
    },
  }),

  central: (inches = 20) => Object.assign(VARIANTS.isledge(inches), { rule: `Place islands at least ${inches}" from every table edge (instead of 12"), so they gather in the middle.` }),

  islands: (delta = -1) => ({
    label: `Islands ${delta > 0 ? '+' : ''}${delta}`,
    rule: `${Math.abs(delta)} ${delta < 0 ? 'fewer' : 'more'} island${Math.abs(delta) > 1 ? 's' : ''} than the setup table says.`,
    apply(X) { X.ISLANDS_FOR = Object.fromEntries(Object.entries(X.ISLANDS_FOR).map(([n, c]) => [n, Math.max(2, c + delta)])); },
  }),

  // The rulebook's table is 2 per player at 2-3 players, 1.5 at 4, 1.33 at 6.
  isleper: (per = 1) => ({
    label: `${per} island${per === 1 ? '' : 's'}/player`,
    rule: `Place ${per} island${per === 1 ? '' : 's'} per player, rounded, never fewer than 2 (2p: ${Math.max(2, Math.round(per * 2))}, 4p: ${Math.max(2, Math.round(per * 4))}, 6p: ${Math.max(2, Math.round(per * 6))}).`,
    apply(X) { X.ISLANDS_FOR = Object.fromEntries(Object.keys(X.ISLANDS_FOR).map(n => [n, Math.max(2, Math.round(per * n))])); },
  }),

  table: (id = 'round5') => ({ label: `Table ${id}`, rule: `Play on a ${id} table.`, table: id }),

  // ─── Give them a reason to cross ─────────────────────

  treasure: (bonus = 8) => ({
    label: `Treasure island +${bonus}`,
    rule: `The island nearest the middle of the table is the Treasure Island, set right in the middle. It scores ${8 + bonus} instead of 8.`,
    apply(X) {
      wrap(X, 'randomIslands', orig => () => {
        orig();
        const c = X.tableCenter(), isl = X.islands();
        if (!isl.length) return;
        const t = isl.slice().sort((a, b) => X.dist(a.x, a.y, c.x, c.y) - X.dist(b.x, b.y, c.x, c.y))[0];
        const others = isl.filter(o => o !== t);
        if (others.every(o => X.dist(c.x, c.y, o.x, o.y) - o.r - t.r >= X.ISLAND_GAP_MIN)) { t.x = c.x; t.y = c.y; }
        t.treasure = true;
      });
      addScore(X, p => bonus * X.islands().filter(t => t.treasure && t.owner === p).length);
      X.__simIslandValue = t => (t.treasure ? bonus * 1.25 : 0); // the planner's island worth is ~1.25 per point
    },
  }),

  bounty: (fitting = 6, hull = 12) => ({
    label: `Prizes ${fitting}/${hull}`,
    rule: `Prize fittings score ${fitting} (was 4) and prize hulls ${hull} (was 8).`,
    apply(X) { X.VP_PRIZE_FITTING = fitting; X.VP_PRIZE_HULL = hull; },
  }),

  firstblood: (bonus = 8) => ({
    label: `First blood +${bonus}`,
    rule: `The first fleet to knock a fitting off an enemy ship scores ${bonus} more points.`,
    apply(X) {
      wrap(X, 'applyHit', orig => (ship, by) => {
        const res = orig(ship, by);
        if (X.G.firstBlood == null && typeof by === 'number' && by !== ship.owner && HIT.includes(res)) X.G.firstBlood = by;
        return res;
      });
      addScore(X, p => (X.G.firstBlood === p ? bonus : 0));
    },
  }),

  clock: (rounds = 10) => ({
    label: `Game clock ${rounds} rnd`,
    rule: `The game ends after round ${rounds}. Score it; highest total wins.`,
    apply(X) {
      wrap(X, 'beginTurn', orig => () => {
        orig();
        if (X.G.phase === 'play' && roundOf(X) > rounds) X.endByScore(`Round ${rounds} is over.`);
      });
    },
  }),

  storm: (inches = 6, from = 3) => ({
    label: `Squall ${inches}" from rnd ${from}`,
    rule: `Squall Line: from round ${from}, a ship that ends its turn within ${inches}" of the table edge loses a fitting (nobody takes it as a prize; a dead ship sinks).`,
    apply(X) {
      const band = inches * IN;
      wrap(X, 'endTurnBookkeeping', orig => () => {
        if (roundOf(X) >= from) {
          for (const s of X.G.players[X.G.active].ships.slice()) {
            if (X.edgeGapOfSeg(X.shipSeg(s)) >= band) continue;
            if (s.fit > 0) X.loseFitting(s, X.nextToLose(s)); else X.sinkShip(s);
            X.ev({ e: 'storm', ship: s.id, msg: `${s.name} is battered by the squall.` });
          }
          X.checkLastFleet();
        }
        if (X.G.phase === 'play') orig();
      });
      // The computer keeps out of the squall from the round before it starts.
      wrap(X, 'aiEvalPose', orig => (ship, ps, goal) => {
        const sc = orig(ship, ps, goal);
        return roundOf(X) >= from - 1 && X.edgeGapOfSeg(X.shipSeg(ship, ps)) < band + 1 ? sc - 30 : sc;
      });
    },
  }),

  // ─── Faster action ───────────────────────────────────

  startcoins: (n = 2, coin = null) => ({
    label: coin ? `Start with ${n} ${coin}` : `Start with ${n} coins`,
    rule: coin ? `Each player starts with ${n} ${coin} coin${n > 1 ? 's' : ''}, taken from the bag.` : `Each player draws ${n} coin${n > 1 ? 's' : ''} from the bag before play begins.`,
    afterSetup(X) {
      for (const p of X.G.order) for (let k = 0; k < n; k++) {
        if (!coin) { X.drawCoin(p); continue; }
        const i = X.G.bag.indexOf(coin);
        if (i >= 0) { X.G.bag.splice(i, 1); X.G.players[p].coins[coin]++; }
      }
    },
  }),

  // Fleet tuning: fleet:<fleet>:<stat>:<value>, e.g. fleet:islanders:moveCount:5.
  fleet: (f, key, val) => ({
    label: `${f.slice(0, 6)} ${key} ${val}`,
    rule: `${f}: ${key} becomes ${val}.`,
    apply(X) { X.FACTION_DEFS[f][key] = isNaN(+val) ? val : +val; },
  }),
  // Favoured coins: fav:<fleet>:<coin>:<count>.
  fav: (f, coin, n = 1) => ({
    label: `${f.slice(0, 6)} fav ${n} ${coin}`,
    rule: `${f} start holding ${n} ${coin}.`,
    apply(X) { X.FACTION_DEFS[f].favoured = +n ? { coin, count: +n } : undefined; },
  }),
  // Stone Hulls don't stop a boarding party, or a shot fired from within N inches (0 = boarding only).
  stoneclose: (inches = 6) => ({
    label: `Stone cracks <${inches}"`,
    rule: `Stone Hulls don't stop a boarding party${+inches ? ` or a shot fired from within ${inches}"` : ''}.`,
    patch: [
      { find: "const stoneShields = ship => passiveOf(ship.owner) === 'stone'", replace: "const stoneShields = ship => !globalThis.__simCrack && passiveOf(ship.owner) === 'stone'" },
      { find: 'const res = applyHit(t, p);', replace: `globalThis.__simCrack = dist(o.x, o.y, t.x, t.y) - t.len / 2 < ${+inches * 2.54}; const res = applyHit(t, p); globalThis.__simCrack = false;` },
      { find: 'const res = applyHit(target, p);', replace: 'globalThis.__simCrack = true; const res = applyHit(target, p); globalThis.__simCrack = false;' },
    ],
  }),
  swingfire: (deg = 45) => ({
    label: `Swing ${deg}° and fire`,
    rule: `A ship that fires may first turn up to ${deg}° (it still may not Set Heading as well).`,
    apply(X) {
      const lim = deg * Math.PI / 180;
      const canSwing = s => X.canSteer(s) && !s.fullSail && !s.pending;
      // The fire action may carry turnTo: the heading to swing to before the shot.
      wrap(X.ACTIONS, 'fire', orig => (p, a) => {
        const s = X.shipById(a.ship);
        if (a.turnTo != null && a.source !== 'island' && s && s.owner === p && canSwing(s)) s.h = X.planRotate(s, X.normAngle(+a.turnTo), deg).h;
        return orig(p, a);
      });
      // The computer looks for shots across the swing, from the ship itself turned.
      wrap(X, 'aiBestShot', orig => (ship, opts) => {
        const best = orig(ship, opts);
        if (!canSwing(ship)) return best;
        let shipBest = best ? best.shipBest : null;
        const h0 = ship.h;
        for (const k of [-1, -0.5, 0.5, 1]) {
          const h = X.planRotate(ship, X.normAngle(h0 + k * lim), deg).h;
          if (Math.abs(X.angleDiff(h, h0)) < 0.05) continue;
          ship.h = h;
          let c;
          try { c = orig(ship, { noIsland: true }); } finally { ship.h = h0; }
          c = c && c.shipBest;
          if (c && (!shipBest || c.ev > shipBest.ev + 0.3)) shipBest = Object.assign(c, { turnTo: h });
        }
        if (!shipBest || shipBest === (best && best.shipBest)) return best;
        const out = !best || shipBest.ev > best.ev ? shipBest : best;
        out.shipBest = shipBest;
        return out;
      });
      wrap(X, 'aiFireAction', orig => (ship, shot) => {
        const a = orig(ship, shot);
        if (shot.turnTo != null && shot.source === 'ship') a.turnTo = shot.turnTo;
        return a;
      });
    },
  }),

  stalemate: { label: 'Stalemate rule', rule: 'The optional stalemate ending: every island held and none changed hands for two rounds.', opts: { stalemate: true } },
};

/** Variants run when --variants is not given: the baseline and one of each idea at its default. */
export const DEFAULT_SWEEP = ['baseline', 'deploy', 'dash', 'speed', 'winds', 'central', 'treasure', 'bounty', 'firstblood', 'clock', 'storm', 'startcoins:1:fullsail', 'swingfire'];

/**
 * Turn a key like 'deploy:18+dash' into one spec. Arguments that look like
 * numbers become numbers. Stacked variants merge in order: later opts and
 * table win, patches add up, apply and afterSetup run one after another.
 */
export function resolveVariant(key) {
  const parts = key.split('+').map(part => {
    const [id, ...args] = part.split(':');
    const def = VARIANTS[id];
    if (!def) throw new Error(`unknown variant "${id}" (have: ${Object.keys(VARIANTS).join(', ')})`);
    return typeof def === 'function' ? def(...args.map(a => (a !== '' && !isNaN(+a) ? +a : a))) : def;
  });
  if (parts.length === 1) return Object.assign({ key }, parts[0]);
  return {
    key,
    label: parts.map(s => s.label).join(' + '),
    rule: parts.map(s => s.rule).join(' '),
    opts: Object.assign({}, ...parts.map(s => s.opts || {})),
    table: parts.map(s => s.table).filter(Boolean).pop(),
    patch: parts.flatMap(s => s.patch || []),
    apply: X => parts.forEach(s => s.apply && s.apply(X)),
    afterSetup: X => parts.forEach(s => s.afterSetup && s.afterSetup(X)),
  };
}
