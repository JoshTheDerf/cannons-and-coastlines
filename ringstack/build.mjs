// Builds the RingStack edition into dist/ (ringstack.json "build"; `ringstack publish` runs it).
//
// One game, two homes: the source is nuxt-site/public/game, which the site serves at
// cannonsandcoastlines.com/game/. RingStack serves the game at the root of its own Worker, so
// this copies the game plus the site assets it loads (coin images, ship and part meshes), and
// loads the RingStack SDK and rs-config.js, which switches rs.js on.
import { cpSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, '..');
const game = join(root, 'nuxt-site/public/game');
const out = join(here, 'dist');

// No hidden files: RingStack refuses them.
const visible = src => !src.split(/[\\/]/).pop().startsWith('.');

rmSync(out, { recursive: true, force: true });
mkdirSync(out, { recursive: true });
cpSync(game, out, { recursive: true, filter: visible });

// constants.js: ../assets/images/coins/<coin>.webp (the site root, relative to /game/).
mkdirSync(join(out, 'assets/images/coins'), { recursive: true });
for (const f of readdirSync(join(root, 'assets/images/coins'))) {
  if (f.endsWith('.webp')) cpSync(join(root, 'assets/images/coins', f), join(out, 'assets/images/coins', f));
}
// game3d.js: /assets/previews/{hulls,parts}/*.glb, and the lighter game/ set on most devices.
cpSync(join(root, 'assets/previews'), join(out, 'assets/previews'), { recursive: true, filter: visible });

writeFileSync(join(out, 'rs-config.js'), `// Written by ringstack/build.mjs: this copy of the game is the RingStack edition.
window.CC_RINGSTACK = true;
// The multiplayer server (game-server/) the site's game uses too.
window.CC_API = ${JSON.stringify(process.env.CC_API || 'https://cannonsandcoastlines.com/game/api')};
`);

const indexPath = join(out, 'index.html');
let html = readFileSync(indexPath, 'utf8');
const first = '<script defer src="game3d.js"></script>';
if (!html.includes(first)) throw new Error(`index.html no longer has ${first}; update ringstack/build.mjs`);
html = html.replace(first, `<script src="https://ringstack.co/sdk/ringstack.js"></script>\n<script src="rs-config.js"></script>\n${first}`);
writeFileSync(indexPath, html);

let files = 0, bytes = 0;
const walk = d => { for (const e of readdirSync(d, { withFileTypes: true })) { const p = join(d, e.name); if (e.isDirectory()) walk(p); else { files++; bytes += readFileSync(p).length; } } };
walk(out);
console.log(`dist/: ${files} files, ${(bytes / 1048576).toFixed(1)} MB`);
