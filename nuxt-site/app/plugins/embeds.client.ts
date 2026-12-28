// YouTube, Instagram and Google Forms only load in a page served without Cross-Origin-Embedder-Policy (see routeRules in
// nuxt.config.ts). Following a link keeps the headers of the first page you opened, so going from any other page to one
// with embeds has to be a full page load.
const EMBEDS = ['/', '/playtests', '/starter-pack']
const bare = (p: string) => p.replace(/(.)\/$/, '$1')

export default defineNuxtPlugin(() => {
  if (EMBEDS.includes(bare(window.location.pathname))) return
  useRouter().beforeEach((to, from) => {
    if (to.path === from.path || !EMBEDS.includes(bare(to.path))) return
    window.location.assign(to.fullPath)
    return false
  })
})
