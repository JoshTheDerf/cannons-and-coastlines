// The computer as a shopper: every action it could buy gets a value in points, and it buys the one worth the
// most over its price. A coin is worth `lam` points to keep, so it saves up when nothing on offer beats that.
// Styles 'buy:0.3:gunner=2' change what a coin or an action is worth to one seat, to find out how to play a
// price list well before judging it (sim/README.md, "Can a rule be gamed?").
export function shop(X, F, has) {
  const HITS = 0.8;                       // a hit: half a chance or so of the point, and a weaker enemy
  const parsed = {};
  const taste = p => {
    const st = (X.G.simStyle && X.G.simStyle[p]) || 'tactical';
    if (parsed[st]) return parsed[st];
    const t = { lam: (F.lam ?? 25) / 100 };
    if (st.startsWith('buy')) for (const [i, x] of st.split(':').slice(1).entries()) { if (i === 0) t.lam = +x; else { const [k, v] = x.split('='); t[k] = +v; } }
    return (parsed[st] = t);
  };
  const loss = s => (s.fit <= 1 ? 1.7 : s.fit === 2 ? 0.95 : HITS);
  const danger = (s, ps) => Math.min(0.9, 0.3 * X.aiThreat(s, ps));
  const value = {
    gunner(p, s, shots) { const sh = shots(s); return sh && sh.ev >= 2 ? Math.min(1.7, sh.ev / 10) : 0; },
    brace(p, s) {
      const near = X.enemyShips(p).reduce((m, e) => Math.min(m, X.dist(e.x, e.y, s.x, s.y)), 999);
      return near > 75 ? 0 : (danger(s, s) + (near < 50 ? 0.25 : 0.1)) * loss(s);   // it stays on till it's used
    },
    repair(p, s) { return s.fit <= 1 ? 0.95 : 0.4; },
    boarding(p, t) { return t.braced ? 0.3 : t.fit <= 1 ? 1.7 : HITS + 0.1; },
    evasive(p, s, shots) {
      const d0 = danger(s, s); if (s.reDodged === X.G.turn) return { v: 0 };
      const plans = X.evasivePlans(s); let best = { v: 0 };
      const e0 = s.reload ? 0 : (shots(s)?.ev ?? 0);
      for (const side of ['port', 'stbd']) { if (plans[side].moved < s.wid * 0.6) continue; let v = (d0 - danger(s, Object.assign({}, plans[side].end, { h: s.h }))) * loss(s) * 0.6;
        // Or it slides into line for a shot it didn't have.
        let up = 0;
        if (!s.reload) { const at = { x: s.x, y: s.y }; s.x = plans[side].end.x; s.y = plans[side].end.y; try { up = ((X.aiBestShot(s)?.ev ?? 0) - e0) / 10; } finally { Object.assign(s, at); } }
        v = Math.max(v, up); if (v > best.v) best = { v, side }; }
      return best;   // the ship still has to sail on, so a clear berth now is only part of it
    },
    // Another steer-and-sail: worth it when it gets to something this move alone can't.
    fullsail(p, s, shots) {
      const run = s.moveCount * X.CLICK_LEN, sh = s.fullSail || s.extra ? null : shots(s), piv = X.pivotFor(s) * Math.PI / 180 + 0.25;
      const plus = has('fsplus'), more = plus ? 1 + (s.extra || 0) : s.fullSail || 1, fires = plus && !s.extra && sh && sh.ev >= 2;
      if (s.extra || s.fullSail) return { v: 0 };   // one a turn: a second rarely has anything left to fetch
      const f = X.fwdVec(s.h); let best = { v: 0 };
      const go = (x, y, r, w, goal) => {
        const d = X.dist(x, y, s.x, s.y) - r - s.len / 2, off = Math.abs(X.angleDiff(X.headingTo(x - s.x, y - s.y), s.h));
        let ok;
        if (fires) {
          // Shoots, sails straight on, and then the extra turn has to get there.
          const along = (x - s.x) * f.x + (y - s.y) * f.y, c = Math.max(X.CLICK_LEN, Math.min(run, along)), side = Math.abs((x - s.x) * f.y - (y - s.y) * f.x);
          ok = X.dist(s.x + f.x * c, s.y + f.y * c, x, y) - r - s.len / 2 <= run * 0.95 && !(along > 0 && along < run && side < r + s.wid / 2);
        } else ok = off <= piv ? d > run * more && d <= run * (more + 1) * 0.95 : d <= run * more;
        if (ok && w > best.v) best = { v: w, goal };
      };
      for (const z of X.G.flot || []) go(z.x, z.y, 2, z.from === p ? 0.3 : 0.85, z);
      for (const t of X.islands()) if (t.owner !== p && !X.opponents(p).some(q => X.defendersAt(t, q).length)) go(t.x, t.y, t.r, t.owner ? 1.1 : 0.75, t);
      if (!plus && sh) best.v = Math.max(0, best.v - Math.min(1, sh.ev / 10));   // it gives up the shot
      return best;
    },
  };
  const old = X.aiCoinChoice;
  X.aiCoinChoice = (p, roles, memo) => {
    const G = X.G, me = G.players[p], T = taste(p), cost = id => (X.coinCost ? X.coinCost(id, p) : 1);
    if (X.coinTotal(p) < 1) return null;
    if (X.reviveAllowed(p)) { const isl = X.islands().find(t => t.owner === p && X.freePoseAtIsland(me.sunk[0], t)); if (isl) return { t: 'revive', island: isl.id }; }
    const cache = {}, shots = s => (s.id in cache ? cache[s.id] : (cache[s.id] = X.aiBestShot(s)));
    // Coins for a ship's own turn all go on the one ship that's about to go.
    const going = me.ships.find(s => !s.acted && (s.gunner || s.fullSail || s.extra));
    let best = null;
    for (const id of X.COIN_ORDER) {
      if (!me.coins[id]) continue;
      for (const s of X.coinTargets(p, id)) {
        if ((id === 'gunner' || id === 'fullsail') && going && going !== s) continue;
        if (id === 'gunner' && (s.reload || s.gunner >= 2)) continue;
        const r = value[id](p, s, shots), v = (typeof r === 'number' ? r : r.v) * (T[id] ?? 1) * (id === 'fullsail' || id === 'evasive' ? 0.5 : 1);   // half: found by playing shoppers against each other
        const sur = v - cost(id) * (has('bag') ? 0.6 : 1) * T.lam;
        if (v > 0 && sur > 0 && (!best || sur > best.sur)) best = { sur, id, s, side: r.side, goal: r.goal };
      }
    }
    if (!best) return null;
    if (best.goal) { if (best.goal.type === 'island') memo.roles[best.s.id] = 'isl:' + best.goal.id; best.s.chase = best.goal.type ? null : best.goal; }
    if (best.id === 'evasive') best.s.reDodged = G.turn;
    return Object.assign({ t: 'coin', coin: best.id, target: best.s.id }, best.side ? { side: best.side } : {});
  };
}
