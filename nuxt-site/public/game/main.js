// Cannons & Coastlines, digital edition: main.js
// Screens, input, panels and the action pipeline:
//   perform(action) -> rules engine (local) or game server (online)
//   -> events -> playEvents() animates them -> the display state catches up.

let aiControlled = { 1: false, 2: true };
const setupChoice = {
  solo: true,
  factions: { 1: 'queens_fleet', 2: 'corsairs' },
  setup: 'quick', stalemate: false, winds: false, islandsPer: 1, speed: 1,
  table: 'fold6', seating: 'diagonal',
};
// The tables people have to hand, and where two players sit at them.
const LOCAL_TABLES = { fold6: '6 ft folding', fold8: '8 ft folding', round6: '6 ft round' };
const RECT_SEATING = [['diagonal', 'Diagonal'], ['sides', 'Facing across'], ['ends', 'At the ends']];
const ROUND_SEATING = [['quarter', 'A quarter apart'], ['opposite', 'Opposite']];
const UI = {
  mode: null,      // null | 'move' | 'fire' | 'coin' | 'evasive' | 'revive'
  sel: null, move: null, fire: null, coin: null, evasive: null, targets: null,
  ghost: null, busy: false, dragging: false, placeType: 'rock', msg: '',
};
let loopStarted = false;
const AI_DELAY = 420;

const $ = id => document.getElementById(id);
function esc(s) { return String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])); }
const clone = o => JSON.parse(JSON.stringify(o));

function isOnline() { return typeof NET !== 'undefined' && NET.online; }
function isMyTurn() {
  if (!G) return false;
  if (isOnline()) return NET.seat != null && G.active === NET.seat;
  return !aiControlled[G.active];
}

// ═══ Screens ═══════════════════════════════════════════

const SCREENS = ['titleScreen', 'setupScreen', 'onlineScreen', 'roomScreen', 'game'];
function showScreen(id) {
  for (const s of SCREENS) { const el = $(s); if (el) el.style.display = s === id ? 'flex' : 'none'; }
}

function startSolo() { autoFullscreen(); setupChoice.solo = true; showSetup(); }
function startHotSeat() { autoFullscreen(); setupChoice.solo = false; showSetup(); }

function factionCard(fid, selected, attrs) {
  const f = FACTION_DEFS[fid];
  return `<button class="fCard${selected ? ' selected' : ''}" ${attrs} style="--acc:${rgba(f.hullColor, 1)}">
      <span class="fName">${esc(f.name)}${f.base ? ' <em>base</em>' : ''}</span>
      <span class="fStats">${f.shipCount} ships · ${f.fittings} fitting${f.fittings === 1 ? "" : "s"} · move ${moveCountFor(f.moveCount, setupChoice.speed)}${f.favoured ? ` · starts with ${f.favoured.count} ${COIN_DEFS[f.favoured.coin].short}` : ""}</span>
      <span class="fPass"><b>${esc(f.passiveName)}.</b> ${esc(f.passiveText)}</span>
    </button>`;
}

function showSetup() {
  showScreen('setupScreen');
  const el = $('setupBody');
  const opt = (key, val, label) => `<button class="optBtn${String(setupChoice[key]) === String(val) ? ' on' : ''}" data-k="${key}" data-v="${val}">${label}</button>`;
  el.innerHTML = [1, 2].map(p => `
      <div class="setupLabel" style="--pc:${PALETTE[p - 1].main}"><span class="dot"></span>${p === 2 && setupChoice.solo ? 'Computer' : 'Player ' + p}</div>
      <div class="fRow">${FACTION_ORDER.map(fid => factionCard(fid, setupChoice.factions[p] === fid, `data-p="${p}" data-f="${fid}"`)).join('')}</div>`).join('') + `
    <div class="optGrid">
      <span>Table</span><div>${Object.entries(LOCAL_TABLES).map(([id, name]) => opt('table', id, name)).join('')}</div>
      <span>Seating</span><div>${(TABLES[setupChoice.table].shape === 'circle' ? ROUND_SEATING : RECT_SEATING).map(([id, name]) => opt('seating', id, name)).join('')}</div>
      <span>Map</span><div>${opt('setup', 'quick', 'Quick start')}${opt('setup', 'custom', 'Set it up yourselves')}</div>
      <span>Islands</span><div>${ISLANDS_PER.map(per => opt('islandsPer', per, per === 1 ? `${islandsFor(2, per)} (rulebook)` : String(islandsFor(2, per)))).join('')}</div>
      <span>Ship speed</span><div>${SPEEDS.map(x => opt('speed', x, x === 1 ? '×1 (rulebook)' : `×${x}`)).join('')}</div>
      <span>Stalemate rule</span><div>${opt('stalemate', true, 'On')}${opt('stalemate', false, 'Off')}</div>
      <span>Trade Winds</span><div>${opt('winds', true, 'On')}${opt('winds', false, 'Off')}</div>
    </div>
    <p class="optNote callout">Rulebook ${RULES_VERSION}: each ship steers, fires, or takes an island action, then sails forward. Only an island action taken touching the island holds a ship still. Score by holding islands and knocking fittings off enemy ships. Start a turn with ${VICTORY_POINTS} points and you can declare victory.</p>`;
  el.querySelectorAll('.fCard').forEach(b => b.onclick = () => { setupChoice.factions[b.dataset.p] = b.dataset.f; showSetup(); });
  el.querySelectorAll('.optBtn').forEach(b => b.onclick = () => {
    const v = b.dataset.v;
    setupChoice[b.dataset.k] = v === 'true' ? true : v === 'false' ? false : v;
    // A new table brings its own default seating.
    if (b.dataset.k === 'table') setupChoice.seating = TABLES[v].shape === 'circle' ? 'quarter' : 'diagonal';
    showSetup();
  });
}

function beginGame() {
  if (isOnline()) NET.leave();
  aiControlled = { 1: false, 2: setupChoice.solo };
  setRand(Math.random);
  newGame({
    seats: [1, 2].map(p => ({ faction: setupChoice.factions[p], color: p - 1, name: p === 2 && setupChoice.solo ? 'Computer' : `Player ${p}`, ai: p === 2 && setupChoice.solo })),
    setup: setupChoice.setup, stalemate: setupChoice.stalemate, winds: setupChoice.winds, table: setupChoice.table, seating: setupChoice.seating,
    islandsPer: +setupChoice.islandsPer || 1, speed: +setupChoice.speed || 1,
  });
  enterGameScreen();
  if (G.phase === 'play') announceTurn();
  kickAI();
}

function enterGameScreen() {
  resetUI();
  showScreen('game');
  guardNav();
  syncFullscreenBtn();
  $('gameOver').style.display = 'none';
  $('game').classList.toggle('online', isOnline());
  applyLayout();
  if (!loopStarted) {
    loopStarted = true;
    initCanvas();
    bindCanvas();
    new ResizeObserver(() => resizeCanvas()).observe($('boardWrap'));
    window.addEventListener('resize', applyLayout);
    for (const ev of ['pointerdown', 'pointermove', 'wheel', 'keydown']) window.addEventListener(ev, noteInput, { passive: true, capture: true });
    requestAnimationFrame(frame);
  }
  resizeCanvas();
  camHome();
  refresh();
}

function resetUI() {
  Object.assign(UI, { mode: null, sel: null, move: null, fire: null, coin: null, evasive: null, targets: null, ghost: null, busy: false, dragging: false, msg: '', armAt: 0 });
}

function quitToTitle() {
  if (isOnline()) NET.leave();
  G = null;
  hideMenu();
  $('gameOver').style.display = 'none';
  showScreen('titleScreen');
}

/**
 * Trade Winds HUD: the arrow points the way the wind blows ON SCREEN, so it
 * is projected through the current camera (the 3D view orbits) from the
 * middle of the table.
 */
let windShown = null, windSpinUntil = 0, windTf = '';
function drawWindDial() {
  const el = $('windDial');
  const on = !!(G.opts && G.opts.winds && G.wind != null);
  if (el.hidden === on) el.hidden = !on;
  if (!on) return;
  const c = tableCenter(), f = fwdVec(G.wind);
  const a = w2s(c.x, c.y), b = w2s(c.x + f.x * 10, c.y + f.y * 10);
  const deg = Math.atan2(b.x - a.x, -(b.y - a.y)) * 180 / Math.PI;
  // Unwrap so a spin animates the short way round, not through 360°.
  if (windShown != null) { const d = ((deg - windShown) % 360 + 540) % 360 - 180; windShown += d; } else windShown = deg;
  // Only when it turns: a style write every frame restyles the page every frame.
  const tf = `rotate(${windShown.toFixed(1)}deg)`;
  if (tf !== windTf) { windTf = tf; $('windArrow').style.transform = tf; }
  // The spin eases in; otherwise the arrow tracks the camera without lag.
  if (windSpinUntil && performance.now() > windSpinUntil) { windSpinUntil = 0; el.classList.remove('shift'); }
}

// ─── Frame pacing ─────────────────────────────────────
// The table is drawn at full rate while something on it moves (an
// animation, or the player's hand: pointer, wheel or keys in the last
// moment), and at half rate otherwise, when only the sea and the swell
// move. The 3D view (view3d.js) asks sceneActive() and paces itself; the
// flat view is paced here. Browsers stop the loop in a hidden tab anyway.
let lastInputAt = -1e9, last2D = 0;
function noteInput() { lastInputAt = performance.now(); }
function sceneActive() {
  return animations.length > 0 || UI.dragging || performance.now() - lastInputAt < 1500;
}
function frameDue2D(ts) {
  const fps = sceneActive() ? 60 : 30;
  if (ts - last2D < 1000 / fps - 4) return false;
  last2D = ts;
  return true;
}

function frame(ts) {
  updateAnimations(ts);
  if (G && $('game').style.display !== 'none') {
    // The 3D view's drawFrame says whether it drew; the flat one always does.
    const drew = window.VIEW3D && VIEW3D.view ? drawFrame() : frameDue2D(ts) && (drawFrame(), true);
    if (drew) drawWindDial();
  }
  if (isOnline()) NET.tickTimer();
  requestAnimationFrame(frame);
}

function applyLayout() {
  const g = $('game');
  const land = window.innerWidth > window.innerHeight * 1.15 && window.innerWidth >= 700;
  g.classList.toggle('landscape', land);
  const coarse = window.matchMedia && window.matchMedia('(pointer: coarse)').matches;
  // Local hot-seat on a phone: flip the far player's panel so it faces them.
  g.classList.toggle('flipTop', !land && coarse && !setupChoice.solo && !isOnline());
  setTimeout(resizeCanvas, 30);
}

// ─── Fullscreen and navigation ────────────────────────

const pref = (k, d) => { try { return localStorage.getItem('cnc-' + k) || d; } catch (e) { return d; } };
const setPref = (k, v) => { try { localStorage.setItem('cnc-' + k, v); } catch (e) { /* private mode */ } };
const isFullscreen = () => !!(document.fullscreenElement || document.webkitFullscreenElement);
const canFullscreen = () => !!(document.fullscreenEnabled || document.webkitFullscreenEnabled);
const isTouch = () => !!(window.matchMedia && window.matchMedia('(pointer: coarse)').matches);

