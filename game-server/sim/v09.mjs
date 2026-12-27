// The v0.9 ideas: one variant with switches, so rules can be mixed freely.
//   v9:alt.salv.wreck.auto.land.coin.rel.mc2.min1.vp10
//
//   alt      ships take turns one at a time round the table
//   mcN      every Move Count +N        minN  sail at least Move Count - N (min0 = always the full count)
//   rel/reli reload every other turn (reli: The Industry never has to; relt: not while the turret is on)
//   tf       every turn: steer, sail, then fire (no choosing between steering and firing)
//   salv     fittings shot off float where the ball stopped; the first ship to touch one takes it
//   wake     ...a ship's length behind the ship that was hit instead
//            (wake is the rule: against the stern, or the nearest open spot along the hull; a second piece goes behind the first)
//   wk       a wreck stays where it is, solid, until an enemy ship sails into it: that player takes the hull (a point), or
//            cptN: plugs in a held prize and it sails for them (2 = or pays N of cpc coins); wf: a wreck keeps its go and may fire
//   nohull   ...capturing is the only thing to do with a wreck
//            cwN: how much the computer likes a captured ship, in tenths     cpt3: coins only     cpt4: free, but the ship scores nothing, so it's a point or a ship     one  one captured ship at a time (it takes your one spare mast)
//            norc  no rescuing your own wreck
//   strict   the sheet's wording: a captured ship has no special, one boarding a turn and never that wreck too, and a raised hull's holder gets the coin
//   plugN    ...the computer repairs a ship with N fittings or fewer left, and keeps the piece otherwise (1)
//   same     ...but a ship can only plug a piece it lost itself back in, never keep it
//   noself   ...but a ship can't pick up a piece it lost itself
//   salN     every computer player goes after salvage N times as hard
//   any      any floating piece works for anyone: a prize or a repair, whoever lost it (without it, your own piece only repairs)
//   out      a player whose ships are all wrecks can't win
//   scN      from the round after, its owner may sink it for N coins (shscN: the Shadow Fleet's price)
//   brdN     a ship that ends its turn touching an enemy ship may take a fitting as a prize for N coins (brcN: the Corsairs' price)
//   turl     the turret comes off last (turl2: it can't be the first thing shot off)
//   brh      boarding is simply a hit: the fitting floats like any other
//   trlN     the Treasure Fleet draws N coins for a flag     far  balls bounce and roll much farther
//   wreck    no Dead in the Water: a ship that loses its last fitting is a wreck
//   auto     a ship that ends its turn touching an island plants its flag, if no enemy ship touches it
//   land     planting a flag draws a coin (and nothing collects)     inc  a coin per island each round
//   coin     one plain coin: brace, sail again or fire again         nocoin  no coins at all
//   repN     the plain coin also repairs a fitting, for N coins      capN  hold at most N coins
//   rv       victory is checked at the end of a round                vpN / hullN / islN  points
//   resp     a sunk ship comes back at its own edge each round, with N fittings (respN)
//   mast     the shooter takes masts first, and each lost mast costs a click
//   reefopen reefs stop ships but not shots     flat  rocks too      noterr  no rocks or reefs
//   harv     the Treasure Fleet draws a coin per island it holds each round (instead of 2 per flag)
//   noigun   islands have no guns     nohold  ships never stay put at an island     flatisl  islands don't stop shots
//   shipsN   N ships a fleet (Islanders one more)
//   nohome   no Home Waters
//   ilnr     catamarans never reload
//   ilhz     catamaran hulls are not prizes
//   trprize  the Treasure Fleet draws a coin for every prize it keeps (instead of 2 per flag)
//   revN     Return from the Deep costs N coins
//   mix2     Corsairs draw a coin per prize, not per island
//   shop     the six actions at different prices, bought with the plain coin; see shop.mjs
//   pNNNNNN  prices for brace, sail again, evasive, fire again, repair, boarding (0 = not for sale)
//   landN    planting a flag draws N coins     collN  Collect stays an action, and draws N
//   fsplus   Full Sail is an extra turn-and-sail after a normal turn (instead of giving up the shot)
//   disc     each fleet's favoured coin becomes 1 off that action (never below 1)
//   bag      the six coin bag as printed, but the computer shops from it the same careful way
//   lamN     how much the computer thinks a coin is worth, in hundredths of a point
//   sdN      three on a folding table: the two side fleets start N cm nearer the end player (dgN: slid apart, N cm each)
//   qmc cmc trmc stmc shmc imc ilmc  one fleet's Move Count; ..fit its fittings; ..start its starting coins
import { wrap } from './variants.mjs';
import { shop } from './shop.mjs';

const FL = { queens_fleet: 'q', corsairs: 'c', treasure_fleet: 'tr', stone_fleet: 'st', shadow_fleet: 'sh', industry: 'i', islanders: 'il' };

const FAIR = [
  { find: "if (f === 'stone_fleet') m *= 2 + (leader ? 0.6 : 0) + islandsHeld(q) * 0.15;", replace: 'if (0) ;' },
  { find: 'else if (stoneHealthy && p !== stoneSeat && !leader) m *= 0.35;', replace: '' },
  { find: "if (f === 'industry' && !off('ind')) m *=", replace: 'if (0) m *=' },
  { find: "if (hasTurret(t) && !off('ind')) v *= 1.8;", replace: 'if (hasTurret(t)) v *= 1.2;' },
  { find: "else if (f === 'treasure_fleet') v *= 1.3;", replace: '' },
  { find: "else if (f === 'corsairs' || f === 'queens_fleet') v *= 1.1;", replace: '' },
];

