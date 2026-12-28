// The still pictures the home page shows before its little game loads: the
// game's own opening view, on nothing. Run it when the pieces, the light or
// LAYOUTS in nuxt-site/app/lib/heroGame.ts change.
//
//   cd nuxt-site && npm run dev            # in another terminal
//   node scripts/site/hero_poster.mjs PLAYWRIGHT_FOLDER [http://localhost:3000/]
//
// It needs playwright-core (from PLAYWRIGHT_FOLDER), a real GPU and ImageMagick.
import { createRequire } from 'node:module'
import { execFileSync } from 'node:child_process'
import { writeFileSync, rmSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

const [,, pw, url = 'http://localhost:3000/'] = process.argv
const { chromium } = createRequire(`${pw}/`)('playwright-core')
const out = fileURLToPath(new URL('../../assets/images/site/', import.meta.url))
const b = await chromium.launch({ channel: 'chromium', args: ['--use-angle=vulkan', '--enable-features=Vulkan', '--enable-gpu', '--ignore-gpu-blocklist'] })
for (const [name, width, w, h] of [['hero-wide', 1440, 1500, 1000], ['hero-tall', 390, 900, 1000]]) {
  const p = await b.newPage({ viewport: { width, height: 900 } })
  await p.goto(url, { waitUntil: 'load' })
  await p.waitForFunction(() => window.heroGame, null, { timeout: 60000 })
  // Drawn at twice the size and shrunk, for smooth edges.
  const png = await p.evaluate(([w, h]) => window.heroGame.picture(w * 2, h * 2), [w, h])
  const tmp = `${out}${name}.png`
  writeFileSync(tmp, Buffer.from(png.split(',')[1], 'base64'))
  execFileSync('magick', [tmp, '-resize', `${w}x${h}`, '-quality', '82', '-define', 'webp:alpha-quality=80', `${out}${name}.webp`])
  rmSync(tmp)
  await p.close()
}
await b.close()