/** byUser: the board's own button, which also sets whether games open fullscreen. */
function toggleFullscreen(byUser) {
  const d = document, el = d.documentElement;
  const enter = !isFullscreen();
  if (byUser === true) setPref('fullscreen', enter ? 'on' : 'off');
  if (enter) {
    const r = (el.requestFullscreen || el.webkitRequestFullscreen || (() => {})).call(el, { navigationUI: 'hide' });
    if (r && r.catch) r.catch(() => {});
  } else (d.exitFullscreen || d.webkitExitFullscreen).call(d);
}
/** On a phone or tablet, going into a game goes fullscreen (unless you turned it off). Needs a tap to call it. */
function autoFullscreen() {
  if (isTouch() && canFullscreen() && !isFullscreen() && pref('fullscreen', 'on') === 'on') toggleFullscreen();
}
function syncFullscreenBtn() {
  const b = $('fsBtn');
  if (!b) return;
  b.hidden = !canFullscreen();
  const on = isFullscreen();
  b.title = on ? 'Leave fullscreen' : 'Fullscreen'; b.setAttribute('aria-label', b.title);
  b.querySelector('.fsIn').style.display = on ? 'none' : '';
  b.querySelector('.fsOut').style.display = on ? '' : 'none';
}
document.addEventListener('fullscreenchange', syncFullscreenBtn);
document.addEventListener('webkitfullscreenchange', syncFullscreenBtn);

// While a game is on screen, Back (a button, a swipe from the edge, a mouse
// button) opens the menu instead of leaving. A spare history entry catches
// it, and is put back each time.
function gameOnScreen() { return !!G && $('game').style.display !== 'none'; }
function guardNav() {
  if (!(history.state && history.state.cncGame)) history.pushState({ cncGame: true }, '', location.href);
}
window.addEventListener('popstate', () => {
  if (!gameOnScreen()) return;
  guardNav();
  if ($('menu').style.display !== 'flex') showMenu();
});
window.addEventListener('beforeunload', e => {
  if (!gameOnScreen() || G.phase === 'over') return;
  e.preventDefault(); e.returnValue = '';
});
// Safari pinches the whole page otherwise; the board handles its own pinch.
document.addEventListener('gesturestart', e => { if (gameOnScreen()) e.preventDefault(); });

// ═══ Messages ══════════════════════════════════════════

let toastTimer = null;
function logMsg(text) {
  if (!text) return;
  UI.msg = text;
  const t = $('toast');
  t.textContent = text;
  t.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove('show'), 2600 / Math.min(GAME_SPEED, 3));
}

function announceTurn() {
  if (!G || G.phase !== 'play') return;
  const b = $('turnBanner');
  const p = G.active;
  const mine = isOnline() && p === NET.seat;
  b.textContent = mine ? 'Your turn' : `${seatName(p)}: ${FACTION_DEFS[G.factions[p]].name}`;
  b.style.borderLeftColor = colorOf(p).main;
  b.classList.remove('show'); void b.offsetWidth; b.classList.add('show');
  sfxTurnChange();
  camTurnStart(p);
}

// ═══ Action pipeline ═══════════════════════════════════

/** Ask for an action. Resolves after its animations have played. */
async function perform(a) {
  if (!G || G.phase !== 'play') return { ok: false, err: 'The game is not running.' };
  UI.busy = true; refresh();
  let res;
  try {
    if (isOnline()) {
      res = await NET.request(a);
    } else {
      const S = G, snap = clone(S);
      res = act(G.active, a);
      if (res.ok) {
        G = snap;
        try { await playEvents(res.events); } finally { G = S; }
      }
    }
  } finally {
    UI.busy = false;
  }
  if (!res.ok) { logMsg(res.err); sfxError(); }
  resyncUI();
  refresh();
  const done = res.ok && a.ship != null && isMyTurn() && (() => { const s = shipById(a.ship); return !s || s.owner !== G.active || s.acted; })();
  if (done) setTimeout(() => autoSelectNext(a.ship), 0);
  else if (res.ok && isMyTurn() && a.t !== 'endTurn') camNextShip();
  if (res.ok && !isOnline()) { if (typeof RSX !== 'undefined') RSX.events(res.events); afterEvents(res.events); }
  return res;
}

/**
 * Once a ship's turn has played out, pick up the next of your ships still
 * to go, nearest the one that just went, as if you had tapped it.
 * Runs after the caller has tidied up, and only if nothing else is open.
 */
function autoSelectNext(prevId) {
  if (!G || G.phase !== 'play' || !isMyTurn() || UI.busy || UI.mode || UI.sel || UI.ring) return;
  const left = G.players[G.active].ships.filter(s => s.placed && !s.acted);
  if (!left.length) return;
  const prev = shipById(prevId) || G.players[G.active].sunk.find(s => s.id === prevId) || left[0];
  left.sort((x, y) => dist(x.x, x.y, prev.x, prev.y) - dist(y.x, y.y, prev.x, prev.y));
  selectShip(left[0]);
}

/** After a state swap, point the UI at the new objects (by id). */
function resyncUI() {
  if (!G) return;
  if (UI.sel) UI.sel = shipById(UI.sel.id);
  if (UI.move && UI.move.ship) { UI.move.ship = shipById(UI.move.ship.id); if (!UI.move.ship) cancelMode(); else replanMove(); }
  if (UI.fire && UI.fire.ship) { UI.fire.ship = shipById(UI.fire.ship.id); if (!UI.fire.ship) cancelMode(); }
  if (UI.evasive) cancelMode();
  if (UI.targets) UI.targets = UI.targets.map(s => shipById(s.id)).filter(Boolean);
}

function afterEvents(events) {
  if (events.some(e => e.e === 'over') || G.phase === 'over') { setTimeout(showGameOver, 700 / GAME_SPEED); return; }
  if (events.some(e => e.e === 'turn')) {
    UI.sel = null; cancelMode(); refresh(); announceTurn();
    if (!aiControlled[1] && !aiControlled[2]) showPassScreen();
  } else if (!aiControlled[G.active]) autoEndSoon();
  kickAI();
}

// Local games: once every ship has gone there is nothing left to do, so
// the turn ends by itself after a short beat. (Online, the server does it.)
function autoEndSoon() {
  if (!G || isOnline() || !turnIsOver(G.active)) return;
  const turn = G.turn;
  const tryEnd = async () => {
    if (!G || G.turn !== turn || G.phase !== 'play' || aiControlled[G.active] || !turnIsOver(G.active)) return;
    if (UI.busy || isAnimating()) { setTimeout(tryEnd, 250); return; }
    logMsg('Turn over.');
    cancelMode(); UI.sel = null;
    await perform({ t: 'endTurn' });
  };
  setTimeout(tryEnd, 1000);
}

/** Hot-seat: hand the device over between turns. */
function showPassScreen() {
  if (!G || G.phase !== 'play') return;
  $('passWho').textContent = `${seatName(G.active)}, your turn`;
  $('passWho').style.color = colorOf(G.active).dark;
  $('passScreen').style.display = 'flex';
}
function hidePassScreen() { $('passScreen').style.display = 'none'; }

function hitDisplay(t, res, fitAfter, wreck, mask, lost) {
  const x = t.x, y = t.y;
  if (res === 'stone') { animText(x, y, 'Stone hull', '220,210,180'); animThud(x, y); return; }
  if (res === 'brace') { t.braced = false; animText(x, y, 'Braced', '241,196,15'); animThud(x, y); return; }
  animHitFlash(x, y);
  if (res === 'fitting' || res === 'dead') {
    t.fit = fitAfter;
    if (mask) t.fitMask = mask.slice();
    animFittingFall(t, lost);
    const turret = lost != null && fittingLayout(t)[lost] && fittingLayout(t)[lost].kind === 'turret';
    animText(x, y, res === 'dead' ? 'Dead in the water' : turret ? 'Turret shot off' : '-1 fitting');
    sfxMastFall();
  }
  if (res === 'sunk') {
    animWreck(wreck || t);
    animText(x, y, 'Sunk!');
    removeFromDisplay(t.id);
  }
}

function removeFromDisplay(id) {
  for (const p of G.order) {
    const list = G.players[p].ships, i = list.findIndex(s => s.id === id);
    if (i >= 0) list.splice(i, 1);
  }
}

/** Animate events on the display state, updating it as they play. */
async function playEvents(events) {
  for (const e of events) {
    const s = e.ship && typeof e.ship === 'string' ? shipById(e.ship) : null;
    switch (e.e) {
      case 'msg': logMsg(e.msg); break;
      case 'wind': G.wind = e.h; logMsg(e.msg); $('windDial').classList.add('shift'); windSpinUntil = performance.now() + 1000; break;
      case 'move':
        if (s) { Object.assign(s, e.from); await animShipMove(s, e.plan); s.h = e.plan.rot.h; }
        break;
      case 'slide':
        logMsg(e.msg); sfxCoinPlay(); sfxRudder();
        if (s) await animSlide(s, e.from, e.to);
        break;
      case 'shot': {
        sfxFire(); hapticThud();
        if (s) noteShot(s, e.origin, e.h);
        animSmoke(e.origin.x, e.origin.y, e.h);
        await animCannonball(e.origin.x, e.origin.y, e.shot, e.stopS);
        if (e.kind === 'ship') {
          animRicochet(e.x, e.y, e.h);
          const t = shipById(e.target);
          if (e.friendly) { animThud(e.x, e.y); if (t) animText(t.x, t.y, 'No friendly fire', '200,200,200'); }
          else if (t) hitDisplay(t, e.res, e.fitAfter, e.wreck, e.mask, e.lost);
        } else if (e.kind === 'terrain') { animThud(e.x, e.y); animRicochet(e.x, e.y, e.h); }
        else if (e.kind === 'none') animSplash(e.x, e.y);
        logMsg(e.msg);
        await sleep(260);
        break;
      }
      case 'board': {
        const from = shipById(e.from);
        logMsg(e.msg);
        if (from && s) animBoarding(from.x, from.y, s.x, s.y);
        await sleep(550);
        if (s) hitDisplay(s, e.res, e.fitAfter, e.wreck, e.mask, e.lost);
        break;
      }
      case 'capture': {
        const from = shipById(e.from);
        logMsg(e.msg);
        if (from && s) animBoarding(from.x, from.y, s.x, s.y);
        await sleep(550);
        if (s) { animFlagRaise(s.x, s.y, colorOf(e.p).rgb.join(',')); animSparkle(s.x, s.y); }
        break;
      }
      case 'flag': {
        const t = G.terrain[e.island];
        if (t) { t.owner = e.p; animFlagRaise(t.x, t.y, colorOf(e.p).rgb.join(',')); }
        logMsg(e.msg);
        await sleep(500);
        break;
      }
      case 'collect': {
        const t = G.terrain[e.island];
        if (t) animSparkle(t.x, t.y);
        sfxCoinPlay(); logMsg(e.msg);
        await sleep(350);
        break;
      }
      case 'plunder': animText(e.x, e.y - 4, 'Plunder +1', '255,215,90'); break;
      case 'coin':
        sfxCoinPlay(); logMsg(e.msg);
        if (s) {
          const col = { brace: '241,196,15', gunner: '255,140,90', fullsail: '120,220,255' }[e.coin];
          if (e.coin === 'repair') { s.fit = e.fit; if (e.mask) s.fitMask = e.mask.slice(); animSparkle(s.x, s.y); animText(s.x, s.y, '+1 fitting', '120,240,160'); }
          else animRing(s.x, s.y, col);
          if (e.coin === 'brace') s.braced = true;
        }
        await sleep(250);
        break;
      case 'sink':
        logMsg(e.msg);
        animWreck(e.ship);
        removeFromDisplay(e.ship.id);
        await sleep(500);
        break;
      case 'revive':
        animSparkle(e.x, e.y); animRing(e.x, e.y, '180,140,255'); sfxCoinPlay(); logMsg(e.msg);
        await sleep(400);
        break;
    }
  }
}

// ═══ Player input ══════════════════════════════════════

const ptrs = new Map();
let pinch = null, pan = null;