export function v9(str = '') {
  const F = {};
  for (const t of String(str).split('.')) { const m = t.match(/^([a-z]+)(-?\d+)?$/i); if (m) F[m[1]] = m[2] === undefined ? true : +m[2]; }
  const has = k => F[k] !== undefined;
  return {
    label: `v9 ${str}`.slice(0, 60), rule: str,
    // The computer's grudges against particular fleets were tuned for v0.8 (hold off or gang up on the Stone Fleet,
    // the turrets, the junks). Take them out, so every fleet draws fire for its score and nothing else.
    patch: FAIR.concat(has('rev') || has('salv') ? [{ find: 'reviveAllowed(p) && coinTotal(p) >= 3', replace: 'reviveAllowed(p)' }, { find: 'let score = aiEvalPose(ship, end, goal);', replace: 'let score = aiEvalPose(ship, end, goal) + (globalThis.__pick ? globalThis.__pick(ship, start, end) : 0);' }] : []),
    afterSetup(X) {
      const G = X.G;
      if (G.table.shape === 'rect' && G.order.length === 3) for (const sh of X.allShips()) { const at = G.order.indexOf(sh.owner); if (at !== 1) sh.x += (F.sd || 0) + (at ? 1 : -1) * (F.dg || 0); }
      G.v9round = 1; G.flot = []; G.pick = {}; G.v9 = { waited: {} };
      for (const s of X.allShips()) { s.rd = false; s.firedLast = false; s.reload = false; s.start = { x: s.x, y: s.y, h: s.h }; }
      if (has('nocoin')) for (const p of G.order) for (const id of X.COIN_ORDER) G.players[p].coins[id] = 0;
      if (has('coin')) for (const p of G.order) G.players[p].coins = wild(X, F, F[FL[G.factions[p]] + 'start'] ?? (has('fav') ? X.FACTION_DEFS[G.factions[p]].favoured?.count ?? 0 : F.start ?? 1));
      globalThis.__pick = null;
      if (has('salv')) globalThis.__pick = (ship, a, b) => pickScore(X, F, ship, a, b);
    },
    apply(X) {
      const D = X.FACTION_DEFS, G = () => X.G;
      if (F.mc) for (const f of Object.values(D)) f.moveCount += F.mc;
      for (const [k, f] of Object.entries({ q: 'queens_fleet', c: 'corsairs', tr: 'treasure_fleet', st: 'stone_fleet', sh: 'shadow_fleet', i: 'industry', il: 'islanders' })) {
        if (has(k + 'mc')) D[f].moveCount = F[k + 'mc'];
        if (has(k + 'fit')) D[f].fittings = F[k + 'fit'];
      }
      if (has('ilships')) D.islanders.shipCount = F.ilships;
      if (has('stnone')) X.stoneShields = () => false;
      if (has('ships')) for (const f of Object.values(D)) f.shipCount = f.shipCount > 3 ? F.ships + 1 : F.ships;
      if (has('vp')) X.VICTORY_POINTS = F.vp;
      if (has('isl')) { X.VP_ISLAND = F.isl; X.__simIslandValue = () => 3 * (F.isl - 1); }
      if (has('hull')) X.VP_PRIZE_HULL = F.hull;
      if (has('min')) wrap(X, 'aiBestMove', o => (s, g, lo, hi, st) => o(s, g, Math.max(lo, hi - F.min), hi, st));
      if (has('reefopen') || has('flat')) X.TERRAIN_DEFS.reef.height = 0;
      if (has('flat')) X.TERRAIN_DEFS.rock.height = 0;
      if (has('noterr')) { X.randomTerrain = () => { G().terrain.forEach((t, i) => { t.id = i; }); }; X.flankRocks = () => {}; }
      if (has('nohome')) X.applyHomeWaters = () => {};
      if (has('noigun')) wrap(X, 'aiLanes', o => (sh, k) => o(sh, Object.assign({}, k, { noIsland: true })));
      if (has('flatisl')) X.TERRAIN_DEFS.island.height = 0;
      if (has('noflank')) X.flankRocks = () => {};
      if (has('tpp')) wrap(X, 'randomTerrain', o => () => o(F.tpp * G().order.length));

      // ── Coins ──
      if (has('nocoin')) X.drawCoin = () => null;
      if (has('coin')) {
        X.coinTotal = p => G().players[p].coins.wild;
        X.payCoin = (p, id) => { G().players[p].coins.wild -= X.coinCost(id, p); return true; };
        const PR = has('p') ? String(F.p).padStart(6, '0') : null;
        X.coinCost = (id, p) => {
          const c = PR ? +PR[X.COIN_ORDER.indexOf(id)] : id === 'repair' ? F.rep || 1 : 1;
          return has('disc') && p && D[G().factions[p]].favoured?.coin === id ? Math.max(1, c - 1) : c;
        };
        X.drawCoin = p => { const c = G().players[p].coins; if (F.cap && c.wild >= F.cap) return null; c.wild++; return 'brace'; };
      }
      if (has('land') || has('inc') || has('nocoin')) X.collectProblem = () => 'Nothing to collect.';
      if (F.coll > 1) wrap(X.ACTIONS, 'collect', o => (p, a) => { o(p, a); for (let k = 0; k < (F.coll - 1) * (X.passiveOf(p) === 'harvest' ? 2 : 1); k++) X.drawCoin(p); });
      const income = p => {
        // harv: the Treasure Fleet alone draws a coin per island it holds, every round.
        if (has('harv') && X.passiveOf(p) === 'harvest') { const n = X.islandsHeld(p); for (let k = 0; k < (F.harv === true ? n : Math.min(n, F.harv)); k++) X.drawCoin(p); return; }
        if (!has('inc')) return; for (const t of X.islands()) if (t.owner === p) { X.drawCoin(p); if (X.passiveOf(p) === 'harvest') X.drawCoin(p); } };

      // ── Flags go up by themselves ──
      const plant = s => {
        if (!has('auto') || !s.placed || s.fit <= 0) return;
        const g = G(), p = s.owner;
        for (const i of X.touchingIslands(s)) {
          const t = g.terrain[i];
          if (t.owner === p || X.opponents(p).some(q => X.defendersAt(t, q).length)) continue;
          const plain = has('strict') && X.originOf(s) !== p;
          X.setFlag(t, p);
          X.ev({ e: 'flag', island: t.id, p, ship: s.id, msg: 'flag' });
          if (F.trl && X.passiveOf(p) === 'harvest' && !plain) { for (let k = 0; k < F.trl; k++) X.drawCoin(p); } else if (has('land')) for (let k = 0; k < (F.land === true ? 1 : F.land) * (!has('harv') && !has('trprize') && X.passiveOf(p) === 'harvest' ? 2 : 1); k++) X.drawCoin(p);
          if (!has('mix2')) X.plunder(p, s);
        }
      };
      if (has('auto')) {
        X.raiseFlagProblem = () => 'Flags go up at the end of a turn.';
        wrap(X, 'finishTurn', o => s => { o(s); if (s.owner === G().active) { if (has('wk') || F.brd) contact(X, F, has, s); plant(s); } });
      }
      // Holding station at an island you own (a keeper with enemies close).
      X.ACTIONS.hold = (p, a) => {
        const s = X.ownShip(p, a.ship); X.need(X.canAct(s) && X.touchingIslands(s).length, 'Only at an island.');
        if (has('tf') && !s.reload) { s.stage = 'gun'; return; }
        X.finishTurn(s);
      };
      if (has('auto')) wrap(X, 'aiShipTurn', o => (s, roles) => {
        const a = o(s, roles);
        if (roles[s.id] === 'collect' && a.t === 'move' && X.touchingIslands(s).length) {
          const near = X.enemyShips(s.owner).some(e => !X.isDead(e) && X.dist(e.x, e.y, s.x, s.y) < 28);
          if (near && s.fit > 1 && !s.fullSail && !has('nohold')) return { t: 'hold', ship: s.id };
        }
        return a;
      });

      if (has('rev')) {
        wrap(X.ACTIONS, 'revive', o => (p, a) => { const c = G().players[p].coins, w = c.wild; const z = has('strict') && (G().prizes || []).find(q => q.kind === 'hull' && q.ship === G().players[p].sunk[0].id); const keep = has('strict') && (G().prizes || []).filter(q => q.kind !== 'hull'); o(p, a); if (keep) G().prizes = (G().prizes || []).filter(q => q.kind === 'hull').concat(keep); c.wild = w - F.rev; if (z && z.p !== p) G().players[z.p].coins.wild += F.rev; });
        if (has('strict')) { wrap(X, 'pivotFor', o => s => (X.originOf(s) !== s.owner ? 90 : o(s))); wrap(X, 'beginTurn', o => () => { for (const s of X.allShips()) s.brdT = null; o(); }); }
        X.reviveAllowed = p => X.coinWindowOpen(p) && X.passiveOf(p) === 'deep' && G().players[p].sunk.length > 0 && X.coinTotal(p) >= F.rev && X.islandsHeld(p) > 0;
      }

      // ── Reload ──
      const reloadStart = s => { s.reload = !!s.firedLast && !(has('relt') && X.hasTurret(s)) && !(has('reli') && s.guns === 'industry') && !(has('ilnr') && s.guns === 'stern' && !(has('strict') && X.originOf(s) !== s.owner)); s.firedLast = false; };
      if (has('rel') || has('reli')) {
        wrap(X.ACTIONS, 'fire', o => (p, a) => { const s = X.shipById(a.ship); const v = o(p, a); if (s) s.firedLast = true; return v; });
        wrap(X, 'aiBestShot', o => (s, k) => (s.reload ? null : o(s, k)));
      }

      // ── Steer, sail, fire ──
      if (has('tf')) {
        let mute = false;
        wrap(X, 'aiBestShot', o => (s, k) => (mute ? null : o(s, k)));
        wrap(X, 'aiShipTurn', o => (s, r) => { mute = true; try { return o(s, r); } finally { mute = false; } });
        // Gunner still has to see the shot from here; after sailing it is taken from there.
        wrap(X.ACTIONS, 'move', o => (p, a) => { const s = X.shipById(a.ship); o(p, a); if (s.acted && !s.reload && s.placed && s.fit > 0) { s.acted = false; s.turnsLeft = 1; s.stage = 'gun'; } });
        wrap(X.ACTIONS, 'fire', o => (p, a) => {
          const s = X.shipById(a.ship);
          if (s.stage === 'gun') { s.stage = 'action'; s.post = true; }
          o(p, a);
          if (s.post && !s.pending) { s.post = false; if (s.placed) X.finishTurn(s); }
        });
        wrap(X.ACTIONS, 'skipShot', o => (p, a) => { const s = X.shipById(a.ship); o(p, a); if (s.post) { s.post = false; X.finishTurn(s); } });
        X.ACTIONS.gunpass = (p, a) => X.finishTurn(X.ownShip(p, a.ship));
        wrap(X, 'finishTurn', o => s => { const g = s.gunner; o(s); s.gunner = 0; });
        wrap(X, 'aiNextAction', o => p => {
          const s = G().players[p].ships.find(q => q.stage === 'gun' && !q.acted);
          if (s) { const sh = X.aiBestShot(s); return sh && sh.ev > 1 ? X.aiFireAction(s, sh) : { t: 'gunpass', ship: s.id }; }
          return o(p);
        });
        const base = X.aiAttackPotential;
        wrap(X, 'aiEvalPose', o => (s, ps, g) => o(s, ps, g) + (s.reload ? 0 : base(s, ps) * 14));
      }

      // ── Wrecks, not dead ships ──
      if (has('wreck')) {
        wrap(X, 'applyHit', o => (s, by) => {
          if (has('wk') && s.fit <= 0) return 'stone';   // nothing left to knock off
          const r = o(s, by);
          if (r !== 'dead') return r;
          if (has('wk')) { s.wreckAt = G().v9round; s.firedLast = false; X.ev({ e: 'wreck', ship: s.id, p: s.owner }); if (!has('wf')) s.acted = true; return r; }
          X.sinkShip(s);
          if (typeof by === 'number' && by !== s.owner) X.takePrize(by, s, 'hull');
          return 'sunk';
        });
        wrap(X, 'aiHitValue', o => (t, p) => o(t, p) + (t.fit === 1 && !X.stoneShields(t) ? 8 : 0));
      }

      // ── Salvage ──
      X.__noself = has('noself');
      if (has('salv')) {
        X.returnPrize = () => null;
        wrap(X, 'takePrize', o => (by, ship, kind) => {
          const g = G(); let x = ship.x, y = ship.y;
          if (kind !== 'hull') {
            const f = X.fwdVec(ship.h);
            if (has('wake')) { ({ x, y } = wakeSpot(X, ship)); g.flot.push({ x, y, from: F.one ? ship.owner : X.originOf(ship), kind, ship: ship.id }); return; }
            else {
              // The ball bounces back off the hull or glances past it, and stops a hand's width or so away.
              const sh = g.players[by].ships.slice().sort((a, b) => X.dist(a.x, a.y, x, y) - X.dist(b.x, b.y, x, y))[0];
              const to = sh ? X.headingTo(sh.x - x, sh.y - y) : 0, a = X.fwdVec(to + X.gaussRandom() * 0.9), d = 5 + X.rand() * 13;
              x += a.x * d; y += a.y * d;
            }
            const c = X.tableCenter();
            for (let k = 0; k < 12 && (!X.onTable(x, y) || X.edgeDist(x, y) < 4); k++) { x += (c.x - x) * 0.1; y += (c.y - y) * 0.1; }
            for (const t of g.terrain) { const dd = X.dist(x, y, t.x, t.y); if (dd < t.r + 2) { const u = dd < 0.1 ? 1 : (x - t.x) / dd, v = dd < 0.1 ? 0 : (y - t.y) / dd; x = t.x + u * (t.r + 2.5); y = t.y + v * (t.r + 2.5); } }
          }
          if (kind === 'hull' && has('ilhz') && ship.build === 'islanders') return;
          (g.flot = g.flot || []).push({ x, y, from: X.originOf(ship), kind, ship: ship.id });
        });
        wrap(X, 'doMove', o => (s, h, c, why) => {
          const r = o(s, h, c, why), g = G();
          const e = X.EV[X.EV.length - 1], mv = [...X.EV].reverse().find(q => q.e === 'move' && q.ship === s.id);
          if (!mv) return r;
          const S = Object.assign({ h: s.h }, mv.plan.start), got = swept(X, s, S, s, g.flot || []);
          for (const z of got) {
            g.flot.splice(g.flot.indexOf(z), 1);
            const p = s.owner, own = z.from === p; let kept = false;
            g.pick[p] = (g.pick[p] || 0) + 1;
            const need = s.fit < s.maxFit && z.kind !== 'hull';
            const sc = need && !own ? X.scoreBreakdown() : null;
            const last = sc && sc[p].total + 1 >= X.VICTORY_POINTS;
            if (has('any')) {
              // Repair at this many fittings or fewer (do:plug=N; the computer: its last one), otherwise keep it as a prize.
              const v = X.scoreBreakdown()[p].total + 1 >= X.VICTORY_POINTS;
              const self = z.ship === s.id;
              if (self) g.selfPick = (g.selfPick || 0) + 1;
              if (self && has('same')) { if (need) X.gainFitting(s, X.nextToRestore(s)); }
              else if (need && !v && s.fit <= styleOf(X, p, 'plug', F.plug ?? 1)) X.gainFitting(s, X.nextToRestore(s));
              else { kept = true; (g.prizes ||= []).push({ p, ship: z.ship, kind: z.kind, own }); if (has('mix2')) X.plunder(p, s); }
            } else if (own) { if (need) X.gainFitting(s, X.nextToRestore(s)); }
            else if (!has('noplug') && need && s.fit <= 1 && !last) X.gainFitting(s, X.nextToRestore(s));
            else { (g.prizes ||= []).push({ p, ship: z.ship, kind: z.kind }); if (has('mix2')) X.plunder(p, s); if (has('trprize') && X.passiveOf(p) === 'harvest') X.drawCoin(p); }
            const t = ((g.sal ||= {})[p] ||= { own: 0, ownKept: 0, other: 0, kept: 0, self: 0 }); if (z.ship === s.id) t.self++; t[own ? 'own' : 'other']++; if (kept) t[own ? 'ownKept' : 'kept']++;
            X.ev({ e: 'pickup', p, own, kept, kind: z.kind });
          }
          return r;
        });
        const k = has('sk') ? F.sk / 10 : 0.8;
        wrap(X, 'aiHitValue', o => (t, p) => o(t, p) * k);
      }
      if (has('far')) { X.SKID_DECEL = 130; X.BOUNCE_KEEP = 0.95; }
      if (has('turl')) X.LOSS_RANK.turret = F.turl === 2 ? 1.5 : 3;
      if (has('wk')) wrecks(X, F, has);
      if (has('mast')) {
        X.LOSS_RANK.mast = 0; X.LOSS_RANK.stack = 0; X.LOSS_RANK.cargo = 1; X.LOSS_RANK.turret = 0;
        const upd = s => { const lay = X.fittingLayout(s), m = X.fitMaskOf(s); s.moveCount = Math.max(1, D[s.build].moveCount - lay.filter((f, i) => !m[i] && (f.kind === 'mast' || f.kind === 'stack')).length); };
        for (const f of ['loseFitting', 'gainFitting', 'oneFitting']) wrap(X, f, o => (s, ...r) => { const v = o(s, ...r); upd(s); return v; });
      }

      // Full Sail as an extra: after the ship's normal turn, it turns and sails once more.
      if (has('fsplus')) {
        wrap(X, 'finishTurn', o => s => {
          o(s);
          if (s.extra > 0 && s.placed && s.fit > 0) { s.extra--; s.acted = false; s.turnsLeft = 1; s.stage = 'action'; s.sailing = true; s.fullSail = 1; }
        });
        const base = X.ACTIONS.coin;
        X.ACTIONS.coin = (p, a) => {
          const s = X.shipById(a.target), was = s && [s.fullSail, s.fullSailTotal];
          base(p, a);
          if (a.coin === 'fullsail') { s.fullSail = was[0]; s.fullSailTotal = was[1]; s.extra = (s.extra || 0) + 1; }
        };
        wrap(X, 'coinTargets', o => (p, id) => (id === 'fullsail' && X.coinWindowOpen(p) && G().players[p].coins.fullsail ? G().players[p].ships.filter(s => !X.isDead(s) && !s.acted) : o(p, id)));
        wrap(X, 'beginTurn', o => () => { for (const s of X.allShips()) { s.extra = 0; s.chase = null; } o(); });
      }
      if (has('shop')) shop(X, F, has);

      // ── Rounds ──
      const respawn = () => {
        if (!has('resp')) return;
        for (const p of G().order) {
          const L = G().players[p].sunk;
          if (!L.length) continue;
          const s = L[0], spots = [s.start, ...G().players[p].ships.concat(L).map(q => q.start)];
          const ps = spots.find(q => q && X.allShips().every(e => X.dist(e.x, e.y, q.x, q.y) > 8));
          if (!ps) continue;
          L.shift(); Object.assign(s, ps, { placed: true, acted: true, stage: null, pending: null, braced: false, touchPrev: [], rd: false, firedLast: false, reload: false });
          s.fitMask = Array(s.maxFit).fill(false); s.fit = 0;
          const want = F.resp === true ? 1 : F.resp;
          for (let k = 0; k < Math.min(want, s.maxFit); k++) X.gainFitting(s, X.nextToRestore(s));
          G().players[p].ships.push(s);
        }
      };
      if (has('resp')) X.checkLastFleet = () => false;
      const roundEnd = () => {
        const g = G(); g.v9round++;
        if (has('rv')) {
          const sc = X.scoreBreakdown(), best = Math.max(...g.order.map(p => sc[p].total)), live = has('out') ? g.order.filter(p => X.inGame(p)) : g.order;
          const top = Math.max(0, ...live.map(p => sc[p].total)), who = live.filter(p => sc[p].total === top);
          if (best >= X.VICTORY_POINTS && best > top) g.outAhead = 1;
          if (top >= X.VICTORY_POINTS && who.length === 1) { g.phase = 'over'; g.winner = who[0]; g.endReason = 'declared victory at the end of the round'; return; }
        }
        respawn();
        if (has('alt')) for (const s of X.allShips()) { s.rd = false; s.stoneUsed = false; reloadStart(s); }
        if (has('alt')) for (const p of g.order) income(p);
      };
      if (has('rv')) X.canDeclareVictory = () => false;
      if (has('resp')) wrap(X, 'inGame', o => p => o(p) || G().players[p].sunk.length > 0);

      if (!has('alt')) {
        let lastRound = null;
        wrap(X, 'beginTurn', o => () => {
          const g = G(), first = g.order.find(p => g.players[p].ships.length) || 1;
          if (g.v9round && g.active === first && g.turn > 1) roundEnd();
          o();
          if (g.phase !== 'play') return;
          for (const s of g.players[g.active].ships) reloadStart(s);
          if (g.v9round) income(g.active);
        });
      } else {
        const left = p => G().players[p].ships.some(s => !s.rd && !(has('wk') && !has('wf') && X.isDead(s)));
        wrap(X, 'beginTurn', o => () => {
          const g = G(), stone = X.allShips().map(s => [s, s.stoneUsed]);
          o();
          if (g.v9round) for (const [s, u] of stone) s.stoneUsed = u;
          for (const s of g.players[g.active].ships) if (s.rd || (has('wk') && !has('wf') && X.isDead(s))) { s.acted = true; s.turnsLeft = 0; s.stage = null; }
          g.altShip = null;
        });
        X.endTurnBookkeeping = () => {
          const g = G(), p = g.active, mine = g.players[p].ships;
          const s = mine.find(q => q.id === g.altShip) || mine.find(q => !q.rd && !(has('wk') && !has('wf') && X.isDead(q)));
          if (s) { s.rd = true; s.touchPrev = X.touchingIslands(s); s.pending = null; }
          g.turn++;
          const i = g.order.indexOf(p);
          for (let k = 1; k <= g.order.length; k++) { const q = g.order[(i + k) % g.order.length]; if (left(q)) { g.active = q; return; } }
          roundEnd();
          if (g.phase !== 'play') return;
          const st = has('rot') ? (g.v9round - 1) % g.order.length : 0;
          for (let k = 0; k < g.order.length; k++) { const q = g.order[(st + k) % g.order.length]; if (left(q)) { g.active = q; return; } }
        };
        wrap(X, 'autoSail', o => p => {
          const g = G(), others = g.players[p].ships.filter(s => !s.acted && s.id !== g.altShip);
          for (const s of others) s.acted = true;
          o(p);
          for (const s of others) s.acted = false;
        });
        wrap(X.ACTIONS, 'revive', o => (p, a) => { const n = G().players[p].sunk[0]; o(p, a); n.rd = true; n.firedLast = false; n.reload = false; });
        wrap(X, 'aiNextAction', o => p => {
          const g = G();
          if (g.altShip) { const s = X.shipById(g.altShip); if (!s || s.acted) return { t: 'endTurn' }; }
          const sk = has('wk') && F.sc !== undefined && !g.altShip && scuttleChoice(X, F, p); if (sk) return { t: 'scuttle', ship: sk.id };
          const memo = X.aiMemo(p);
          if (!memo.order) {
            // Whoever has the best shot goes first; then whoever is in the most danger.
            const key = {}; for (const s of g.players[p].ships) if (!s.acted) { const sh = X.aiBestShot(s); key[s.id] = (sh ? sh.ev : 0) + 0.8 * X.aiThreat(s, s); }
            memo.order = Object.keys(key).sort((a, b) => key[b] - key[a]);
          }
          const a = o(p);
          if (a.t === 'coin' && (a.coin === 'gunner' || a.coin === 'fullsail')) memo.order = [a.target, ...memo.order.filter(id => id !== a.target)];
          if (a.ship && a.t !== 'coin') g.altShip = a.ship;
          return a;
        });
      }
    },
  };
}

