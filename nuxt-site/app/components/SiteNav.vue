<script setup lang="ts">
defineProps<{
  data: {
    brand: { name: string }
    nav: Array<{ label: string, to: string, external?: boolean }>
    cta: { label: string, to: string }
  }
}>()

const open = ref(false)
const { cart } = useShop()
const files = useFilesCart()
const cartCount = computed(() => files.ids.value.length + (cart.value?.totalQuantity ?? 0))
const route = useRoute()
watch(() => route.fullPath, () => { open.value = false })
</script>

<!-- The menu is a card of pieces nobody has pressed out yet -->
<template>
  <header class="nav" @keydown.esc="open = false">
    <div class="k-strip">
      <NuxtLink to="/" class="k-tile logo" :aria-label="`${data.brand.name}, home`"><img src="/assets/images/site/logo.webp" alt="" width="88" height="88"></NuxtLink>
      <nav id="menu" :class="{ open }" aria-label="Site">
        <NuxtLink v-for="link in data.nav" :key="link.label" :to="link.to" :external="link.external" class="k-tile" @click="open = false">{{ link.label }}</NuxtLink>
      </nav>
      <NuxtLink :to="data.cta.to" class="k-tile is-on cta"><span class="long">{{ data.cta.label }}</span><span class="short" aria-hidden="true">Free files</span></NuxtLink>
      <button type="button" class="k-tile cart" :aria-label="cartCount ? `Open cart (${cartCount})` : 'Open cart'" @click="files.open.value = true">
        Cart<span v-if="cartCount" class="k-coin">{{ cartCount }}</span>
      </button>
      <button type="button" class="k-tile menu" aria-controls="menu" :aria-expanded="open" @click="open = !open">{{ open ? 'Close' : 'Menu' }}</button>
    </div>
  </header>
</template>

<style scoped>
.nav { position: sticky; top: .6rem; z-index: 40; width: min(78rem, 100% - 1.4rem); margin: .7rem auto 0; }
.nav .k-strip { width: 100%; flex-wrap: nowrap; }
nav { display: flex; gap: 7px; flex: 1 1 auto; } nav::before { display: none; }
nav .k-tile { position: relative; flex: 1 1 auto; }
nav .k-tile::before { content: ""; position: absolute; left: 24%; width: 6px; top: -6px; height: calc(100% + 12px); background: var(--white); z-index: -1; }
.logo { flex: 0 0 auto; padding: 0 .5rem; } .logo img { width: 2.4rem; height: 2.4rem; }
.cart { flex: 0 0 auto; } .cart .k-coin { width: 1.7rem; font-size: 1rem; }
.cta { flex: 0 1 auto; } .menu, .short { display: none; }
@media (max-width: 62rem) {
  .nav .k-strip { flex-wrap: wrap; }
  .menu { display: inline-flex; flex: 0 0 auto; }
  .cta { flex: 1 1 4.5rem; padding-inline: .3rem; } /* a small basis, so a wider fallback font can't push Menu onto a second line */
  nav { display: none; order: 9; flex: 1 0 100%; }
  nav.open { display: grid; grid-template-columns: 1fr 1fr; }
  nav.open .k-tile:last-child:nth-child(odd) { grid-column: 1 / -1; }
}
@media (max-width: 26rem) {
  .k-tile { padding-inline: .75rem; } .logo { padding-inline: .3rem; }
  .cart .k-coin { position: absolute; top: -.6rem; right: -.5rem; }
  .long { display: none; } .short { display: inline; }
}
@media (max-width: 21rem) { .cta, .cart, .menu { padding-inline: .3rem; font-size: 1rem; white-space: nowrap; } .cta { flex-basis: 3.5rem; } .logo img { width: 2rem; height: 2rem; } }
</style>
