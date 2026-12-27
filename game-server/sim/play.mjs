// One simulated game, and what it records about pacing.
//
// Rounds are counted the way balance.mjs counts them: seat 1's turn in
// round r is r.0, the next seat's r + 1/n, and so on, so "first hit 4.5"
// in a two-player game is the second player's turn in round 4.
import { styleSpec } from './styles.mjs';

// Rough seconds each thing takes at a real table, for the minutes columns.
// Guesses: tune them against a timed playtest and the minutes follow.
export const SECONDS = { turn: 15, move: 12, fire: 35, collect: 8, raise: 8, coin: 10, revive: 15, pass: 2, scuttle: 5 };
const HIT = ['fitting', 'dead', 'sunk'];
const ROUND_CAP = 40;

/** Seats apart round the table (1 = neighbours). */
const seatGap = (order, p, q) => { const n = order.length, d = Math.abs(order.indexOf(p) - order.indexOf(q)); return Math.min(d, n - d); };

const mean = a => (a.length ? a.reduce((x, y) => x + y, 0) / a.length : 0);
export function playGame(X, spec, job) {
  X.setRand(X.seededRandom(job.seed));
  X.setAiEffort(job.effort === 'full' ? 'full' : 'lite');
  const opts = Object.assign({ stalemate: false }, spec.opts || {});
  X.newGame(Object.assign(opts, {
    seats: job.factions.map((f, i) => ({ faction: f, color: i, ai: true })),
    setup: 'quick', table: spec.table || job.table, seating: job.seating,
  }));
  const G = X.G;
  G.simStyle = Object.fromEntries(G.order.map((p, i) => [p, job.styles[i]]));
  G.aiStyle = Object.fromEntries(G.order.map((p, i) => [p, styleSpec(job.styles[i]).brain]));
  // Styles that game the setup go first (they deploy last, seeing everyone), then the variant's own setup.
  G.order.forEach((p, i) => { const st = styleSpec(job.styles[i]); if (st.deploy) st.deploy(X, p); });
  if (spec.afterSetup) spec.afterSetup(X);
  G.altOn = /[:.]alt\b/.test(`:${spec.rule}`) && /^v0?9/.test(spec.key);
  const st0 = {}; for (const s of X.allShips()) st0[s.id] = { x: s.x, y: s.y, m: 0 }; const flagged = {}, pos = {}, hitAt = []; let sailed = 0;
  const startTouch = X.allShips().filter(s => X.touchingIslands(s).length).length;

  const n = G.order.length, rd = () => (G.altOn ? G.v9round + 0.5 : (G.turn - 1) / n + 1);
  const R = { firstContact: null, firstShot: null, firstHit: null, firstFlip: null, shots: 0, hits: 0, sinks: 0, captures: 0, flips: 0, raises: 0, storm: 0, leadChanges: 0, hitRounds: [], picks: 0, wrecks: 0, hulls: 0, scuttles: 0, boards: 0, rescues: 0, caps: 0, capLog: [], ownPicks: 0, secs: 0, secsFirstHit: null, firstHitPair: null };
  const pairHits = {}, W = { t: 0, now: {}, gaps: [], out: 0, shipTurns: 0, deadTurns: 0, acts: 0, buys: {}, by: {}, heldMax: 0, table: 0, heldSum: 0, heldN: 0 }, trail = [];
  // The opening: hits in round 1, hits on a fleet before its first turn, and
  // hits dealt and taken by each seat in the first two rounds.
  const O = { r1Hits: 0, preTurnHits: 0, earlyFlags: 0, dealt: G.order.map(() => 0), taken: G.order.map(() => 0) }, played = new Set();
  const landed = (p, q) => {
    const k = [p, q].sort().join('-');
    pairHits[k] = (pairHits[k] || 0) + 1;
    if (rd() < 2) O.r1Hits++;
    if (!played.has(q)) O.preTurnHits++;
    if (rd() < 3) { O.dealt[G.order.indexOf(p)]++; O.taken[G.order.indexOf(q)]++; }
  };
  const sec = k => { R.secs += SECONDS[k] || 0; };
  let leader = null, lastRound = 0, steps = 0;
  const range = X.RANGE_MAX;

  while (G.phase === 'play' && steps++ < 30000 && rd() <= ROUND_CAP + 1) {
    const p = G.active;
    // Once a round: has the leader changed? (Only a clear leader counts; ties don't.)
    if (Math.floor(rd()) !== lastRound) {
      lastRound = Math.floor(rd());
      const sc = X.scoreBreakdown(), top = Math.max(...G.order.map(q => sc[q].total)), lead = G.order.filter(q => sc[q].total === top); trail.push(lead.length === 1 ? lead[0] : 0);
      if (lead.length === 1 && top > 0) { if (leader != null && lead[0] !== leader) R.leadChanges++; leader = lead[0]; }
    }
    played.add(p);
    const owners = X.islands().map(t => t.owner);
    const a = X.aiNextAction(p);
    if (a.t === 'endTurn') { R.secs += G.altOn ? 5 : 15; for (const q of G.order) if (q !== p) W.now[q] = W.now[q] || 0; }
    const secs0 = R.secs, fleets0 = G.order.filter(q => G.players[q].ships.length || G.players[q].sunk.length && /resp/.test(spec.rule));
    if (a.t !== 'endTurn' && a.t !== 'pass') { W.acts++; }
    const r = X.act(p, a);
    if (!r.ok) { X.act(p, { t: 'endTurn' }); continue; }
    sec(a.t);
    if (a.t === 'move') R.secs += (r.events.find(e => e.e === 'move')?.plan.moved || 0) / 4.5 * 1.2;
    for (const e of r.events) { if (e.e === 'wreck') R.wrecks++; else if (e.e === 'hull') R.hulls++; else if (e.e === 'scuttle') R.scuttles++; else if (e.e === 'board') { R.boards++; R.secs += 8; } else if (e.e === 'capture') { if (e.own) R.rescues++; else { R.caps++; R.secs += 10; R.capLog.push([e.p, e.lead]); } } }
    for (const e of r.events) if (e.e === 'pickup') { R.picks++; R.secs += 5; if (e.own) R.ownPicks++; } else if (e.e === 'flag' && a.t !== 'raise') R.secs += 6;
    { const d = R.secs - W.t; W.t = R.secs; for (const q of G.order) { if (!G.players[q].ships.length) { W.out += d; continue; } if (q === p) { if (W.now[q] > 0) W.gaps.push(W.now[q]); W.now[q] = 0; } else W.now[q] = (W.now[q] || 0) + d; } }
    if (a.t === 'endTurn') { const L = G.players[p].ships; W.shipTurns += L.length; W.deadTurns += L.filter(s => X.isDead(s)).length; }
    for (const s of X.allShips()) { const q = pos[s.id]; if (q) { const d = X.dist(s.x, s.y, q.x, q.y); if (d < 60) sailed += d; } pos[s.id] = { x: s.x, y: s.y }; }
    for (const s of X.allShips()) if (st0[s.id]) st0[s.id].m = Math.max(st0[s.id].m, X.dist(s.x, s.y, st0[s.id].x, st0[s.id].y));
    if (a.t === 'coin') { const b = W.buys[a.coin] = (W.buys[a.coin] || 0) + 1; const w = W.by[p] = W.by[p] || {}; w[a.coin] = (w[a.coin] || 0) + 1; }
    { const h = G.order.map(q => X.coinTotal(q)), t = h.reduce((x, y) => x + y, 0) + X.allShips().filter(s => s.braced).length; W.heldMax = Math.max(W.heldMax, ...h); W.table = Math.max(W.table, t); W.heldSum += t; W.heldN++; }
    if (a.t === 'raise') (flagged[p] = flagged[p] || {})[a.island] = 1;
    for (const e of r.events) {
      if (e.e === 'shot') {
        R.shots++;
        if (R.firstShot == null) R.firstShot = rd();
        if (HIT.includes(e.res)) {
          R.hits++; R.hitRounds.push(rd()); hitAt.push([e.x, e.y]);
          if (e.res === 'sunk') R.sinks++;
          if (R.firstHit == null) { R.firstHit = rd(); R.secsFirstHit = R.secs; }
          landed(p, +String(e.target).match(/^p(\d+)/)[1]);
        }
      } else if (e.e === 'board' && HIT.includes(e.res)) {
        R.hits++; R.hitRounds.push(rd());
        if (R.firstHit == null) { R.firstHit = rd(); R.secsFirstHit = R.secs; }
        landed(p, X.shipById(e.ship)?.owner ?? +String(e.ship).match(/^p(\d+)/)[1]);
      } else if (e.e === 'capture') R.captures++;
      else if (e.e === 'flag') { R.raises++; if (rd() < 3) O.earlyFlags++; if (owners[X.islands().findIndex(t => t.id === e.island)] != null) { R.flips++; if (R.firstFlip == null) R.firstFlip = rd(); } }
      else if (e.e === 'storm') R.storm++;
    }
    // First contact: two enemy ships close enough that a shot could carry.
    if (R.firstContact == null) {
      const ships = X.allShips();
      outer: for (let i = 0; i < ships.length; i++) for (let j = i + 1; j < ships.length; j++) {
        if (ships[i].owner !== ships[j].owner && X.dist(ships[i].x, ships[i].y, ships[j].x, ships[j].y) < range) { R.firstContact = rd(); break outer; }
      }
    }
  }

  const capped = G.phase === 'play';
  const sc = X.scoreBreakdown(), totals = G.order.map(q => sc[q].total).sort((a, b) => b - a);
  const rounds = G.altOn ? G.v9round : G.turn / n;
  // Rounds with no hit at all, and the longest run of them.
  const hitR = new Set(R.hitRounds.map(Math.floor));
  let quiet = 0, run = 0, drought = 0;
  for (let k = 1; k <= Math.ceil(rounds); k++) { if (hitR.has(k)) run = 0; else { quiet++; run++; drought = Math.max(drought, run); } }
  // Pairs of seats that never met, by how far apart they sat.
  const pairs = [];
  for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
    const p = G.order[i], q = G.order[j];
    pairs.push({ gap: seatGap(G.order, p, q), hits: pairHits[[p, q].sort().join('-')] || 0 });
  }
  const far = pairs.filter(x => x.gap >= 2);
  const reason = capped ? 'cap' : /declared/.test(G.endReason) ? 'declare' : /Last fleet/.test(G.endReason) ? 'last' : /Round \d+ is over/.test(G.endReason) ? 'clock' : /Stalemate/.test(G.endReason) ? 'stalemate' : 'other';
  return {
    scenario: job.scenario, variant: job.variant, g: job.g, seed: job.seed, factions: job.factions, styles: job.styles,
    reach: Object.values(st0).reduce((q, w) => q + w.m, 0) / Object.keys(st0).length / 2.54, half: Object.values(st0).filter(w => w.m >= 91).length / Object.keys(st0).length, isl: G.order.reduce((q, w) => q + Object.keys(flagged[w] || {}).length, 0) / n,
    sailed: sailed / Object.keys(st0).length / 2.54, spread: hitAt.length > 1 ? (() => { let t = 0, k = 0; hitAt.forEach((a, i) => hitAt.slice(i + 1).forEach(b => { t += Math.hypot(a[0] - b[0], a[1] - b[1]); k++; })); return t / k / 2.54; })() : null,
    cross: Object.values(G.cross || {}).reduce((q, w) => q + w, 0) / n,
    winner: capped ? 0 : G.winner || 0, capped, reason, rounds,
    firstContact: R.firstContact, firstShot: R.firstShot, firstHit: R.firstHit, firstFlip: R.firstFlip,
    shots: R.shots, hits: R.hits, sinks: R.sinks, captures: R.captures, flips: R.flips, raises: R.raises, storm: R.storm,
    hitsFirstHalf: R.hitRounds.filter(t => t <= rounds / 2 + 1).length,
    quietRounds: quiet, drought, leadChanges: R.leadChanges,
    minutes: R.secs / 60, minutesFirstHit: R.secsFirstHit == null ? null : R.secsFirstHit / 60,
    margin: totals[0] - (totals[1] ?? 0),
    wait: mean(W.gaps), waitMax: W.gaps.length ? Math.max(...W.gaps) : 0, outShare: W.out / Math.max(1, R.secs) / n, deadShare: W.deadTurns / Math.max(1, W.shipTurns),
    buys: W.buys, heldMax: W.heldMax, tableMax: W.table, held: W.heldSum / Math.max(1, W.heldN) / n, left: mean(G.order.map(q => X.coinTotal(q))),
    sal: G.order.map(q => (G.sal || {})[q] || { own: 0, ownKept: 0, other: 0, kept: 0 }), pts: G.order.map(q => sc[q].total),
    winnerOut: !capped && !!G.winner && !X.inGame(G.winner), outAhead: G.outAhead || 0,
    wrecks: R.wrecks, hulls: R.hulls, scuttles: R.scuttles, boards: R.boards, rescues: R.rescues, caps: R.caps, capLog: R.capLog, wakeMiss: G.wakeMiss || 0, loose: (G.flot || []).length, minePicks: 0, picks: R.picks, ownPicks: R.ownPicks, halfLeaderWon: trail.length > 3 && trail[Math.floor(trail.length / 2)] ? +(trail[Math.floor(trail.length / 2)] === G.winner) : null,
    islPts: mean(G.order.map(q => sc[q].islands)), flagsPer: R.raises / n,
    farPairs: far.length, farPairsMet: far.filter(x => x.hits).length,
    hitsFar: far.reduce((a, x) => a + x.hits, 0), hitsAll: pairs.reduce((a, x) => a + x.hits, 0),
    startTouch, r1Hits: O.r1Hits, preTurnHits: O.preTurnHits, earlyFlags: O.earlyFlags, earlyNet: O.dealt.map((d, i) => d - O.taken[i]),
  };
}