function wild(X, F, n, p) {
  const c = { wild: n };
  const ok = id => F.p !== undefined ? +String(F.p).padStart(6, '0')[X.COIN_ORDER.indexOf(id)] > 0 : id === 'brace' || id === 'fullsail' || id === 'gunner' || (id === 'repair' && F.rep);
  for (const id of X.COIN_ORDER) Object.defineProperty(c, id, { enumerable: true, get: () => (ok(id) && c.wild >= X.coinCost(id, p) ? c.wild : 0), set() {} });
  return c;
}

/** Floating pieces a ship sweeps up sailing straight from a to b. */
function swept(X, s, a, b, flot) {
  if (!flot.length) return flot;
  const f = X.fwdVec(b.h), L = s.len / 2;
  return flot.filter(z => !(X.__noself && z.ship === s.id) && !(z.ship === s.id && (z.x - a.x) * f.x + (z.y - a.y) * f.y < 0) && X.ptSegDist(z.x, z.y, a.x - f.x * L, a.y - f.y * L, b.x + f.x * L, b.y + f.y * L) <= s.wid / 2 + 2);
}
/** What floating pieces add to a move: those it sweeps up, plus a pull toward the best of the rest. */
function pickScore(X, F, s, a, b) {
  const flot = X.G.flot || []; let extra = 0;
  if (X.__contactPull) extra = X.__contactPull(s, a, b);
  // do:group=N: sail close together, so a sister ship is always near to scoop up what's lost.
  const grp = styleOf(X, s.owner, 'group', 0);
  if (grp) { const m = X.G.players[s.owner].ships.filter(o => o !== s && !X.isDead(o)); if (m.length) extra -= grp * Math.max(0, Math.min(...m.map(o => X.dist(o.x, o.y, b.x, b.y))) - 16); }
  if (!flot.length) return extra;
  const st = X.G.simStyle && X.G.simStyle[s.owner], w = (st === 'stand' ? 0 : st === 'scavenger' ? 2 : 1) * styleOf(X, s.owner, 'sal', F.sal ?? 1), mine = styleOf(X, s.owner, 'own');
  const val = z => (z === s.chase ? 1.8 : 1) * (F.any && z.kind !== 'hull' ? 28 * (z.from === s.owner ? mine : 1) : z.from === s.owner ? (z.kind !== 'hull' && s.fit < s.maxFit ? 16 : 7) : z.kind === 'hull' ? 28 * X.VP_PRIZE_HULL : 28);
  const got = swept(X, s, a, b, flot); let v = 0, pull = 0;
  for (const z of got) v += val(z);
  const reach = s.moveCount * X.CLICK_LEN;
  for (const z of flot) if (!got.includes(z)) pull = Math.max(pull, val(z) * 0.6 * Math.exp(-X.dist(z.x, z.y, b.x, b.y) / (1.5 * reach)));
  return (v + pull) * w + extra;
}

