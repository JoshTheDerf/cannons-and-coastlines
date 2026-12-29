<script setup lang="ts">
import type { ShopProductCard } from '~/composables/useShop'

// One product on the shop index: a ship held in its card. Both ways to buy
// are priced on the tile, so a visitor can compare without opening every page.
const props = defineProps<{
  product: ShopProductCard
  kitLabel: string | null
  filesLabel: string | null
  /** One line, e.g. "3 frigates · 4 fittings · Move 3". */
  stats?: string
}>()

const to = computed(() => `/shop/${props.product.handle}`)
const picture = computed(() => props.product.kind === 'download' ? '/assets/images/site/knoll-queens-fleet.webp?v=4' : `/assets/images/site/obl-${props.product.handle}.webp?v=4`)
</script>

<template>
  <article class="tile" :class="{ wide: product.kind === 'download' }">
    <NuxtLink :to="to" class="k-frame" tabindex="-1"><img :src="picture" :alt="product.featuredImage.altText" loading="lazy" width="820" height="656"></NuxtLink>
    <h3><NuxtLink :to="to">{{ product.title }}</NuxtLink></h3>
    <p v-if="stats" class="soft">{{ stats }}</p>
    <p>{{ product.tagline }}</p>
    <div class="buy">
      <p v-if="filesLabel"><span class="k-coin" :class="{ word: filesLabel.length > 5 }">{{ filesLabel.length > 5 ? 'Soon' : filesLabel }}</span></p>
      <FilesButtons v-if="product.group === 'addon'" :fleet="product.handle" buy-now small />
      <KitBtn v-else tile small :to="product.setId ? '/print-guide' : to">Get the STLs</KitBtn>
    </div>
    <p v-if="kitLabel" class="soft small">Printed kit: {{ kitLabel === 'Coming soon' ? 'coming soon' : kitLabel }}</p>
  </article>
</template>

<style scoped>
.tile { display: flex; flex-direction: column; gap: .5rem; }
.k-frame { background-color: var(--cloth-deep); } .k-frame img { height: auto; aspect-ratio: 6 / 5; object-fit: contain; padding: .4rem .6rem; }
.wide .k-frame img { padding: 1.2rem; }
h3 { margin-top: .5rem; font-size: 2.3rem; }
.buy { display: flex; align-items: center; gap: .6rem 1.1rem; margin-top: auto; padding-top: .7rem; } .buy .k-coin { width: 3.7rem; font: 400 1.45rem var(--font-display); }
</style>