function bindCanvas() {
  canvas.addEventListener('pointerdown', onPointerDown);
  canvas.addEventListener('pointermove', onPointerMove);
  canvas.addEventListener('pointerup', onPointerUp);
  canvas.addEventListener('pointercancel', onPointerUp);
  canvas.addEventListener('pointerleave', onPointerLeave);
  canvas.addEventListener('contextmenu', e => e.preventDefault());
  canvas.addEventListener('wheel', e => {
    e.preventDefault();
    const r = canvas.getBoundingClientRect();
    camZoomAt(e.clientX - r.left, e.clientY - r.top, Math.exp(-e.deltaY * 0.0015));
  }, { passive: false });
  window.addEventListener('keydown', onKey);
}

function eventWorld(e) {
  const r = canvas.getBoundingClientRect();
  return s2w(e.clientX - r.left, e.clientY - r.top);
}
function eventScreen(e) { const r = canvas.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; }

function canInteract() { return G && !UI.busy && isMyTurn() && !isAnimating(); }

function onPointerDown(e) {
  ensureAudio();
  ptrs.set(e.pointerId, eventScreen(e));
  try { canvas.setPointerCapture(e.pointerId); } catch (err) { /* ignore */ }
  if (ptrs.size === 2) {
    const [a, b] = [...ptrs.values()];
    pinch = { d: Math.hypot(a.x - b.x, a.y - b.y), mx: (a.x + b.x) / 2, my: (a.y + b.y) / 2, ang: Math.atan2(b.y - a.y, b.x - a.x) };
    pan = null; UI.dragging = false;
    return;
  }
  if (ptrs.size > 2 || !G) return;
  // Right-drag turns the 3D view round; middle-drag pans.
  if (e.button === 1 || e.button === 2) { pan = { x: e.clientX, y: e.clientY, moved: true, orbit: e.button === 2 && camCanOrbit() }; return; }
  if (isAnimating() || (G.phase === 'play' && !isMyTurn())) {
    if (isAnimating()) skipAnimations();
    pan = { x: e.clientX, y: e.clientY, moved: false, onTap: null };
    return;
  }
  if (!canInteract()) return;
  const w = eventWorld(e);
  if (G.phase === 'islands') { setupPlace(w, 'island'); return; }
  if (G.phase === 'terrain') { setupPlace(w, UI.placeType); return; }
  if (G.phase === 'deploy') { deployTap(w); return; }
  if (G.phase !== 'play') return;
  const sp = eventScreen(e);
  // Nothing in play happens on the press itself: a tap (lifting the finger
  // without dragging) runs it, and a drag pans the view instead. A finger
  // that lands on the table meaning to pan never fires, sails or spends.
  const tap = onTap => { pan = { x: e.clientX, y: e.clientY, moved: false, onTap }; };
  // On-canvas controls first.
  const ch = controlChipAt(sp);
  if (ch) { tap(ch.run); return; }
  if (UI.ring) {
    // Off the ring: another ship opens its own ring, water closes it.
    tap(() => {
      const other = pickShip(w, G.active) || G.order.filter(q => q !== G.active).map(q => pickShip(w, q)).find(Boolean);
      UI.ring = null;
      if (other && ringItems(other).length && other.id !== (UI.sel && UI.sel.id)) { openRing(other); return; }
      UI.sel = null; refresh();
    });
    return;
  }
  switch (UI.mode) {
    case 'move': {
      // A set heading only changes from its handle or the ship itself;
      // anywhere else on the board just pans.
      const m = UI.move;
      if (m.lockHeading || (m.locked && !onMoveHandle(sp) && pickShip(w, G.active) !== m.ship)) { tap(null); return; }
      m.locked = false; UI.dragging = true; setMoveHeading(w);
      return;
    }
    case 'fire': {
      const F = UI.fire;
      if (F.stage === 'slot') { tap(() => { if (UI.fire === F && F.stage === 'slot') { const best = slotAt(w); if (best >= 0) chooseSlot(best); } }); return; }
      // In the elevation step, the aim handle takes you back to aiming.
      if (F.stage === 'power' && F.free && onAimHandle(sp, true)) { F.stage = 'dir'; F.locked = false; UI.dragging = true; firePointer(w, true); refresh(); return; }
      // Only the Fire chip (or button) fires: anywhere else just pans.
      if (F.stage === 'power' || (F.stage === 'dir' && F.locked && !onAimHandle(sp))) { tap(null); return; }
      F.locked = false;
      firePointer(w, true);
      return;
    }
    case 'coin': tap(() => coinTap(w)); return;
    case 'evasive': tap(() => { const side = evasiveSideAt(w); if (side) chooseEvasive(side); }); return;
    case 'revive': tap(() => reviveTap(w)); return;
  }
  const s = pickShip(w, G.active);
  if (s) { tap(() => selectShip(s)); return; }
  // An enemy you can board opens a ring too.
  const foe = G.order.filter(q => q !== G.active).map(q => pickShip(w, q)).find(Boolean);
  if (foe && ringItems(foe).length) { tap(() => openRing(foe)); return; }
  // Empty water: drag to pan the view, tap to deselect (or read an enemy's state).
  tap(() => {
    const enemy = G.order.filter(q => q !== G.active).map(q => pickShip(w, q)).find(Boolean);
    if (enemy) logMsg(`${enemy.name} (${seatName(enemy.owner)}): ${enemy.fit}/${enemy.maxFit} fittings${isDead(enemy) ? ', dead in the water' : ''}${enemy.braced ? ', braced' : ''}.`);
    UI.sel = null; refresh();
  });
}

function onPointerMove(e) {
  if (ptrs.has(e.pointerId)) ptrs.set(e.pointerId, eventScreen(e));
  if (pinch && ptrs.size >= 2) {
    const [a, b] = [...ptrs.values()];
    const d = Math.hypot(a.x - b.x, a.y - b.y), mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
    if (pinch.d > 0) camZoomAt(mx, my, d / pinch.d);
    camPan(mx - pinch.mx, my - pinch.my);
    // Twisting two fingers turns the 3D view.
    const ang = Math.atan2(b.y - a.y, b.x - a.x);
    camRotate(Math.atan2(Math.sin(ang - pinch.ang), Math.cos(ang - pinch.ang)));
    pinch = { d, mx, my, ang };
    return;
  }
  if (pan) {
    const dx = e.clientX - pan.x, dy = e.clientY - pan.y;
    if (pan.moved || Math.hypot(dx, dy) > 6) { pan.moved = true; if (pan.orbit) camOrbit(dx, dy); else camPan(dx, dy); pan.x = e.clientX; pan.y = e.clientY; }
    return;
  }
  if (!G || !isMyTurn()) return;
  const w = eventWorld(e);
  const mouse = e.pointerType === 'mouse';
  if (G.phase === 'islands' || G.phase === 'terrain') {
    const type = G.phase === 'islands' ? 'island' : UI.placeType;
    const r = nextRadius(type);
    const prob = type === 'island' ? islandSpotProblem(w.x, w.y, r) : terrainSpotProblem(w.x, w.y, r);
    UI.ghost = { type, x: w.x, y: w.y, r, ok: !prob, prob };
    return;
  }
  if (G.phase === 'deploy') { deployGhost(w); return; }
  // Mouse hover previews; a click (or lifting a finger) commits.
  if (UI.mode === 'move' && !UI.move.locked && (UI.dragging || mouse)) setMoveHeading(w);
  if (UI.mode === 'fire' && UI.fire && UI.fire.stage === 'dir' && !UI.fire.locked && (UI.dragging || mouse)) firePointer(w, false);
  if (UI.mode === 'fire' && UI.fire && UI.fire.stage === 'slot' && mouse) UI.fire.hover = slotAt(w);
  if (UI.mode === 'evasive' && mouse) { const ch = chipAt(evasiveChipLayout(), eventScreen(e)); UI.evasive.hover = ch ? ch.side : evasiveSideAt(w); }
  if (mouse) {
    const sp = eventScreen(e);
    UI.hoverRing = UI.ring ? (chipAt(ringLayout(), sp) || {}).id || null : null;
    UI.hoverCtl = (chipAt(cancelChipLayout().concat(powerChipLayout()), sp) || {}).id || null;
    if (UI.mode === 'fire' && UI.fire && UI.fire.stage === 'slot') { const ch = chipAt(slotChipLayout(), sp); if (ch) UI.fire.hover = ch.idx; }
    if (UI.mode === 'move' && UI.move && (UI.move.locked || UI.move.lockHeading)) {
      // Hovering a click chip previews that many clicks.
      const ch = chipAt(moveChipLayout(), sp);
      const k = ch ? ch.k : UI.move.cap;
      if (UI.move.hoverK !== (ch ? ch.k : null)) { UI.move.hoverK = ch ? ch.k : null; UI.move.clicks = k; replanMove(); refreshPrompt(); }
    }
  }
  if (UI.mode === 'coin' && mouse) UI.hoverShip = nearestTarget(w);
}

/** Leaving the board without committing drops the preview back to the committed value. */
function onPointerLeave() {
  if (UI.dragging) return;
  if (UI.mode === 'move' && !UI.move.locked && !UI.move.lockHeading) { UI.move.h = UI.move.hc; replanMove(); refreshPrompt(); }
  if (UI.mode === 'fire' && UI.fire && UI.fire.stage === 'dir' && !UI.fire.locked) UI.fire.h = UI.fire.hc;
  if (UI.mode === 'fire' && UI.fire) UI.fire.hover = -1;
  if (UI.evasive) UI.evasive.hover = null;
  UI.hoverShip = null;
}

function commitDrag() {
  if (UI.mode === 'move' && UI.move && !UI.move.lockHeading) {
    const m = UI.move; m.hc = m.plan.rot.h; m.h = m.hc; m.locked = true; arm(); replanMove(); sfxSelect(); refresh();
  } else if (UI.mode === 'fire' && UI.fire && UI.fire.stage === 'dir') {
    // Setting the aim leads straight into choosing the elevation.
    const F = UI.fire; F.hc = F.h; F.locked = true; sfxSelect(); startPower(); refresh();
  }
}
function unlockAim() {
  if (UI.mode === 'move' && UI.move) { UI.move.locked = false; refresh(); }
  else if (UI.mode === 'fire' && UI.fire) { UI.fire.stage = 'dir'; UI.fire.locked = false; refresh(); }
}

function onMoveHandle(sp) {
  const m = UI.move; if (!m || !m.plan) return false;
  const k = moveHandleScreen(m);
  return Math.hypot(sp.x - k.x, sp.y - k.y) < 24;
}
function aimPivot(F) { return F.source === 'island' ? F.island : slotWorld(F.ship, F.slot); }
function onAimHandle(sp, anyStage) {
  const F = UI.fire; if (!F || (F.stage !== 'dir' && !anyStage) || !F.free) return false;
  const k = aimHandleScreen(F);
  return Math.hypot(sp.x - k.x, sp.y - k.y) < 24 || Math.hypot(sp.x - k.cx, sp.y - k.cy) < 16;
}
function slotAt(w) {
  const F = UI.fire; let best = -1, bd = Infinity;
  F.slots.forEach((sl, i) => { const p = slotWorld(F.ship, sl); const d = dist(w.x, w.y, p.x, p.y); if (d < bd) { bd = d; best = i; } });
  return best >= 0 && bd < Math.max(2.5, 20 / worldScale) ? best : -1;
}
function evasiveSideAt(w) {
  const ev = UI.evasive; if (!ev) return null;
  const dp = dist(w.x, w.y, ev.port.end.x, ev.port.end.y), ds = dist(w.x, w.y, ev.stbd.end.x, ev.stbd.end.y);
  return Math.min(dp, ds) < 6 ? (dp < ds ? 'port' : 'stbd') : null;
}

function onPointerUp(e) {
  ptrs.delete(e.pointerId);
  if (ptrs.size < 2) pinch = null;
  if (UI.dragging && ptrs.size === 0) { UI.dragging = false; commitDrag(); }
  UI.dragging = false;
  if (pan && ptrs.size === 0) {
    const p = pan;
    pan = null;
    if (!p.moved && p.onTap && canInteract() && G.phase === 'play') p.onTap();
  }
}