/** Where a fitting shot off a ship floats: against its stern, or the nearest open spot along the hull going forward. */
export function wakeSpot(X, s) {
  const f = X.fwdVec(s.h), side = { x: -f.y, y: f.x }, L = s.len / 2 + 2, W = s.wid / 2 + 2, g = X.G;
  const at = (u, v) => ({ x: s.x + f.x * u + side.x * v, y: s.y + f.y * u + side.y * v });
  const open = q => X.onTable(q.x, q.y) && X.edgeDist(q.x, q.y) > 1.5 && g.terrain.every(t => X.dist(q.x, q.y, t.x, t.y) > t.r + 1.5)
    && X.allShips().every(o => o === s || X.ptSegDist(q.x, q.y, ...Object.values((({ ax, ay, bx, by }) => ({ ax, ay, bx, by }))(X.shipSeg(o)))) > o.wid / 2 + 1)
    && (g.flot || []).every(z => X.dist(q.x, q.y, z.x, z.y) > 3);
  const spots = [at(-L, 0), at(-L - 4, 0), at(-L - 8, 0)];
  for (let u = -s.len / 2; u <= s.len / 2; u += 3) spots.push(at(u, W), at(u, -W));
  const k = spots.findIndex(open); X.G.wakeMiss = (X.G.wakeMiss || 0) + (k !== 0);
  return spots[Math.max(0, k)];
}

