// Cannons & Coastlines, digital edition: rs.js
// The RingStack edition (ringstack.co/games/cannons-and-coastlines): one account
// for online play, room chat, friends and invites, leaderboards, achievements
// and saved progress. Everyone plays in one game list, as on OpenFront: signed
// in or not, any age. The server names guests (nobody knows a guest's age, so
// they type nothing others see), and RingStack's chat, which keeps adults' text
// from under-18s, needs an account.
//
// Off unless the page sets window.CC_RINGSTACK, which only the RingStack build
// (ringstack/build.mjs) does, so the game on cannonsandcoastlines.com is
// unchanged. Every SDK call is caught: RingStack never stops the game.

const RSX = {
  on: !!window.CC_RINGSTACK,
  rs: null, user: null,
  chatRoom: null, presenceKey: null, pendingJoin: null,
  unlocked: new Set(), progress: null, progressVer: null,

  async init() {
    if (!this.on) return;
    this.mountUI();
    if (!window.RingStack) { this.renderBar(); return; }
    try { this.rs = await RingStack.init({ game: 'cannons-and-coastlines' }); } catch (e) { this.rs = null; }
    if (!this.rs || this.rs.mode === 'offline') { this.rs = null; this.renderBar(); return; }
    this.user = this.rs.user;
    this.rs.on('user', u => this.onUser(u));
    // Accepting an invite (or a friend's Join button) while the game is open.
    this.rs.invites.on('accepted', e => { if (e && e.role === 'invitee') this.launch(e.joinData); });
    this.onUser(this.user);
    // An invite or Join button, or a reload of an online game (?game=CODE).
    const again = new URLSearchParams(location.search).get('game');
    this.launch((this.rs.launch && this.rs.launch.joinData) || (again ? { game: again } : null));
  },

  onUser(u) {
    this.user = u || null;
    this.unlocked.clear(); this.progress = null; this.progressVer = null;
    this.renderBar();
    if (this.user) this.loadProgress();
    // Signing out leaves a signed-in game. A guest who signs in keeps playing
    // their guest game as a guest until they leave it.
    const was = typeof NET !== 'undefined' && NET.code && !NET.asGuest;
    if (was) { NET.leave(); showScreen('onlineScreen'); }
    if (was || $('onlineScreen').style.display === 'flex') {
      if (this.pendingJoin && this.user) { const c = this.pendingJoin; this.pendingJoin = null; showOnline(true); NET.join(c); }
      else showOnline();
    }
  },

  /** Opened from an invite or a game link: { game: 'ABCDE' }. */
  launch(joinData) {
    const code = joinData && typeof joinData.game === 'string' ? joinData.game.toUpperCase() : '';
    if (!/^[A-Z0-9]{4,8}$/.test(code)) return;
    if (typeof NET !== 'undefined' && NET.code === code) return;
    showOnline(true);
    NET.join(code);
  },

  // ─── Sign-in ──────────────────────────────────────
  async signIn() {
    if (!this.rs) return;
    try { await this.rs.signIn(); } catch (e) { /* closed */ }
  },

  /** The line above the game list: who you're playing as, and what signing in adds. */
  gate() {
    const el = $('rsGuestNote');
    if (!el) return true;
    if (this.user) { el.hidden = true; return true; }
    el.hidden = false;
    el.innerHTML = `You're playing as a guest: you'll get a captain's name when you join.${this.rs
      ? ' <button class="actBtn go" id="rsGateSignIn">Sign in</button> to use your own name, chat with your table, invite friends and keep your wins.' : ''}`;
    const b = $('rsGateSignIn');
    if (b) b.onclick = () => this.signIn();
    return true;
  },

  /** What the game server needs to know who this is (a fresh signed token each time). */
  async hello(asGuest) {
    if (!this.on) return {};
    if (asGuest || !this.rs || !this.user) return { guest: true };
    const { token } = await this.rs.cosmetics.attest();
    const out = { rsToken: token };
    // `ringstack dev` hands out an unsigned token; a dev game server (DEV_TOKENS=1) takes our word.
    if (token === 'dev.unsigned.token') {
      let aud = 'adult', id = this.user.id;
      try { aud = localStorage.getItem('cc-dev-audience') || 'adult'; id = localStorage.getItem('cc-dev-id') || id; } catch (e) { /* private mode */ }
      out.dev = { id: 'dev_' + String(id).toLowerCase().replace(/[^a-z0-9_]/g, '_').slice(0, 30), name: this.user.displayName || this.user.username, audience: aud };
    }
    return out;
  },

  closeMessage(code) {
    if (code === 4401) return 'Your RingStack sign-in did not go through. Sign in again to play online.';
    return null;
  },

  // ─── Rooms: chat, presence, invites ──────────────
  room(R) {
    if (!this.rs || !this.user || !R || NET.asGuest) return; // guest games have no chat, presence or invites
    if (this.chatRoom !== R.code) {
      this.chatRoom = R.code;
      this.rs.chat.setRoom(R.code, { label: R.name }).catch(() => {});
    }
    const joinable = R.status === 'lobby' && R.seats.length < R.max;
    const status = R.status === 'lobby' ? `In the harbour · ${R.seats.length}/${R.max} crews`
      : R.status === 'play' ? `At sea · ${R.seats.length} crews` : 'Game over';
    const key = status + joinable;
    if (this.presenceKey === key) return;
    this.presenceKey = key;
    this.rs.presence.set({ status, joinable, joinData: { game: R.code } }).catch(() => {});
  },

  left() {
    if (!this.rs) return;
    if (this.chatRoom) { this.chatRoom = null; this.rs.chat.leaveRoom().catch(() => {}); }
    if (this.presenceKey) { this.presenceKey = null; this.rs.presence.clear().catch(() => {}); }
  },

  /** A link that opens this game on RingStack and seats the player at it. */
  link(code) {
    const data = btoa(JSON.stringify({ game: code })).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
    return `${(this.rs && this.rs.portal) || 'https://ringstack.co'}/games/cannons-and-coastlines?play=1&rs_join=${data}`;
  },

  async inviteDialog() {
    if (!this.rs || !this.user || !NET.code) return;
    const box = $('rsInviteBody');
    $('rsInvite').style.display = 'flex';
    box.innerHTML = '<p class="olEmpty">Loading your friends...</p>';
    let friends = [];
    try { friends = await this.rs.friends.list(); } catch (e) {
      box.innerHTML = `<p class="olEmpty">${esc(e.code === 'age_required' ? 'Add your date of birth in your RingStack account to use friends.' : 'Could not load your friends.')}</p>`;
      return;
    }
    if (!friends.length) { box.innerHTML = '<p class="olEmpty">No friends on RingStack yet. Add some from the friends panel, or copy the link and send it.</p>'; return; }
    friends.sort((a, b) => (b.presence?.online ? 1 : 0) - (a.presence?.online ? 1 : 0));
    box.innerHTML = `<div class="seatList">${friends.map(f => `
      <div class="seatRow"><span class="pDot" style="--pc:${f.presence?.online ? '#3c9a4a' : '#9a8f80'}"></span>
        <span class="seatName">${esc(f.displayName || f.username)}</span>
        <span class="seatFac">${f.presence?.online ? esc(f.presence.game ? 'Playing ' + f.presence.game.title : 'Online') : 'Offline'}</span>
        <button class="actBtn go" data-inv="${esc(f.id)}">Invite</button></div>`).join('')}</div>`;
    box.querySelectorAll('[data-inv]').forEach(b => b.onclick = async () => {
      b.disabled = true; b.textContent = '...';
      try {
        await this.rs.invites.send(b.dataset.inv, { message: `Join my game of Cannons & Coastlines (${NET.code})`, joinData: { game: NET.code } });
        b.textContent = 'Sent';
      } catch (e) { b.disabled = false; b.textContent = 'Retry'; logMsg(e.message || 'Could not send the invite.'); }
    });
  },

  // ─── Achievements, leaderboards, progress ────────
  /** The seat this player is playing: online, or against the computer. Not two-on-one-screen. */
  mySeat() {
    if (!G) return null;
    if (isOnline()) return NET.seat != null && G.order.includes(NET.seat) ? NET.seat : null;
    const humans = G.order.filter(p => !aiControlled[p]);
    return humans.length === 1 ? humans[0] : null;
  },

  unlock(key) {
    if (!this.rs || !this.user || this.unlocked.has(key)) return;
    this.unlocked.add(key);
    this.rs.unlockAchievement(key).catch(() => this.unlocked.delete(key));
  },

  /** After every batch of moves (local or from the server). */
  events(events) {
    if (!this.rs || !this.user || !G) return;
    const me = this.mySeat();
    if (!me) return;
    if (events.some(e => e.e === 'flag' && e.p === me)) this.unlock('first_flag');
    const sunk = (G.stats && G.stats[me] && G.stats[me].sunk) || 0;
    if (sunk >= 1) this.unlock('first_sink');
    if (sunk >= 3) this.unlock('three_sunk');
  },

  gameOver() {
    if (!this.rs || !this.user || !G || G.phase !== 'over') return;
    const me = this.mySeat();
    if (!me) return;
    // Once per game: a reconnect to a finished online game shows it again.
    const once = isOnline() ? 'cc-rs-done-' + NET.code : null;
    if (once) { try { if (sessionStorage.getItem(once)) return; sessionStorage.setItem(once, '1'); } catch (e) { /* private mode */ } }
    else { if (G.rsDone) return; G.rsDone = true; }
    const s = scoreBreakdown()[me];
    const won = G.winner === me;
    const vsHuman = isOnline() && G.order.some(p => p !== me && !G.players[p].ai);
    const sunk = (G.stats[me] && G.stats[me].sunk) || 0;
    this.rs.submitStats({ games: 1, wins: won ? 1 : 0, ships_sunk: sunk, top_score: s.total }).catch(() => {});
    this.unlock('first_voyage');
    if (!won) return;
    this.unlock('first_win');
    if (vsHuman) this.unlock('online_win');
    if (s.total >= VICTORY_POINTS) this.unlock('sixty_points'); // was 60 before rules v0.8; the key stays so unlocks carry over
    this.recordWin(G.factions[me]);
  },

  async loadProgress() {
    try {
      const r = await this.rs.data.get('progress');
      this.progress = (r && r.value) || { won: [] };
      this.progressVer = r ? r.version : null;
    } catch (e) { this.progress = { won: [] }; this.progressVer = null; }
  },

  /** Fleets won with, saved to the account (merged if another device wrote first). */
  async recordWin(fid) {
    if (!this.progress) await this.loadProgress();
    for (let tries = 0; tries < 3; tries++) {
      const won = [...new Set([...(this.progress.won || []), fid])].filter(f => FACTION_DEFS[f]);
      try {
        const r = await this.rs.data.set('progress', { ...this.progress, won }, { ifVersion: this.progressVer ?? undefined, meta: { fleetsWon: won.length } });
        this.progress = { ...this.progress, won }; this.progressVer = r && r.version != null ? r.version : this.progressVer;
        break;
      } catch (e) {
        if (e.code !== 'conflict') break;
        await this.loadProgress();
      }
    }
    const n = new Set(this.progress.won || []).size;
    if (n >= 3) this.unlock('three_fleets');
    if (FACTION_ORDER.every(f => (this.progress.won || []).includes(f))) this.unlock('every_fleet');
  },

  async showBoards(key = 'wins') {
    $('rsBoards').style.display = 'flex';
    const tabs = [['wins', 'Wins'], ['top_score', 'Best score'], ['ships_sunk', 'Ships sunk']];
    const body = $('rsBoardsBody');
    body.innerHTML = `<div class="rsTabs">${tabs.map(([k, l]) => `<button class="optBtn${k === key ? ' on' : ''}" data-board="${k}">${l}</button>`).join('')}</div><p class="olEmpty">Loading...</p>`;
    body.querySelectorAll('[data-board]').forEach(b => b.onclick = () => this.showBoards(b.dataset.board));
    let r;
    try { r = await this.rs.getLeaderboard(key, { limit: 10 }); } catch (e) { body.querySelector('.olEmpty').textContent = 'Could not load the leaderboard.'; return; }
    const rows = (r.entries || []).map(e => `<tr${this.user && e.user.id === this.user.id ? ' class="me"' : ''}><td>${e.rank}</td><td>${esc(e.user.displayName || e.user.username)}</td><td><b>${e.value}</b></td></tr>`).join('');
    body.querySelector('.olEmpty').outerHTML = rows
      ? `<table class="bookTable"><tr><th>#</th><th>Captain</th><th>${esc(tabs.find(t => t[0] === key)[1])}</th></tr>${rows}</table>
         ${r.me && !(r.entries || []).some(e => this.user && e.user.id === this.user.id) ? `<p class="olEmpty">You: #${r.me.rank} with ${r.me.value}.</p>` : ''}`
      : '<p class="olEmpty">Nobody on the board yet. Finish a game against the computer or online to get on it.</p>';
  },

  // ─── UI ───────────────────────────────────────────
  mountUI() {
    document.documentElement.classList.add('rs-edition');
    // The site's back link means nothing inside RingStack.
    const back = document.querySelector('#titleScreen .backLink');
    if (back) { back.href = 'https://cannonsandcoastlines.com/'; back.target = '_blank'; back.rel = 'noopener'; back.textContent = 'The tabletop game: cannonsandcoastlines.com'; }
    const btns = document.querySelector('#titleScreen .titleBtns');
    btns.insertAdjacentHTML('beforeend', '<button class="minor" id="rsBoardsBtn">Leaderboards</button>');
    $('rsBoardsBtn').onclick = () => this.showBoards();
    btns.insertAdjacentHTML('afterend', '<div id="rsBar"></div>');
    $('app').insertAdjacentHTML('beforeend', `
      <div id="rsInvite" class="overlay" onclick="if (event.target === this) this.style.display='none'">
        <div class="box"><h2>Invite a friend</h2><div id="rsInviteBody"></div>
          <div class="setupBtns"><button onclick="$('rsInvite').style.display='none'">Close</button></div></div>
      </div>
      <div id="rsBoards" class="overlay" onclick="if (event.target === this) this.style.display='none'">
        <div class="box"><h2>Leaderboards</h2><div id="rsBoardsBody"></div>
          <div class="setupBtns"><button onclick="$('rsBoards').style.display='none'">Close</button></div></div>
      </div>`);
    $('onlineMsg').insertAdjacentHTML('afterend', '<p id="rsGuestNote" class="callout" hidden></p>');
    // Names come from the RingStack account (or the server, for guests), and so do game names.
    for (const id of ['olName', 'olGameName']) { const l = $(id) && $(id).closest('label'); if (l) l.hidden = true; }
  },

  renderBar() {
    const el = $('rsBar');
    if (!el) return;
    if (!this.rs) { el.innerHTML = ''; return; }
    if (this.user) {
      el.innerHTML = `<span>Signed in as <b>${esc(this.user.displayName || this.user.username)}</b></span>`;
    } else {
      el.innerHTML = '<span>Sign in to play online and keep your wins and achievements.</span> <button class="minor" id="rsSignIn">Sign in</button>';
      $('rsSignIn').onclick = () => this.signIn();
    }
    if ($('rsBoardsBtn')) $('rsBoardsBtn').hidden = false;
  },
};

window.addEventListener('DOMContentLoaded', () => { RSX.init(); });