function onKey(e) {
  if (!G) return;
  if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT')) return;
  if (e.key === '+' || e.key === '=') camZoomAt(canvasW / 2, canvasH / 2, 1.25);
  if (e.key === '-') camZoomAt(canvasW / 2, canvasH / 2, 0.8);
  if (!canInteract()) return;
  const ok = e.key === 'Enter' || e.key === ' ';
  if (ok) e.preventDefault();
  if (e.key === 'Escape' && UI.ring) { stepBack(); return; }
  if (UI.mode === 'move' && /^[1-9]$/.test(e.key) && +e.key <= UI.move.cap) { sailClicks(+e.key); return; }
  if (e.key === 'Escape') { stepBack(); return; }
  if (UI.mode === 'move' && !UI.move.lockHeading && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) {
    UI.move.locked = false;
    UI.move.h = normAngle(UI.move.h + (e.key === 'ArrowLeft' ? -1 : 1) * Math.PI / 36);
    replanMove(); UI.move.hc = UI.move.plan.rot.h; UI.move.locked = true; refresh(); e.preventDefault();
    return;
  }
  if (UI.mode === 'fire' && UI.fire.stage === 'power' && (e.key === 'ArrowUp' || e.key === 'ArrowDown')) { setElev(e.key === 'ArrowUp' ? 'lob' : 'flat'); e.preventDefault(); return; }
  if (!ok) return;
  if (UI.mode === 'move') { sailClicks(UI.move.cap); return; }  // Enter sails the full Move Count
  if (UI.mode === 'fire' && UI.fire.stage === 'dir') { if (!UI.fire.locked) commitDrag(); else lockAim(); return; }
  if (UI.mode === 'fire' && UI.fire.stage === 'power') { releaseShot(); return; }
  if (UI.mode === 'evasive' && UI.evasive.pick) { chooseEvasive(UI.evasive.pick); return; }
}

/** What the back step (Esc, or the cross chip) would do now: 'back', 'cancel', or null. */
function stepBackKind() {
  if (UI.ring) return 'cancel';
  switch (UI.mode) {
    case 'move':
      if (UI.move.locked && !UI.move.lockHeading) return 'back';
      return UI.move.ship.stage === 'click' ? null : 'cancel'; // the click after firing must happen
    case 'fire': {
      const F = UI.fire;
      if (F.stage === 'power' && F.free) return 'back';
      if (F.stage === 'dir' && F.locked) return 'back';
      if (F.stage !== 'slot' && F.slots.length > 1) return 'back';
      return 'cancel';
    }
    case 'coin': case 'evasive': case 'revive': return 'cancel';
  }
  return null;
}

/**
 * Back one step: a set heading or aim unlocks first, a chosen gun goes back
 * to picking the gun, then the mode closes and the ship's ring comes back
 * so you can pick something else on the table.
 */
function stepBack() {
  const kind = stepBackKind();
  if (!kind) return;
  sfxSelect();
  if (UI.ring) { UI.ring = null; UI.sel = null; refresh(); return; }
  if (kind === 'back') {
    const F = UI.fire;
    if (UI.mode === 'move' || (F.free && (F.stage === 'power' || F.locked))) { unlockAim(); return; }
    Object.assign(F, { stage: 'slot', slot: null, slotIdx: -1, free: false, locked: false, hover: -1, h: F.ship.h, hc: F.ship.h });
    refresh();
    return;
  }
  const ship = UI.mode === 'coin' || UI.mode === 'revive' ? null : UI.sel;
  cancelMode();
  if (ship && shipById(ship.id) && ringItems(ship).length) openRing(ship);
  else refresh();
}

function pickShip(w, p) {
  let best = null, bd = Infinity;
  const tol = Math.max(2.5, 16 / worldScale);
  for (const s of G.players[p].ships) {
    const sg = shipSeg(s);
    const d = ptSegDist(w.x, w.y, sg.ax, sg.ay, sg.bx, sg.by) - sg.r;
    if (d < tol && d < bd) { bd = d; best = s; }
  }
  return best;
}

function cancelMode() {
  UI.ring = null; UI.hoverRing = null;
  UI.hoverShip = null;
  UI.mode = null; UI.move = null; UI.fire = null; UI.coin = null; UI.evasive = null; UI.targets = null;
}

function selectShip(s) {
  cancelMode();
  UI.sel = s;
  sfxSelect(); hapticTap();
  camFocusShip(s, true);
  if (s.pending === 'shot2') { startFire(s, s.lastSource || 'ship', s.lastIsland != null ? G.terrain[s.lastIsland] : null); return; }
  if (s.stage === 'click' && !s.acted) { startMove(s, 'sail'); return; }
  UI.ring = { id: s.id };
  refresh();
}

// ═══ On-canvas controls ════════════════════════════════
// Everything a ship's turn needs is drawn on the board: a ring menu around
// the selected ship, numbered click chips along the move, slot chips for
// the guns, and side arrows for Evasive. Chips are 40 px on screen at any
// zoom, and sit above the ship so a finger coming from below does not
// cover them. The panel keeps the same actions as a second way in.
const CHIP_R = 20;

const RING_LABEL = { steer: 'Steer', sail: 'Sail on', collect: 'Collect', islandgun: 'Island gun', raise: 'Raise flag', pass: 'Done', scuttle: 'Scuttle' };

function ringItems(ship) {
  const items = [], p = G.active;
  if (!isMyTurn() || G.phase !== 'play') return items;
  if (ship.owner === p) {
    for (const a of shipActions(ship)) {
      const label = a.id === 'fire' ? (ship.gunner ? `Fire x${1 + +ship.gunner}` : 'Fire') : a.id === 'collect' ? a.label : RING_LABEL[a.id] || a.label;
      items.push({ id: a.id, t: a.t, label, icon: a.id, disabled: a.disabled, why: a.why, act: a });
    }
    if (coinWindowOpen(p)) {
      for (const c of ['brace', 'evasive', 'gunner', 'fullsail', 'repair']) {
        if (coinTargets(p, c).includes(ship)) items.push({ id: 'coin-' + c, coin: c, label: COIN_DEFS[c].short, img: COIN_DEFS[c].img });
      }
    }
  } else if (coinWindowOpen(p) && coinTargets(p, 'boarding').includes(ship)) {
    items.push({ id: 'coin-boarding', coin: 'boarding', label: isDead(ship) ? 'Capture' : 'Board', img: COIN_DEFS.boarding.img });
  }
  return items;
}

/** Screen positions of the ring items, worked out fresh each frame so the ring follows pan and zoom. */
function ringLayout() {
  if (!UI.ring || !G || UI.busy) return [];
  const ship = shipById(UI.ring.id);
  if (!ship) return [];
  const items = ringItems(ship);
  if (!items.length) return [];
  const c = w2s(ship.x, ship.y);
  let R = Math.max(w2r(ship.len * 0.6) + 34, 62);
  let dA = 50 / R;
  while (dA * (items.length - 1) > Math.PI * 1.5) { R += 12; dA = 50 / R; }
  const span = dA * (items.length - 1);
  // Above the ship; below it when there is no room above.
  const mid = c.y - R - CHIP_R - 16 < 0 ? Math.PI / 2 : -Math.PI / 2;
  return spreadChips(items.map((it, i) => {
    const a = mid - span / 2 + i * dA;
    return Object.assign({ x: c.x + Math.cos(a) * R, y: c.y + Math.sin(a) * R, r: CHIP_R, cx: c.x, cy: c.y }, it);
  }), 52);
}

/** Numbered chips for 1..Move Count clicks, once the heading is set. */
function moveChipLayout() {
  const m = UI.move;
  if (UI.mode !== 'move' || !m || !m.plan || UI.busy || (!m.locked && !m.lockHeading)) return [];
  const n = m.cap, h = m.plan.rot.h, f = fwdVec(h), st = stbVec(h);
  const start = m.plan.start;
  // On screen: the click spacing, and which way is forward and starboard.
  const s0 = w2s(start.x, start.y), s1 = w2s(start.x + f.x * CLICK_LEN, start.y + f.y * CLICK_LEN);
  const step = Math.hypot(s1.x - s0.x, s1.y - s0.y);
  const sf = sdir(start.x, start.y, f.x, f.y), ss = sdir(start.x, start.y, st.x, st.y);
  const place = sideSign => {
    const out = [];
    if (step >= 44) {
      // Far enough apart: a chip beside each tick on the path.
      const off = w2r(m.ship.wid / 2) + 28;
      for (let k = 1; k <= n; k++) {
        const p = w2s(start.x + f.x * k * CLICK_LEN, start.y + f.y * k * CLICK_LEN);
        out.push({ k, x: p.x + ss.x * off * sideSign, y: p.y + ss.y * off * sideSign, r: CHIP_R });
      }
    } else {
      // Zoomed out: a row across the course just past the bow at the far end.
      const tip = w2s(start.x + f.x * (n * CLICK_LEN + m.ship.len / 2), start.y + f.y * (n * CLICK_LEN + m.ship.len / 2));
      const bx = tip.x + sf.x * 34, by = tip.y + sf.y * 34;
      for (let k = 1; k <= n; k++) {
        const o = (k - (n + 1) / 2) * 46 * sideSign;
        out.push({ k, x: bx + ss.x * o, y: by + ss.y * o, r: CHIP_R });
      }
    }
    return out;
  };
  const inside = arr => arr.every(c => c.x > CHIP_R && c.x < canvasW - CHIP_R && c.y > CHIP_R && c.y < canvasH - CHIP_R);
  let chips = place(1);
  if (!inside(chips)) { const alt = place(-1); if (inside(alt)) chips = alt; }
  if (!inside(chips) && step < 44) {
    // Row off the board past the bow: put it beside the ship instead.
    const c = w2s(m.ship.x, m.ship.y), R = w2r(m.ship.len * 0.6) + 40;
    chips = []; const mid = c.y - R - 30 < 0 ? Math.PI / 2 : -Math.PI / 2;
    for (let k = 1; k <= n; k++) { const a = mid + (k - (n + 1) / 2) * (48 / R); chips.push({ k, x: c.x + Math.cos(a) * R, y: c.y + Math.sin(a) * R, r: CHIP_R }); }
  }
  return spreadChips(chips, 46);
}

/** One chip per cannon slot, fanned out around the ship in its firing direction. */
function slotChipLayout() {
  const F = UI.fire;
  if (UI.mode !== 'fire' || !F || F.stage !== 'slot' || UI.busy) return [];
  // Around the ship, or around the island for its guns.
  const ship = F.ship, hub = F.source === 'island' ? F.island : ship, c = w2s(hub.x, hub.y);
  const R = Math.max(w2r(F.source === 'island' ? hub.r + 1.5 : ship.len * 0.6) + 40, 70);
  const items = F.slots.map((sl, idx) => {
    const w = slotWorld(ship, sl);
    const hh = sl.free ? normAngle(ship.h + (ship.turretRel || 0)) : w.h;
    // Every chip's direction is taken at the hub, so guns that face the
    // same way (the Industry's bow and turret) tie exactly instead of
    // swapping places with the 3D camera's perspective.
    const d = sdir(hub.x, hub.y, Math.sin(hh), -Math.cos(hh));
    const lbl = sl.island != null ? sl.label : sl.free ? 'Turret' : sl.label === 'Bow' ? 'Bow' : sl.label.startsWith('Stern') ? (sl.label === 'Stern' ? 'Centre' : sl.label.endsWith('port') ? 'Port' : 'Stbd')
      : sl.label.endsWith('fore') ? 'Fore' : sl.label.endsWith('aft') ? 'Aft' : 'Mid';
    return { idx, a: Math.atan2(d.y, d.x), sw: w2s(w.x, w.y), label: lbl };
  }).sort((p, q) => (Math.abs(p.a - q.a) > 1e-6 ? p.a - q.a : 0) || p.idx - q.idx);
  // Keep neighbours at least 46 px apart around the ring.
  const minA = 46 / R;
  for (let pass = 0; pass < 4; pass++) {
    for (let i = 1; i < items.length; i++) {
      const gap = items[i].a - items[i - 1].a;
      if (gap < minA) { const push = (minA - gap) / 2; items[i - 1].a -= push; items[i].a += push; }
    }
  }
  return spreadChips(items.map(it => ({ idx: it.idx, label: it.label, slot: it.sw, r: CHIP_R,
    x: c.x + Math.cos(it.a) * R, y: c.y + Math.sin(it.a) * R })), 54);
}