const styleOf = (X, p, k, d = 1) => { const m = String((X.G.simStyle || {})[p] || '').match(new RegExp(`${k}=([\\d.]+)`)); return m ? +m[1] : d; };
const lamOf = F => (F.lam ?? 25) / 100;
const liveShips = (X, p) => X.G.players[p].ships.filter(s => !X.isDead(s));
const heldFit = (X, p) => (X.G.prizes || []).findIndex(z => z.p === p && z.kind !== 'hull');

/** Worth, in points, of one more ship with one fitting for the rest of the game. */
function shipWorth(X, p) {
  const sc = X.scoreBreakdown(), top = Math.max(...X.G.order.map(q => sc[q].total));
  return Math.max(0, X.VICTORY_POINTS - top) * 0.22 * (X.__cw || 1) + (liveShips(X, p).length < 3 ? 0.3 : 0);
}
/** What seat p would do with this wreck: { how: 'hull' | 'capture', pay, v } */
function wreckPlan(X, F, p, w) {
  const own = X.originOf(w) === p, sc = X.scoreBreakdown(), hull = own ? 0 : 1, near = sc[p].total + 1 >= X.VICTORY_POINTS;
  const opts = own || F.nohull ? [] : [{ how: 'hull', v: hull }];
  if (F.cpt && (F.nohull || !(near && !own))) {
    const worth = shipWorth(X, p) * styleOf(X, p, 'cap');
    const room = !F.one || !X.G.players[p].ships.some(q => X.originOf(q) !== p && !X.isDead(q));
    if (F.cpt === 4) { if (room) opts.push({ how: 'capture', pay: null, v: worth }); return opts.sort((a, b) => b.v - a.v)[0] || { how: null, v: 0 }; }
    if (F.cpt < 3 && heldFit(X, p) >= 0) opts.push({ how: 'capture', pay: 'fit', v: hull - 1 + worth });
    if (F.cpt > 1 && room && X.coinTotal(p) >= F.cpc) opts.push({ how: 'capture', pay: 'coin', v: hull + worth - F.cpc * Math.max(0.35, lamOf(F)) });
  }
  return opts.sort((a, b) => b.v - a.v)[0] || { how: null, v: 0 };
}
const scutPrice = (X, F, p) => (F.shsc !== undefined && X.G.factions[p] === 'shadow_fleet' ? F.shsc : F.sc);
const boardPrice = (X, F, p) => (F.brc && X.G.factions[p] === 'corsairs' ? F.brc : F.brd);
/** What boarding this ship is worth to p, after paying. */
function boardWorth(X, F, p, e) {
  const c = boardPrice(X, F, p); if (!c || X.coinTotal(p) < c) return 0;
  const v = (F.brh ? (e.braced ? 0.3 : e.fit <= 1 ? 1.3 : 0.85) : e.braced ? 0.35 : e.fit <= 1 ? 1.5 : 1.1) * styleOf(X, p, 'brd');
  return v - c * lamOf(F);
}
/** The end of a ship's turn: it takes a wreck it touches, or boards an enemy ship. One of them, and a fresh wreck waits. */
function contact(X, F, has, s) {
  const g = X.G, p = s.owner; if (!s.placed || s.fit <= 0 || g.phase !== 'play') return;
  const all = X.allShips().filter(e => e !== s && X.shipsTouching(s, e));
  let best = null;
  if (has('wk')) for (const w of all) if (X.isDead(w) && !(has('strict') && s.brdT === w.id) && (w.owner !== p || (!F.norc && X.originOf(w) === p))) { const q = wreckPlan(X, F, p, w); if (q.how && q.v > 0 && (!best || q.v > best.v)) best = { ...q, w }; }
  if (best) return takeWreck(X, p, s, best);
  if (!F.brd || (has('strict') && s.brdT)) return;
  const e = all.filter(q => q.owner !== p && !X.isDead(q)).map(q => [boardWorth(X, F, p, q), q]).sort((a, b) => b[0] - a[0])[0];
  if (!e || e[0] <= 0) return;
  g.players[p].coins.wild -= boardPrice(X, F, p); s.brdT = e[1].id;
  const was = X.takePrize; if (!F.brh) X.takePrize = (by, ship, kind) => { (g.prizes ||= []).push({ p: by, ship: ship.id, kind }); if (has('mix2')) X.plunder(p, s); };
  let res; try { res = X.applyHit(e[1], p); } finally { X.takePrize = was; }
  X.ev({ e: 'board', p, ship: e[1].id, res });
}
function takeWreck(X, p, by, { w, how, pay }) {
  const g = X.G, was = w.owner, L = g.players[was].ships, sc = X.scoreBreakdown(), top = Math.max(...g.order.filter(q => q !== p).map(q => sc[q].total));
  L.splice(L.indexOf(w), 1);
  if (how === 'hull') {
    w.placed = false; g.players[X.originOf(w)].sunk.push(w); (g.prizes ||= []).push({ p, ship: w.id, kind: 'hull' });
    if (X.passiveOf(p) === 'plunder' || g.factions[p] === 'corsairs') X.plunder(p, by);
    X.ev({ e: 'hull', p, ship: w.id });
  } else {
    if (pay === 'coin') g.players[p].coins.wild -= X.__cpc; else if (pay) g.prizes.splice(heldFit(X, p), 1);
    w.owner = p; X.oneFitting(w);
    Object.assign(w, { acted: true, turnsLeft: 0, stage: null, pending: null, noAction: false, gunner: 0, braced: false, touchPrev: [], rd: true, firedLast: false, reload: false });
    g.players[p].ships.push(w);
    if (X.originOf(w) !== p && g.factions[p] === 'corsairs') X.plunder(p, by);
    X.ev({ e: 'capture', p, was, ship: w.id, own: X.originOf(w) === p, pay, lead: sc[p].total - top });
  }
  X.checkLastFleet();
}
/** Sink your own wreck? Only when someone else can get to it soon, and the point matters. */
function scuttleChoice(X, F, p) {
  const g = X.G, cost = scutPrice(X, F, p); if (!X.coinWindowOpen(p) || X.coinTotal(p) < cost) return null;
  const sc = X.scoreBreakdown(), n = g.order.filter(q => liveShips(X, q).length).length;
  for (const w of g.players[p].ships) {
    if (!X.isDead(w) || w.wreckAt >= g.v9round) continue;
    let v = 0;
    for (const e of X.enemyShips(p)) {
      if (X.isDead(e)) continue;
      const gap = X.dist(e.x, e.y, w.x, w.y) - (e.len + w.len) / 2, run = e.moveCount * X.CLICK_LEN;
      const t = gap < run ? 0.65 : gap < 2 * run ? 0.3 : 0;
      v = Math.max(v, t * ((n === 2 ? 1 : 0.55) + (sc[e.owner].total + 2 >= X.VICTORY_POINTS ? 0.7 : 0)));
    }
    if (v * styleOf(X, p, 'scut') > cost * lamOf(F) + 0.08) return w;
  }
  return null;
}
/** Engine changes for wrecks that stay on the table. */
function wrecks(X, F, has) {
  const G = () => X.G; X.__cpc = F.cpc; X.__cw = (F.cw || 10) / 10;
  X.inGame = p => liveShips(X, p).length > 0;
  X.prizesOf = p => {
    const out = { fittings: 0, hulls: 0 };
    for (const z of G().prizes || []) if (z.p === p) out[z.kind === 'hull' ? 'hulls' : 'fittings']++;
    for (const s of G().players[p].ships) if (F.cpt !== 4 && X.originOf(s) !== p && !X.isDead(s)) out.hulls++;
    return out;
  };
  wrap(X.ACTIONS, 'scuttle', o => (p, a) => {
    const w = X.shipById(a.ship); X.need(X.isDead(w) && w.wreckAt < G().v9round && X.coinTotal(p) >= scutPrice(X, F, p), 'Not yet.');
    o(p, a); G().players[p].coins.wild -= scutPrice(X, F, p); X.ev({ e: 'scuttle', p, ship: w.id });
    const L = G().players[p].sunk, from = X.originOf(w); if (from !== p) { L.splice(L.indexOf(w), 1); G().players[from].sunk.push(w); }
  });
  if (!has('wf')) wrap(X, 'aiLanes', o => (s, k) => (X.isDead(s) ? [] : o(s, k)));
  wrap(X, 'aiHitValue', o => (t, p) => (X.isDead(t) ? 0 : o(t, p)));
  X.__contactPull = (s, a, b) => {
    const p = s.owner, reach = s.moveCount * X.CLICK_LEN, ghost = Object.assign({}, s, { x: b.x, y: b.y, h: b.h }); let got = 0, pull = 0;
    for (const e of X.allShips()) {
      if (e === s) continue;
      const d = X.dist(e.x, e.y, b.x, b.y);
      if (X.isDead(e) && (e.owner !== p || (!F.norc && X.originOf(e) === p))) {
        const v = 28 * wreckPlan(X, F, p, e).v; if (v <= 0) continue;
        if (d < 40 && X.shipsTouching(ghost, e)) got = Math.max(got, v); else pull = Math.max(pull, v * 0.6 * Math.exp(-d / (1.5 * reach)));
      } else if (F.brd && e.owner !== p && !X.isDead(e) && d < 40) { const v = boardWorth(X, F, p, e); if (v > 0 && X.shipsTouching(ghost, e)) got = Math.max(got, 28 * v); }
    }
    return got + pull;
  };
}
