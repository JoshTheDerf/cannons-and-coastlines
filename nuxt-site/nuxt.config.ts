import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import tailwindcss from '@tailwindcss/vite'

// The web game's rules files are plain scripts that share globals. The home
// page's little game (app/lib/heroGame.ts) runs the same files, joined into
// one module here, so it can't drift from the web game. game-server does the
// same for the online server. Types: app/lib/cnc-engine.d.ts.
const ENGINE_ID = 'virtual:cnc-engine'
const ENGINE_FILES = ['constants.js', 'geometry.js', 'state.js', 'rules.js', 'brain.js']
  .map(f => fileURLToPath(new URL(`./public/game/${f}`, import.meta.url)))
const ENGINE_EXPORTS = ['CLICK_LEN', 'TERRAIN_DEFS', 'FACTION_DEFS', 'newGame', 'beginTurn', 'act', 'isDead', 'pivotFor', 'pivotPose', 'planMove', 'fittingLayout',
  'shipSlots', 'slotWorld', 'aimedShot', 'traceShot', 'shotPath', 'pathAt', 'angleDiff', 'headingTo', 'poseGap', 'aiBestShot', 'aiShipTurn', 'aiSailOn']

export default defineNuxtConfig({
  modules: ['@nuxt/fonts', '@nuxt/content'],
  css: ['~/assets/css/main.css'],
  devtools: { enabled: true },
  runtimeConfig: {
    public: {
      // The canonical address, for links crawlers read (og:url, og:image,
      // canonical), whichever host served the page. NUXT_PUBLIC_SITE_URL
      // overrides it.
      siteUrl: 'https://cannonsandcoastlines.com'
    }
  },
  ssr: true,
  app: {
    head: {
      titleTemplate: '%s | Cannons & Coastlines',
      htmlAttrs: { lang: 'en' },
      link: [
        { rel: 'icon', type: 'image/png', href: '/assets/images/logo.png' },
        { rel: 'apple-touch-icon', href: '/assets/images/logo.png' }
      ],
      meta: [
        { name: 'viewport', content: 'width=device-width, initial-scale=1.0, viewport-fit=cover' }
      ]
    }
  },
  fonts: {
    families: [
      { name: 'Pirata One', provider: 'google', weights: [400] },
      { name: 'Crimson Text', provider: 'google', weights: [400, 700], styles: ['normal', 'italic'] }
    ]
  },
  compatibilityDate: '2026-05-04',
  vite: {
    plugins: [tailwindcss(), {
      name: 'cnc-engine',
      resolveId: (id: string) => (id === ENGINE_ID ? `\0${ENGINE_ID}` : undefined),
      load(id: string) {
        if (id !== `\0${ENGINE_ID}`) return
        for (const f of ENGINE_FILES) this.addWatchFile(f)
        return `${ENGINE_FILES.map(f => readFileSync(f, 'utf8')).join('\n')}\nexport const engine = { get G() { return G }, ${ENGINE_EXPORTS.join(', ')} }\n`
      }
    }, {
      // shared/ sits outside the Vite root (app/), so edits to its data files
      // are not reliably watched in dev and the old JSON keeps being served.
      // Watch it explicitly; the file itself is ordinary source.
      name: 'cnc-watch-shared-data',
      apply: 'serve',
      configureServer(server) {
        server.watcher.add(fileURLToPath(new URL('./shared/data', import.meta.url)))
      }
    }]
  },
  nitro: {
    // Cloudflare Workers with Static Assets. Emits .output/server/index.mjs
    // (the Worker) and .output/public/ (everything served as a static asset).
    preset: 'cloudflare_module'
  },
  routeRules: {
    // Framable in an <iframe> on thederf.com, whose pages are served with
    // Cross-Origin-Embedder-Policy: credentialless (the uapp editor needs
    // SharedArrayBuffer, so that origin is cross-origin isolated). Two checks
    // apply to a frame inside such a page, and this site is on another origin,
    // so it needs both headers:
    //   COEP - inherited by every nested document; a frame without it is
    //          blocked ("CoepFrameResourceNeedsCoepHeader").
    //   CORP - COEP defaults Cross-Origin-Resource-Policy to same-origin, so a
    //          cross-origin frame is otherwise still refused as
    //          "CorpNotSameOriginAfterDefaultedToSameOriginByCoep".
    // Set here rather than in a `_headers` file because this site is SSR: the
    // HTML comes from the Worker and never goes through static-asset headers.
    // Cost: this becomes a credentialless context, so ITS cross-origin no-cors
    // subresources load without credentials. Google Fonts (the only such
    // dependency) is unaffected.
    '/**': {
      headers: {
        'Cross-Origin-Embedder-Policy': 'credentialless',
        'Cross-Origin-Resource-Policy': 'cross-origin'
      }
    },
    // COEP cuts both ways: a page that sends it may only frame documents
    // that also send it, and YouTube, Instagram, Google Forms and Kit do
    // not, so on any such page every embed fails with "refused to connect".
    // These pages carry third-party embeds, so they opt back out. They can
    // no longer be framed by a COEP page like thederf.com; everything else
    // on the site still can.
    '/': { headers: { 'Cross-Origin-Embedder-Policy': 'unsafe-none' } },
    '/playtests': { headers: { 'Cross-Origin-Embedder-Policy': 'unsafe-none' } },
    '/starter-pack': { headers: { 'Cross-Origin-Embedder-Policy': 'unsafe-none' } },
    // The base set's print list is part of /print-guide now. The Kit welcome
    // email, old zips and PDFs link here; Nitro keeps the query string (an
    // ?order= key), and the browser keeps the #fragment.
    '/print-list/base-set': { redirect: { to: '/print-guide', statusCode: 301 } }
  },
  content: {
    // On Cloudflare Workers @nuxt/content needs a SQL backend. Bind a D1
    // database as `DB` in wrangler.jsonc; locally Nitro falls back to
    // better-sqlite3 so dev still works.
    database: {
      type: 'd1',
      bindingName: 'DB'
    }
  }
})