function evasiveChipLayout() {
  const ev = UI.evasive;
  if (UI.mode !== 'evasive' || !ev || UI.busy) return [];
  return ['port', 'stbd'].map(side => {
    const pl = ev[side], sgn = side === 'port' ? -1 : 1, st0 = stbVec(ev.ship.h), st = sdir(pl.end.x, pl.end.y, st0.x, st0.y);
    const p = w2s(pl.end.x, pl.end.y), off = w2r(ev.ship.wid / 2) + 26;
    return { side, label: side === 'port' ? 'Port' : 'Starboard', dir: { x: st.x * sgn, y: st.y * sgn }, r: CHIP_R,
      x: clamp(p.x + st.x * sgn * off, CHIP_R + 2, canvasW - CHIP_R - 2), y: clamp(p.y + st.y * sgn * off, CHIP_R + 2, canvasH - CHIP_R - 2) };
  });
}

/**
 * The elevation step: Straight out and Tipped up side by side behind the
 * gun, with Fire set apart at one end and the cross at the other, so a
 * thumb choosing the elevation does not land on Fire.
 */
function powerChipLayout() {
  const F = UI.fire;
  if (UI.mode !== 'fire' || !F || F.stage !== 'power' || UI.busy || !isMyTurn() || !F.slot) return [];
  const hub = F.source === 'island' ? F.island : F.ship, c = w2s(hub.x, hub.y);
  const R = Math.max(w2r(F.source === 'island' ? hub.r + 1.5 : F.ship.len * 0.6) + 44, 76);
  // Opposite the shot, so the chips stay clear of the line it flies along.
  const d = sdir(hub.x, hub.y, Math.sin(F.h), -Math.cos(F.h)), back = Math.atan2(-d.y, -d.x), u = 54 / R;
  const at = (k, o) => Object.assign({ x: c.x + Math.cos(back + k * u) * R, y: c.y + Math.sin(back + k * u) * R, r: CHIP_R }, o);
  return spreadChips([
    at(-0.5, { id: 'flat', label: 'Straight' }),
    at(0.5, { id: 'lob', label: 'Tipped up' }),
    at(2.05, { id: 'fire', label: 'Fire!', r: CHIP_R + 5 }),
  ], 56);
}

/** Obstacles the cross chip keeps clear of: this mode's chips and drag handles. */
function chipObstacles() {
  const out = [...moveChipLayout(), ...slotChipLayout(), ...powerChipLayout(), ...evasiveChipLayout()];
  if (UI.mode === 'move' && UI.move && UI.move.plan && !UI.move.lockHeading) out.push(Object.assign({ r: 26 }, moveHandleScreen(UI.move)));
  if (UI.mode === 'fire' && UI.fire && UI.fire.free && UI.fire.slot) { const k = aimHandleScreen(UI.fire); out.push({ x: k.x, y: k.y, r: 26 }); }
  return out;
}

/**
 * The cross chip: steps back or cancels, right beside the controls it
 * belongs to. It sits astern of the ship (as it was before this turn, so it
 * does not swing about while you steer), away from anything else.
 */
function cancelChipLayout() {
  if (!G || G.phase !== 'play' || UI.busy || !isMyTurn() || !UI.mode) return [];
  const kind = stepBackKind();
  if (!kind) return [];
  const label = kind === 'back' ? 'Back' : 'Cancel';
  const ship = UI.mode === 'move' ? UI.move.ship : UI.mode === 'fire' ? UI.fire.ship : UI.mode === 'evasive' ? UI.evasive.ship : null;
  // Coins and Return from the Deep have no ship yet: bottom left of the table.
  if (!ship) return [{ id: 'cancel', label, r: CHIP_R, x: CHIP_R + 14, y: canvasH - CHIP_R - 30 }];
  const hub = UI.mode === 'fire' && UI.fire.source === 'island' ? UI.fire.island : ship, c = w2s(hub.x, hub.y);
  const others = chipObstacles();
  const R0 = Math.max(w2r(hub === ship ? ship.len * 0.6 : hub.r + 1.5) + 44, 76);
  const d = sdir(hub.x, hub.y, Math.sin(ship.h), -Math.cos(ship.h)), a0 = Math.atan2(-d.y, -d.x);
  const clear = p => p.x > CHIP_R + 3 && p.x < canvasW - CHIP_R - 3 && p.y > CHIP_R + 3 && p.y < canvasH - CHIP_R - 18
    && others.every(o => Math.hypot(o.x - p.x, o.y - p.y) >= o.r + CHIP_R + 16);
  for (const R of [R0, R0 + 50, R0 + 100]) {
    for (let i = 0; i < 18; i++) {
      const a = a0 + (i % 2 ? 1 : -1) * Math.ceil(i / 2) * (Math.PI / 9);
      const p = { x: c.x + Math.cos(a) * R, y: c.y + Math.sin(a) * R };
      if (clear(p)) return [{ id: 'cancel', label, r: CHIP_R, x: p.x, y: p.y }];
    }
  }
  return [{ id: 'cancel', label, r: CHIP_R, x: CHIP_R + 14, y: canvasH - CHIP_R - 30 }];
}

// Chips that commit something (sail, fire, slide) wait a moment after they
// appear, so the second half of a quick double tap cannot set one off.
const ARM_MS = 350;
function arm() { UI.armAt = performance.now() + ARM_MS; }
function armed() { return performance.now() >= (UI.armAt || 0); }

/** The on-canvas chip under a screen point, with what tapping it does. */
function controlChipAt(sp) {
  let ch;
  if ((ch = chipAt(cancelChipLayout(), sp))) return { ch, run: stepBack };
  if (UI.ring && (ch = chipAt(ringLayout(), sp))) return { ch, run: () => runRingItem(ch) };
  if ((ch = chipAt(moveChipLayout(), sp))) return { ch, run: () => { if (armed()) sailClicks(ch.k); } };
  if ((ch = chipAt(slotChipLayout(), sp))) return { ch, run: () => chooseSlot(ch.idx) };
  if ((ch = chipAt(powerChipLayout(), sp))) return { ch, run: () => { if (ch.id !== 'fire') setElev(ch.id); else if (armed()) releaseShot(); } };
  if ((ch = chipAt(evasiveChipLayout(), sp))) return { ch, run: () => { if (armed()) chooseEvasive(ch.side); } };
  return null;
}

/** Keep chips on the canvas and at least `gap` px apart (after clamping at an edge). */
function spreadChips(arr, gap = 50) {
  const cl = c => { c.x = clamp(c.x, CHIP_R + 3, canvasW - CHIP_R - 3); c.y = clamp(c.y, CHIP_R + 3, canvasH - CHIP_R - 18); };
  arr.forEach(cl);
  for (let pass = 0; pass < 12; pass++) {
    let moved = false;
    for (let i = 0; i < arr.length; i++) for (let j = i + 1; j < arr.length; j++) {
      const a = arr[i], b = arr[j], dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy);
      if (d >= gap) continue;
      const ux = d > 0.1 ? dx / d : 1, uy = d > 0.1 ? dy / d : 0, push = (gap - d) / 2;
      a.x -= ux * push; a.y -= uy * push; b.x += ux * push; b.y += uy * push;
      cl(a); cl(b); moved = true;
    }
    if (!moved) break;
  }
  return arr;
}

function chipAt(arr, sp) { return arr.find(it => Math.hypot(sp.x - it.x, sp.y - it.y) <= it.r + 4); }

function openRing(ship) {
  cancelMode();
  UI.sel = ship.owner === G.active ? ship : null;
  UI.ring = { id: ship.id };
  camFocusShip(ship, true);
  refresh();
}

async function runRingItem(it) {
  const ship = shipById(UI.ring && UI.ring.id);
  UI.ring = null;
  if (!ship) return;
  if (it.disabled) { logMsg(it.why); sfxError(); UI.ring = { id: ship.id }; return; }
  sfxSelect();
  if (it.coin) { UI.sel = ship.owner === G.active ? ship : null; await playCoin(it.coin, ship); return; }
  UI.sel = ship;
  await doShipAction(it.act);
}

async function sailClicks(k) {
  const m = UI.move;
  if (!m) return;
  if (!m.locked && !m.lockHeading) { m.hc = m.plan.rot.h; m.locked = true; }
  m.clicks = clamp(k, 1, m.cap);
  replanMove();
  await commitMove();
}

// ─── Setup phases (local games only) ──────────────────

const nextR = {};
function nextRadius(type) {
  if (!nextR[type]) nextR[type] = type === 'island' ? islandRadius() : terrainRadius(type);
  return nextR[type];
}

function setupPlace(w, type) {
  const r = nextRadius(type);
  const prob = type === 'island' ? islandSpotProblem(w.x, w.y, r) : terrainSpotProblem(w.x, w.y, r);
  if (prob) { logMsg(prob); sfxError(); return; }
  placeSetupPiece(type, w.x, w.y, r);
}

function placeSetupPiece(type, x, y, r) {
  addTerrain(type, x, y, r);
  sfxSelect(); hapticTap();
  UI.ghost = null; delete nextR[type];
  if (G.phase === 'islands') {
    // Players take turns placing one island each.
    if (islands().length >= G.islandCount) { G.phase = 'terrain'; G.active = 1; }
    else G.active = nextSeat(G.active);
  } else {
    G.terrainPlaced[G.active]++;
    if (G.terrainPlaced[G.active] >= 3) terrainDone();
  }
  refresh(); kickAI();
}

function randomSetupPiece() {
  const type = G.phase === 'islands' ? 'island' : UI.placeType;
  for (let a = 0; a < 400; a++) {
    const r = type === 'island' ? islandRadius() : terrainRadius(type);
    const sz = tableSize(), x = r + Math.random() * (sz.w - 2 * r), y = r + Math.random() * (sz.h - 2 * r);
    const bad = type === 'island' ? islandSpotProblem(x, y, r) : (terrainSpotProblem(x, y, r) || islandSpotProblemForTerrain(x, y, r));
    if (!bad) { placeSetupPiece(type, x, y, r); return true; }
  }
  // No room left for the rulebook spacing: stop placing.
  if (G.phase === 'islands') { G.phase = 'terrain'; G.active = 1; refresh(); kickAI(); }
  return false;
}

function terrainDone() {
  // Each player may add up to three rocks or reefs (the rulebook says 2 to 6 in total).
  G.terrainPlaced[G.active] = Math.max(G.terrainPlaced[G.active], 3);
  const next = G.order.find(q => G.terrainPlaced[q] < 3);
  if (next) G.active = next;
  else { G.phase = 'deploy'; G.active = 1; }
  UI.ghost = null;
  refresh(); kickAI();
}

function nextUnplaced(p) { return G.players[p].ships.find(s => !s.placed); }

function deployGhost(w) {
  const ship = nextUnplaced(G.active);
  if (!ship) { UI.ghost = null; return null; }
  const ps = deployPoseAt(G.active, ship, w);
  UI.ghost = { ship, pose: ps, ok: canDeployAt(ship, ps) };
  return UI.ghost;
}

