// Who is on the other end of a socket, for games played on RingStack.
//
// The RingStack edition sends (await rs.cosmetics.attest()).token, an Ed25519-signed JWT valid
// for ten minutes. We check it against RingStack's public keys (no call to RingStack per player)
// and take the player's id, name and age audience from it. The same check SandVox uses.
export const GAME = 'cannons-and-coastlines';

let keys = null;

async function key(jwksUrl, kid) {
  const fresh = keys && keys.url === jwksUrl && Date.now() - keys.at < 3600_000;
  if (!fresh || !keys.byKid.has(kid)) {
    // Refetch at most every 30 s for unknown key ids (a rotated key), otherwise hourly.
    if (fresh && Date.now() - keys.at < 30_000) return null;
    const r = await fetch(jwksUrl, { cf: { cacheTtl: 300 } }).catch(() => null);
    if (!r || !r.ok) return keys?.byKid.get(kid) ?? null;
    const set = await r.json();
    const byKid = new Map();
    for (const k of set.keys || []) {
      if (k.kty !== 'OKP' || k.crv !== 'Ed25519' || typeof k.x !== 'string') continue;
      byKid.set(k.kid, await crypto.subtle.importKey('jwk', { kty: 'OKP', crv: 'Ed25519', x: k.x }, { name: 'Ed25519' }, false, ['verify']));
    }
    keys = { url: jwksUrl, at: Date.now(), byKid };
  }
  return keys.byKid.get(kid) ?? null;
}

const b64 = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
const json = s => JSON.parse(new TextDecoder().decode(b64(s)));
const clean = (v, max) => (typeof v === 'string' ? v.replace(/[\u0000-\u001f\u007f]/g, '').replace(/\s+/g, ' ').trim().slice(0, max) : '');

/**
 * The player a token speaks for ({ id, name, audience }), or null if it doesn't check out.
 * audience is 'adult', 'minor', or null when the player hasn't given a date of birth.
 */
export async function verifyPlayer(token, issuer) {
  if (typeof token !== 'string' || token.length > 4096) return null;
  const parts = token.split('.');
  if (parts.length !== 3) return null;
  try {
    const head = json(parts[0]);
    if (head.alg !== 'EdDSA' || typeof head.kid !== 'string') return null;
    const k = await key(`${issuer}/api/v1/jwks.json`, head.kid);
    if (!k) return null;
    const ok = await crypto.subtle.verify('Ed25519', k, b64(parts[2]), new TextEncoder().encode(`${parts[0]}.${parts[1]}`));
    if (!ok) return null;
    const p = json(parts[1]);
    if (p.iss !== issuer || p.aud !== GAME || typeof p.exp !== 'number' || p.exp < Date.now() / 1000) return null;
    if (typeof p.sub !== 'string' || !p.sub) return null;
    return {
      id: p.sub,
      name: clean(p.displayName, 20) || clean(p.name, 20) || 'Captain',
      audience: p.audience === 'adult' || p.audience === 'minor' ? p.audience : null,
    };
  } catch (e) { return null; }
}

/**
 * Local testing only (DEV_TOKENS=1): `ringstack dev` hands out the unsigned token
 * "dev.unsigned.token", so the client says who it is in `dev`. Never on in production.
 */
export function devPlayer(token, dev) {
  if (token !== 'dev.unsigned.token' || !dev || typeof dev !== 'object') return null;
  const id = clean(dev.id, 40);
  if (!/^dev_[a-z0-9_]{1,36}$/.test(id)) return null;
  return { id, name: clean(dev.name, 20) || id, audience: dev.audience === 'minor' ? 'minor' : dev.audience === 'none' ? null : 'adult' };
}

/** The RingStack player behind a request or hello message, or null. */
export async function ringstackPlayer(env, token, dev) {
  if (env.DEV_TOKENS === '1') { const d = devPlayer(token, dev); if (d) return d; }
  return verifyPlayer(token, env.RINGSTACK_ORIGIN || 'https://ringstack.co');
}