function deployTap(w) {
  const gh = deployGhost(w);
  if (!gh) return;
  if (!gh.ok) { logMsg('No room there.'); sfxError(); return; }
  Object.assign(gh.ship, gh.pose); gh.ship.placed = true;
  sfxSelect(); hapticTap();
  UI.ghost = null;
  refresh();
}

function deployAuto() { autoDeploy(G.active); UI.ghost = null; refresh(); }
function deployUndo() {
  const placed = G.players[G.active].ships.filter(s => s.placed);
  if (placed.length) placed[placed.length - 1].placed = false;
  refresh();
}
function deployConfirm() {
  if (nextUnplaced(G.active)) return;
  const next = G.order.find(q => G.players[q].ships.some(s => !s.placed));
  if (next) G.active = next;
  else {
    applyHomeWaters();
    G.phase = 'play'; G.active = 1; G.turn = 1;
    beginTurn();
    announceTurn();
  }
  UI.ghost = null;
  refresh(); kickAI();
}

// ─── Move ─────────────────────────────────────────────

/** kind 'steer' (Set Heading, then click) or 'sail' (heading held). */
function startMove(ship, kind) {
  cancelMode();
  UI.sel = ship;
  UI.mode = 'move';
  // h: what the preview shows; hc: the committed heading Sail uses.
  UI.move = { ship, kind, h: ship.h, hc: ship.h, locked: false, clicks: ship.moveCount, lockHeading: kind === 'sail', plan: null };
  arm();
  replanMove();
  refresh();
}

function replanMove() {
  const m = UI.move;
  const h = m.lockHeading ? m.ship.h : m.h;
  // The most clicks on this heading: the Move Count, shifted by Trade Winds.
  const cap = moveCountAt(m.ship, planRotate(m.ship, h, pivotFor(m.ship)).h);
  // A full sail stays full as the heading swings into or out of the wind.
  if (m.cap == null || m.clicks >= m.cap || m.clicks > cap) m.clicks = cap;
  m.cap = cap;
  m.plan = planMove(m.ship, h, m.clicks, pivotFor(m.ship));
}

function setMoveHeading(w) {
  const m = UI.move;
  if (!m || m.lockHeading) return;
  // Aim from the pivot near the stern (pivotPose), so the bow follows the pointer.
  const f = fwdVec(m.ship.h), back = m.ship.len * PIVOT_BACK;
  const px = m.ship.x - f.x * back, py = m.ship.y - f.y * back;
  if (dist(w.x, w.y, px, py) < 1) return;
  m.h = headingTo(w.x - px, w.y - py);
  replanMove();
  refreshPrompt();
}

function changeClicks(d) {
  const m = UI.move;
  m.clicks = clamp(m.clicks + d, 1, m.cap);
  replanMove(); refresh();
}

async function commitMove() {
  const m = UI.move;
  if (!m || UI.busy) return;
  const { ship, clicks } = m;
  const id = ship.id;
  const hh = m.lockHeading ? ship.h : m.hc;
  cancelMode();
  const res = await perform({ t: 'move', ship: id, h: hh, clicks });
  if (!res.ok || !G || G.phase !== 'play') return;
  const s = shipById(id);
  if (s && !s.acted && s.turnsLeft > 0 && G.active === s.owner) { logMsg(`${s.name}: next turn.`); UI.sel = s; refresh(); return; }
  UI.sel = null; refresh();
}

// ─── Fire ─────────────────────────────────────────────

function startFire(ship, source, island) {
  cancelMode();
  UI.sel = ship;
  UI.mode = 'fire';
  const slots = source === 'ship' ? shipSlots(ship) : islandSlots(island);
  UI.fire = { ship, source, island, slots, slot: null, slotIdx: -1, h: ship.h, hc: ship.h, locked: false, free: false, hover: -1, stage: 'slot', elev: (UI.lastElev || 'flat') };
  if (source === 'ship' && slots.length === 1) chooseSlot(0);
  refresh();
}

function chooseSlot(idx) {
  const F = UI.fire;
  F.slot = F.slots[idx]; F.slotIdx = idx;
  if (F.slot.free) { F.stage = 'dir'; F.free = true; F.locked = false; F.h = F.hc = normAngle(F.ship.h + (F.ship.turretRel || 0)); }
  else {
    if (F.slot.island != null) F.h = F.hc = F.slot.h;
    startPower();
  }
  sfxSelect();
  refresh();
}

// The 'power' step: the cannon has no power setting, only two elevations,
// straight out or tipped up. Pick one, then fire.
function startPower() {
  UI.fire.stage = 'power';
  arm();
}

function setElev(elev) {
  const F = UI.fire;
  if (!F) return;
  F.elev = UI.lastElev = elev;
  // The turret's blind cones differ by elevation: keep it out of the new ones.
  if (F.free) { F.h = turretAim(F.ship, F.h, elev); if (F.hc != null) F.hc = turretAim(F.ship, F.hc, elev); }
  sfxSelect(); refresh();
}

function fireOrigin(F) { return fireOriginFor(F.ship, F); }

function firePointer(w, isDown) {
  const F = UI.fire;
  if (F.stage === 'slot') {
    const best = slotAt(w);
    if (best >= 0) chooseSlot(best);
    return;
  }
  if (F.stage === 'dir') {
    const o = F.source === 'island' ? F.island : slotWorld(F.ship, F.slot);
    if (dist(w.x, w.y, o.x, o.y) > 0.8) F.h = F.free ? turretAim(F.ship, headingTo(w.x - o.x, w.y - o.y), F.elev) : headingTo(w.x - o.x, w.y - o.y);
    if (isDown) UI.dragging = true;
    return;
  }
  if (F.stage === 'power' && isDown) releaseShot();
}

function lockAim() {
  const F = UI.fire;
  if (!F || F.stage !== 'dir') return;
  F.h = F.hc; F.locked = true;
  startPower(); refresh();
}

async function releaseShot() {
  const F = UI.fire;
  if (!F || F.stage !== 'power' || UI.busy) return;
  const id = F.ship.id;
  const a = { t: 'fire', ship: id, source: F.source, slot: F.slotIdx, island: F.island ? F.island.id : null, h: F.free ? F.hc : F.h, elev: F.elev };
  cancelMode();
  const res = await perform(a);
  if (!res.ok || !G || G.phase !== 'play') return;
  const s = shipById(id);
  if (s && s.pending === 'shot2') {
    logMsg('Skilled Gunner: fire the second shot.');
    startFire(s, a.source, a.island != null ? G.terrain[a.island] : null);
    return;
  }
  if (s && s.stage === 'click' && !s.acted) { startMove(s, 'sail'); return; }
  if (s && !s.acted && s.turnsLeft > 0) { logMsg(`${s.name}: next turn.`); UI.sel = s; refresh(); return; }
  UI.sel = null; refresh();
}

async function skipSecond() {
  const s = UI.sel;
  if (!s) return;
  const id = s.id;
  cancelMode();
  const res = await perform({ t: 'skipShot', ship: id });
  const again = res.ok && shipById(id);
  if (again && again.stage === 'click' && !again.acted) { startMove(again, 'sail'); return; }
  UI.sel = null; refresh();
}

// ─── Ship actions menu ────────────────────────────────

function shipActions(ship) {
  const acts = [];
  if (ship.owner !== G.active || G.phase !== 'play') return acts;
  const dead = isDead(ship);
  if (!ship.acted && !ship.pending) {
    if (ship.stage === 'click') acts.push({ id: 'sail', label: 'Sail on' });
    else if (ship.fullSail) { const all = ship.fullSailTotal || 2; acts.push({ id: 'steer', label: `Steer and sail (Full Sail, ${all - ship.fullSail + 1} of ${all})` }); }
    else if (ship.noAction) acts.push({ id: 'sail', label: 'Sail on (no action)' });
    else {
      const x2 = ship.turnsLeft > 1 ? ` (turn 1 of ${ship.turnsLeft})` : '';
      if (!dead) acts.push({ id: 'steer', label: 'Steer and sail' + x2 });
      acts.push({ id: 'fire', label: (ship.gunner ? `Fire ${timesWord(1 + +ship.gunner)}` : 'Fire') + (dead ? '' : ', then sail') });
      const coll = passiveOf(ship.owner) === 'harvest' ? 'Collect 2' : 'Collect';
      const touching = touchingIslands(ship).map(i => G.terrain[i]);
      for (const t of touching) {
        if (dead) continue; // a dead ship fires its own guns, and that is all
        if (t.owner === ship.owner) {
          const why = collectProblem(ship, t);
          acts.push({ id: 'collect', t, label: coll, disabled: !!why, why });
          acts.push({ id: 'islandgun', t, label: 'Island gun' });
        } else {
          const why = raiseFlagProblem(ship, t);
          acts.push({ id: 'raise', t, label: 'Raise flag', disabled: !!why, why });
        }
      }
      // Out at sea: the ship nearest an island you hold collects there, then sails on.
      for (const t of collectIslands(ship)) if (!touching.includes(t)) acts.push({ id: 'collect', t, label: coll + ', then sail' });
      if (dead) acts.push({ id: 'pass', label: 'Done' });
    }
  }
  if (dead) acts.push({ id: 'scuttle', label: 'Scuttle' });
  return acts;
}

async function doShipAction(act) {
  const ship = UI.sel;
  if (!ship || !canInteract()) return;
  // A kept panel button may hold an island from an older copy of the state.
  if (act.t) act = Object.assign({}, act, { t: G.terrain[act.t.id] || act.t });
  switch (act.id) {
    case 'steer': startMove(ship, 'steer'); return;
    case 'sail': startMove(ship, 'sail'); return;
    case 'fire': startFire(ship, 'ship'); return;
    case 'islandgun': startFire(ship, 'island', act.t); return;
  }
  if (act.disabled) { logMsg(act.why); sfxError(); return; }
  cancelMode();
  const a = { t: act.id, ship: ship.id };
  if (act.t) a.island = act.t.id;
  const res = await perform(a);
  const s = res.ok && shipById(ship.id);
  if (s && s.stage === 'click' && !s.acted && G.active === s.owner) { startMove(s, 'sail'); return; }
  if (s && !s.acted && s.turnsLeft > 0 && G.active === s.owner) { UI.sel = s; refresh(); return; }
  UI.sel = null; refresh();
}

// ─── Coins ────────────────────────────────────────────

function onCoinTap(p, id) {
  ensureAudio();
  if (!canInteract() || p !== G.active) return;
  if (!coinWindowOpen(p)) { logMsg('Coins are spent between ships, before a ship starts its action.'); sfxError(); return; }
  if (G.players[p].coins[id] <= 0) return;
  if (UI.mode === 'coin' && UI.coin === id) { cancelMode(); refresh(); return; }
  const targets = coinTargets(p, id);
  cancelMode();
  if (!targets.length) { logMsg(`${COIN_DEFS[id].name}: no ship can use it right now.`); sfxError(); refresh(); return; }
  UI.mode = 'coin'; UI.coin = id; UI.targets = targets; UI.sel = null;
  hapticTap();
  refresh();
}

function nearestTarget(w) {
  let target = null, bd = Infinity;
  for (const s of UI.targets || []) {
    const sg = shipSeg(s);
    const d = ptSegDist(w.x, w.y, sg.ax, sg.ay, sg.bx, sg.by) - sg.r;
    if (d < bd) { bd = d; target = s; }
  }
  return target && bd <= Math.max(3, 18 / worldScale) ? target : null;
}

async function coinTap(w) {
  const id = UI.coin;
  let target = null, bd = Infinity;
  for (const s of UI.targets) {
    const sg = shipSeg(s);
    const d = ptSegDist(w.x, w.y, sg.ax, sg.ay, sg.bx, sg.by) - sg.r;
    if (d < bd) { bd = d; target = s; }
  }
  if (!target || bd > Math.max(3, 18 / worldScale)) return;
  await playCoin(id, target);
}

async function playCoin(id, target) {
  cancelMode();
  if (id === 'evasive') {
    UI.sel = target;
    UI.mode = 'evasive';
    UI.evasive = Object.assign({ ship: target }, evasivePlans(target));
    arm();
    refresh();
    return;
  }
  await perform({ t: 'coin', coin: id, target: target.id });
}


async function chooseEvasive(side) {
  const ev = UI.evasive;
  if (!ev) return;
  cancelMode();
  await perform({ t: 'coin', coin: 'evasive', target: ev.ship.id, side });
  UI.sel = null; refresh();
}

function startRevive() {
  if (!reviveAllowed(G.active)) return;
  cancelMode();
  UI.mode = 'revive';
  refresh();
}

async function reviveTap(w) {
  const p = G.active;
  const t = islands().find(t => t.owner === p && dist(w.x, w.y, t.x, t.y) < t.r + 4);
  if (!t) { logMsg('Tap one of your islands.'); return; }
  cancelMode();
  await perform({ t: 'revive', island: t.id });
}

async function endTurn() { cancelMode(); UI.sel = null; await perform({ t: 'endTurn' }); }
async function declareVictory() { await perform({ t: 'declare' }); }

// ═══ Panels ════════════════════════════════════════════

function refresh() {
  if (!G || $('game').style.display === 'none') return;
  if (isOnline()) {
    if (NET.seat != null) buildPanel(NET.seat, $('panel1'));
    else buildSpectatorPanel($('panel1'));
    buildScoreboard($('panel2'));
  } else {
    $('panel2').classList.remove('scoreboard');
    buildPanel(1, $('panel1')); buildPanel(2, $('panel2'));
  }
}

function btn(label, fn, opts = {}) {
  const b = document.createElement('button');
  b.className = 'actBtn' + (opts.cls ? ' ' + opts.cls : '');
  b.textContent = label;
  if (opts.act) b.dataset.act = opts.act;
  if (opts.disabled) b.classList.add('dim');
  if (opts.title) b.title = opts.title;
  b.addEventListener('click', e => { e.stopPropagation(); ensureAudio(); fn(); });
  return b;
}

function menuButton(el) {
  const mb = document.createElement('button');
  mb.className = 'menuBtn'; mb.textContent = '☰'; mb.title = 'Menu';
  mb.addEventListener('click', e => { e.stopPropagation(); showMenu(); });
  el.querySelector('.pHead').appendChild(mb);
}

function coinTrayInto(tray, p, active) {
  const open = active && coinWindowOpen(p) && isMyTurn();
  for (const id of COIN_ORDER) {
    const n = G.players[p].coins[id];
    const b = document.createElement('button');
    b.className = 'coin' + (n ? '' : ' none') + (open && n ? ' live' : '') + (UI.mode === 'coin' && UI.coin === id && active ? ' sel' : '');
    b.dataset.coin = id;
    b.title = `${COIN_DEFS[id].name}: ${COIN_DEFS[id].text}`;
    b.innerHTML = `<img src="${COIN_DEFS[id].img}" alt=""><span class="cn">${COIN_DEFS[id].short}</span>${n ? `<span class="cc">${n}</span>` : ''}`;
    b.addEventListener('click', e => { e.stopPropagation(); onCoinTap(p, id); });
    tray.appendChild(b);
  }
}

function buildPanel(p, el) {
  const f = FACTION_DEFS[G.factions[p]];
  const active = G.active === p && G.phase !== 'over';
  el.classList.toggle('active', active);
  el.classList.remove('scoreboard');
  // A computer's panel never has buttons, so it keeps a shorter fixed size.
  el.classList.toggle('compact', !isOnline() && !!aiControlled[p]);
  el.style.setProperty('--pc', colorOf(p).main);
  el.style.setProperty('--pcd', colorOf(p).dark);
  const out = el;
  el = document.createElement('div');
  const sc = G.phase === 'play' || G.phase === 'over' ? scoreBreakdown()[p] : null;
  const who = isOnline() ? `${seatName(p)} (you)` : aiControlled[p] ? (setupChoice.solo && p === 2 ? 'Computer' : `P${p} (AI)`) : `Player ${p}`;
  el.innerHTML = `
    <div class="pHead">
      <span class="pDot"></span><span class="pWho">${esc(who)}</span>
      <span class="pFaction">${esc(f.name)}</span>
      ${sc ? `<span class="pScore" title="${esc(scoreTitle(sc))}">${sc.total} pts</span>
      <span class="pMeta">${scoreMeta(sc)}</span>` : ''}
      ${isOnline() ? '<span class="pTimer" id="turnTimer"></span>' : ''}
    </div>
    <div class="coinTray"></div>
    <div class="pBar"><div class="prompt"></div><div class="acts"></div></div>`;
  if (p === 1 || !setupChoice.solo || isOnline()) menuButton(el);
  if (G.phase === 'play' || G.phase === 'over') coinTrayInto(el.querySelector('.coinTray'), p, active);
  const prompt = el.querySelector('.prompt'), acts = el.querySelector('.acts');
  if (active) fillBar(p, prompt, acts);
  else if (G.phase === 'play') prompt.textContent = isOnline() ? `Waiting for ${seatName(G.active)}.` : 'Waiting.';
  else if (G.phase !== 'over') prompt.textContent = 'Waiting.';
  if (!G.players[p].ships.length && G.phase === 'play') prompt.textContent = 'Your fleet is gone. You can keep watching.';
  commitPanel(out, el);
}

/**
 * Swap a freshly built panel in only if it looks different. Most refreshes
 * change nothing a player can see, and on a slow phone rebuilding the DOM
 * (and restyling it) every time is the expensive part.
 */
function commitPanel(el, fresh) {
  if (el.innerHTML === fresh.innerHTML) return;
  el.replaceChildren(...fresh.childNodes);
}

// Scores (rulebook v0.6): islands x2, prize fittings x1, prize hulls x2,
// +2 most ships, +2 most islands; Treasure Fleet coins x1.
function scoreTitle(sc) {
  return `Islands ${sc.islands} x${VP_ISLAND}, prize fittings ${sc.fittings} x${VP_PRIZE_FITTING}, prize hulls ${sc.hulls} x${VP_PRIZE_HULL}, coins ${sc.hoard}, bonus ${sc.bonus}`;
}
function scoreMeta(sc) {
  return `${sc.islands} isl · ${sc.fittings + sc.hulls ? `${sc.fittings} fit ${sc.hulls} hull · ` : ''}${sc.ships} ships · ${sc.coins} coins`;
}

function buildSpectatorPanel(el) {
  el.classList.remove('active', 'scoreboard', 'compact');
  el.style.setProperty('--pc', '#6b4c30'); el.style.setProperty('--pcd', '#3c2415');
  el.innerHTML = `<div class="pHead"><span class="pWho">Watching</span><span class="pFaction">${esc(NET.room ? NET.room.name : '')}</span><span class="pTimer" id="turnTimer"></span></div>
    <div class="pBar"><div class="prompt">${G.phase === 'play' ? `${esc(seatName(G.active))} is playing.` : ''}</div></div>`;
  menuButton(el);
}

function buildScoreboard(el) {
  el.classList.add('scoreboard'); el.classList.remove('active', 'compact');
  el.style.setProperty('--pc', colorOf(G.active).main);
  const sc = scoreBreakdown();
  el.innerHTML = `<div class="sbRows">${G.order.map(p => {
    const pl = G.players[p], out = !pl.ships.length;
    const away = NET.away && NET.away.includes(p);
    return `<div class="sbRow${p === G.active && G.phase === 'play' ? ' on' : ''}${out ? ' out' : ''}" style="--pc:${colorOf(p).main};--pcd:${colorOf(p).dark}">
      <span class="pDot"></span><span class="sbName">${esc(pl.name)}${p === NET.seat ? ' (you)' : ''}${pl.ai ? ' (AI)' : ''}${away ? ' (away)' : ''}</span>
      <span class="sbFac">${esc(FACTION_DEFS[G.factions[p]].name)}</span>
      <span class="sbPts">${sc[p].total} pts</span>
      <span class="sbMeta">${scoreMeta(sc[p])}</span></div>`;
  }).join('')}</div>`;
}

function refreshPrompt() {
  const el = $('panel1').querySelector('.prompt');
  if (el && UI.mode === 'move') el.textContent = movePrompt();
}

function movePrompt() {
  const m = UI.move;
  const pl = m.plan;
  const n = pl ? Math.round(pl.moved / CLICK_LEN * 10) / 10 : 0;
  const head = m.lockHeading ? 'Heading held.'
    : m.locked ? 'Heading set. Sail, or drag the handle to change it.'
    : `Drag the handle, or move the mouse and click, to set heading (up to ${pivotFor(m.ship)}\u00B0).`;
  const stop = pl && pl.stoppedBy && pl.moved < pl.planned - 0.05 ? ` Stops after ${n} of ${m.clicks}.` : '';
  const off = pl && pl.stoppedBy === 'edge' && pl.moved < 0.05 ? ' It is against the edge and will not move.' : pl && pl.stoppedBy === 'edge' ? ' Stops at the edge.' : '';
  const wd = pl ? windDelta(pl.rot.h) : 0;
  const wind = wd > 0 ? ` Fair wind, so up to ${m.cap}.` : wd < 0 ? ` Foul wind, so up to ${m.cap}.` : '';
  return `${head} Sail ${m.clicks} click${m.clicks > 1 ? 's' : ''} forward.${wind}${stop}${off}`;
}

function fillBar(p, prompt, acts) {
  const say = t => { prompt.textContent = t; };
  if (!isMyTurn()) { say(isOnline() ? `Waiting for ${seatName(G.active)}.` : 'Thinking...'); return; }
  if (UI.busy) { say(UI.msg || '...'); return; }
  switch (G.phase) {
    case 'islands':
      say(`Place an island (${G.islandCount - islands().length} left). Tap inside the dotted line.`);
      acts.appendChild(btn('Random spot', randomSetupPiece, { act: 'random' }));
      return;
    case 'terrain':
      say(`Rocks and reefs block ships and shots. Place up to ${3 - G.terrainPlaced[p]} more, or finish.`);
      acts.appendChild(btn('Rock', () => { UI.placeType = 'rock'; UI.ghost = null; refresh(); }, { cls: UI.placeType === 'rock' ? 'on' : '', act: 'rock' }));
      acts.appendChild(btn('Reef', () => { UI.placeType = 'reef'; UI.ghost = null; refresh(); }, { cls: UI.placeType === 'reef' ? 'on' : '', act: 'reef' }));
      acts.appendChild(btn('Random', randomSetupPiece, { act: 'random' }));
      acts.appendChild(btn('Done', terrainDone, { cls: 'go', act: 'done' }));
      return;
    case 'deploy': {
      const next = nextUnplaced(p);
      say(next ? `Tap your edge to line up ${next.name}. Ships start touching the edge, facing in.` : 'Fleet in line.');
      if (next) acts.appendChild(btn('Line up all', deployAuto, { act: 'autodeploy' }));
      if (G.players[p].ships.some(s => s.placed)) acts.appendChild(btn('Undo', deployUndo, { act: 'undo' }));
      if (!next) acts.appendChild(btn('Ready', deployConfirm, { cls: 'go', act: 'ready' }));
      return;
    }
    case 'play': break;
    default: return;
  }

  if (UI.mode === 'move') {
    say(movePrompt());
    const m = UI.move;
    acts.appendChild(btn('\u2212', () => changeClicks(-1), { act: 'less', disabled: m.clicks <= 1 }));
    acts.appendChild(btn('+', () => changeClicks(1), { act: 'more', disabled: m.clicks >= m.cap }));
    if (!m.lockHeading && m.locked) acts.appendChild(btn('Adjust', unlockAim, { act: 'adjust' }));
    acts.appendChild(btn('Sail', commitMove, { cls: 'go', act: 'sail' }));
    if (m.ship.stage !== 'click') acts.appendChild(btn('Cancel', () => { cancelMode(); refresh(); }, { act: 'cancel' }));
    return;
  }
  if (UI.mode === 'fire') {
    const F = UI.fire;
    if (F.stage === 'slot') say(F.source === 'island' ? 'Tap one of the island\'s six cannon slots. Shots go straight out along the slot.' : `Tap a cannon slot on ${F.ship.name}. Shots go straight out from the slot.`);
    else if (F.stage === 'dir') {
      say(F.locked ? `Aim set. Press Ready to fire, or drag the handle to change it.` : 'Drag the handle, or move the mouse and click, to aim the turret. The hull does not turn.');
    } else say(F.elev === 'lob'
      ? 'Tipped up: sails over nearby hulls and comes down about 38 cm out, a few degrees either way. Tap Fire when ready.'
      : 'Straight out: skips and skids into the first thing in line, a few degrees either way. Tap Fire when ready.');
    if (F.stage === 'dir') acts.appendChild(btn('Ready to fire', lockAim, { cls: 'go', act: 'aim' }));
    if (F.stage === 'power' && F.free) acts.appendChild(btn('Adjust aim', unlockAim, { act: 'adjust' }));
    if (F.stage === 'power') {
      acts.appendChild(btn('Straight out', () => setElev('flat'), { cls: F.elev === 'flat' ? 'on' : '', act: 'flat' }));
      acts.appendChild(btn('Tipped up', () => setElev('lob'), { cls: F.elev === 'lob' ? 'on' : '', act: 'lob' }));
      acts.appendChild(btn('Fire!', () => { if (armed()) releaseShot(); }, { cls: 'go fireBtn', act: 'fire' }));
    }
    if (F.ship.pending === 'shot2') acts.appendChild(btn('Skip shot', skipSecond, { act: 'skip' }));
    else acts.appendChild(btn('Cancel', () => { cancelMode(); refresh(); }, { act: 'cancel' }));
    return;
  }
  if (UI.mode === 'coin') {
    const c = COIN_DEFS[UI.coin];
    const where = UI.coin === 'boarding' ? 'Tap an enemy ship touching yours.' : UI.coin === 'repair' ? 'Tap one of your ships (or a dead enemy to capture it).' : 'Tap one of your ships.';
    say(`${c.name}: ${c.text} ${where}`);
    acts.appendChild(btn('Cancel', () => { cancelMode(); refresh(); }, { act: 'cancel' }));
    return;
  }

  if (UI.mode === 'evasive') {
    const pk = UI.evasive.pick;
    say(pk ? `Evasive: slide ${UI.evasive.ship.name} to ${pk === 'port' ? 'port' : 'starboard'}?` : `Evasive: slide ${UI.evasive.ship.name} one ship-width. Tap a side, or use the buttons.`);
    if (pk) acts.appendChild(btn('Slide', () => chooseEvasive(pk), { cls: 'go', act: 'slide' }));
    acts.appendChild(btn('Port', () => chooseEvasive('port'), { act: 'port' }));
    acts.appendChild(btn('Starboard', () => chooseEvasive('stbd'), { act: 'stbd' }));
    acts.appendChild(btn('Cancel', () => { cancelMode(); refresh(); }, { act: 'cancel' }));
    return;
  }
  if (UI.mode === 'revive') {
    say('Return from the Deep: tap one of your islands.');
    acts.appendChild(btn('Cancel', () => { cancelMode(); refresh(); }, { act: 'cancel' }));
    return;
  }

  const s = UI.sel;
  if (s && G.players[p].ships.includes(s)) {
    const list = shipActions(s);
    const status = `${s.name}: ${s.fit}/${s.maxFit} fittings${isDead(s) ? ', dead in the water' : ''}${s.braced ? ', braced' : ''}.`;
    say(list.length && !(list.length === 1 && list[0].id === 'scuttle' && s.acted) ? status + ' Pick an action.' : status + ' Done this turn.');
    for (const a of list) acts.appendChild(btn(a.label, () => doShipAction(a), { act: a.id, disabled: a.disabled, title: a.why || '' }));
    acts.appendChild(btn('Back', () => { UI.sel = null; refresh(); }, { act: 'back' }));
    return;
  }

  const waiting = G.players[p].ships.filter(x => !x.acted).length;
  const left = `${waiting} ship${waiting === 1 ? '' : 's'} to go. Ships you leave sail on one click.`;
  say(!waiting ? 'Every ship has gone. End the turn.' : coinWindowOpen(p) ? `Spend coins, or pick a ship. ${left}` : `Pick a ship. ${left}`);
  if (canDeclareVictory(p)) acts.appendChild(btn('Declare victory', declareVictory, { cls: 'gold', act: 'declare' }));
  if (reviveAllowed(p)) acts.appendChild(btn('Raise a sunk ship (2 coins)', startRevive, { act: 'revive' }));
  acts.appendChild(btn('End turn', endTurn, { cls: 'go', act: 'endturn' }));
}

// ═══ Menu, help, game over ════════════════════════════

function showMenu() {
  const m = $('menu');
  m.style.display = 'flex';
  const body = $('menuBody');
  body.innerHTML = '';
  const add = (label, fn, act) => body.appendChild(btn(label, fn, { act }));
  add('How to play', () => { hideMenu(); showHelp(); }, 'help');
  add(audioMuted ? 'Sound: off' : 'Sound: on', () => { toggleMute(); showMenu(); }, 'sound');
  add('Fit the table on screen', () => { camReset(); hideMenu(); }, 'fit');
  if (typeof view3dMenuItems === 'function') view3dMenuItems(add);
  if (!isOnline()) for (const p of [1, 2]) add(`Player ${p}: ${aiControlled[p] ? 'computer' : 'human'}`, () => { aiControlled[p] = !aiControlled[p]; showMenu(); refresh(); kickAI(); }, 'ai' + p);
  if (isOnline()) add('Copy game link', () => NET.copyLink(), 'copylink');
  add('Fullscreen', () => { toggleFullscreen(); hideMenu(); }, 'fullscreen');
  add(isOnline() ? 'Leave game' : 'Quit to title', quitToTitle, 'quit');
  add('Close', hideMenu, 'close');
}
function hideMenu() { $('menu').style.display = 'none'; }
function showHelp() { $('help').style.display = 'flex'; $('help').scrollTop = 0; }
function hideHelp() { $('help').style.display = 'none'; }

function showGameOver() {
  if (!G || $('gameOver').style.display === 'flex') return;
  cancelMode(); refresh();
  const s = scoreBreakdown();
  const name = p => (isOnline() && p === NET.seat ? 'You' : seatName(p));
  $('winnerText').textContent = G.winner ? `${name(G.winner)} ${isOnline() && G.winner === NET.seat ? 'win' : 'wins'}` : 'A draw';
  $('winnerText').style.color = G.winner ? colorOf(G.winner).dark : '';
  const rows = G.order.slice().sort((a, b) => s[b].total - s[a].total).map(p => `<tr><td style="color:${colorOf(p).dark};font-weight:700">${esc(seatName(p))}<br><small>${esc(FACTION_DEFS[G.factions[p]].name)}</small></td>
    <td>${s[p].islands}</td><td>${s[p].fittings}</td><td>${s[p].hulls}</td><td>${s[p].hoard}</td><td>${s[p].bonus}</td><td><b>${s[p].total}</b></td>
    <td>${G.stats[p].hits}/${G.stats[p].shots}</td></tr>`).join('');
  $('statsText').innerHTML = `<p>${esc(G.endReason)}</p>
    <table class="bookTable"><tr><th></th><th>Islands</th><th>Prize fittings</th><th>Prize hulls</th><th>Coins</th><th>Bonus</th><th>Total</th><th>Hits</th></tr>${rows}</table>
    <p class="small">${G.turn} turns played.</p>`;
  $('againBtn').textContent = isOnline() ? 'Back to lobby' : 'Play again';
  $('gameOver').style.display = 'flex';
  sfxVictory();
  if (typeof RSX !== 'undefined') RSX.gameOver();
}

function playAgain() {
  $('gameOver').style.display = 'none';
  if (isOnline()) { NET.leave(); showOnline(); } else showSetup();
}

// ═══ Local computer players ════════════════════════════

let aiRunning = false;
function kickAI() { setTimeout(aiMaybeAct, 300 / GAME_SPEED); }

/** Show the computer's aim on the table for a moment before it fires. */
async function aiShowAim(a) {
  const ship = shipById(a.ship);
  if (!ship) return;
  const F = { ship, source: a.source, island: a.island != null ? G.terrain[a.island] : null, slots: [], slotIdx: a.slot, h: a.h, stage: 'power', elev: a.elev };
  F.slot = a.source === 'ship' ? shipSlots(ship)[a.slot] : islandSlots(F.island)[a.slot] || null;
  UI.mode = 'fire'; UI.fire = F; UI.sel = ship;
  refresh();
  await sleep(AI_DELAY * 0.9);
  if (UI.fire === F) { UI.mode = null; UI.fire = null; }
}

async function aiMaybeAct() {
  if (!G || isOnline() || aiRunning || UI.busy || G.phase === 'over') return;
  if (!aiControlled[G.active]) return;
  aiRunning = true;
  try {
    await sleep(AI_DELAY);
    if (!G || !aiControlled[G.active] || isOnline()) return;
    const p = G.active;
    if (G.phase === 'islands') randomSetupPiece();
    else if (G.phase === 'terrain') {
      if (G.terrainPlaced[p] < 1 + Math.floor(Math.random() * 2)) { UI.placeType = Math.random() < 0.5 ? 'rock' : 'reef'; randomSetupPiece(); }
      else terrainDone();
    } else if (G.phase === 'deploy') {
      autoDeploy(p); refresh();
      await sleep(AI_DELAY);
      deployConfirm();
    } else if (G.phase === 'play') {
      let guard = 0;
      while (G && G.phase === 'play' && aiControlled[G.active] && G.active === p && guard++ < 80) {
        const a = aiNextAction(p);
        if (a.ship) { UI.sel = shipById(a.ship); camFocusShip(UI.sel); refresh(); await sleep(AI_DELAY * 0.5); }
        if (a.t === 'fire') await aiShowAim(a);
        const res = await perform(a);
        if (!res.ok) {
          console.warn('Computer move refused:', JSON.stringify(a), res.err);
          if (a.t === 'endTurn') break;
          await perform({ t: 'endTurn' });
          break;
        }
        UI.sel = null;
        if (a.t === 'endTurn' || a.t === 'declare') break;
        await sleep(AI_DELAY * 0.4);
      }
      if (G && G.phase === 'play' && G.active === p && aiControlled[p]) await perform({ t: 'endTurn' });
    }
  } catch (err) {
    console.error(err);
  } finally {
    aiRunning = false;
  }
  if (G && G.phase !== 'over' && aiControlled[G.active]) kickAI();
}

window.addEventListener('DOMContentLoaded', () => {
  showScreen('titleScreen');
  const t = $('helpCoins');
  if (t) t.insertAdjacentHTML('beforeend', COIN_ORDER.map(id => `<tr><td><img src="${COIN_DEFS[id].img}" alt=""></td><td><b>${esc(COIN_DEFS[id].name)}</b></td><td>${esc(COIN_DEFS[id].text)}</td></tr>`).join(''));
  if (typeof NET !== 'undefined') NET.boot();
});
