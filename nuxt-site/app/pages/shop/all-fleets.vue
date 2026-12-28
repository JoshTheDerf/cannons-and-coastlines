<script setup lang="ts">
// /shop/all-fleets: every fleet's STL files in one checkout. It's the
// all-fleets bundle in server/data/sets.json, which isn't a product of its
// own: buying it is one order with every paid set in it, at the per-set
// prices, and an order like that gets the bundle zip (one folder per fleet,
// one print list) on its order page. The free base set comes with it.
import manifest from '~~/server/data/sets.json'
import { FLEETS, fleetPage, statLine } from '#shared/utils/fleets'
import { printListPath } from '~/composables/usePrintList'

const BUNDLE_ID = 'all-fleets'
const bundle = (manifest as { bundles: { id: string, includes: { set: string }[] }[] }).bundles.find(b => b.id === BUNDLE_ID)!

const { data: setsData } = await useFleetSets()
const inBundle = computed(() => (setsData.value?.all ?? []).filter(s => bundle.includes.some(i => i.set === s.id)))
const paid = computed(() => inBundle.value.filter(s => s.paid))
const buyable = computed(() => paid.value.filter(s => s.purchasable))
// The one-zip download needs every paid set in the order, so it's only
// promised while all of them are on sale.
const complete = computed(() => buyable.value.length > 0 && buyable.value.length === paid.value.length)
const total = computed(() => buyable.value.reduce((n, s) => n + (s.priceUsd ?? 0), 0))
const earlyBird = computed(() => buyable.value.some(s => s.earlyBird))
const each = computed(() => {
  const prices = [...new Set(buyable.value.map(s => s.priceUsd))]
  return prices.length === 1 ? formatPrice(prices[0]!) : null
})

const fleets = computed(() => FLEETS.filter(f => bundle.includes.some(i => i.set === f.set)))
const addons = computed(() => fleets.value.filter(f => f.group === 'addon'))
const setOf = (setId: string) => inBundle.value.find(s => s.id === setId) ?? null
const priceLabel = (setId: string) => {
  const s = setOf(setId)
  if (!s) return ''
  return !s.paid ? 'Free' : s.purchasable ? formatPrice(s.priceUsd) : 'Coming soon'
}

const words = (n: number) => ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine'][n] ?? String(n)

useProductSeo({
  path: '/shop/all-fleets',
  social: BUNDLE_ID,
  title: 'Every Fleet: the complete set',
  description: `All ${words(fleets.value.length)} Cannons & Coastlines fleets as STL files: the ${words(addons.value.length)} add-on fleets and the free base game.`
    + (buyable.value.length ? ` ${formatPrice(total.value)}${earlyBird.value ? ' at the early-bird price' : ''}.` : ''),
  imageAlt: 'A ship from each of the seven fleets',
  offer: buyable.value.length ? { price: total.value, available: true } : null,
  sku: BUNDLE_ID
})

// ── Buying: the same checkout as the cart, with every paid set ──────────
const filesCart = useFilesCart()
const allInCart = computed(() => buyable.value.length > 0 && buyable.value.every(s => filesCart.has(s.id)))
const owned = computed(() => buyable.value.filter(s => filesCart.owned.value.includes(s.id)))
function addAll() {
  filesCart.addMany(buyable.value.map(s => s.id))
  filesCart.open.value = true
}
const buying = ref(false)
const error = ref('')
async function buyAll() {
  buying.value = true
  error.value = ''
  try {
    await filesCart.checkout(buyable.value.map(s => s.id), '/shop/all-fleets')
  } catch (e) {
    error.value = checkoutError(e)
    buying.value = false
  }
}
</script>

<template>
  <div class="wrap every">
    <p class="crumb"><NuxtLink to="/shop">Shop</NuxtLink> / Every Fleet</p>

    <div class="top">
      <div class="box">
        <h1>Every Fleet</h1>
        <p class="lead">
          The {{ words(addons.length) }} add-on fleets and the free base game, so you can seat
          {{ words(fleets.length) }} people and nobody has to share.
        </p>

        <div v-if="buyable.length" class="sheet stack">
          <div class="price"><span class="k-coin">{{ formatPrice(total) }}</span><span v-if="earlyBird" class="k-slip">Early-bird price</span></div>
          <p v-if="each">{{ each }} for each add-on fleet, and the base set is free.</p>
          <div class="row">
            <KitBtn :loading="buying" @click="buyAll">Buy {{ complete ? 'every fleet' : `all ${words(buyable.length)}` }}</KitBtn>
            <KitBtn tile @click="allInCart ? (filesCart.open.value = true) : addAll()">{{ allInCart ? 'All in your cart' : 'Add them all to cart' }}</KitBtn>
          </div>
          <p v-if="error" role="alert">{{ error }}</p>
          <p v-if="owned.length">
            You've bought {{ owned.map(s => s.title).join(', ') }} on this device before. To skip
            {{ owned.length === 1 ? 'it' : 'them' }}, add the others from their own pages.
          </p>
          <p>
            <template v-if="complete">You get every fleet in one zip, with one print list. </template>Print as many as you like for your own table (<NuxtLink to="/terms#paid-models-add-on-fleets">license</NuxtLink>). You get the new version free when a model changes.
          </p>
          <p class="small soft">
            Lost your download link? Email <a href="mailto:josh@thederf.com">josh@thederf.com</a> from the address you paid with.
          </p>
        </div>
        <p v-else class="sheet">
          The add-on fleets aren't on sale yet. Join <NuxtLink to="/#files">the mailing list</NuxtLink> and we'll email you when they are.
        </p>
        <div class="row links">
          <NuxtLink :to="printListPath(BUNDLE_ID)">Print list</NuxtLink>
          <NuxtLink to="/print-guide">Print guide</NuxtLink>
        </div>
      </div>

      <ul class="ships" aria-label="The fleets in the set">
        <li v-for="(f, i) in fleets" :key="f.id">
          <NuxtLink :to="fleetPage(f)"><img :src="`/assets/images/site/${i % 2 ? 'obr' : 'obl'}-${f.id}.webp`" alt="" width="820" height="656">{{ f.name }}</NuxtLink>
        </li>
      </ul>
    </div>

    <section class="sec">
      <h2>What's in the set</h2>
      <ul class="sheet list">
        <li v-for="f in fleets" :key="f.id">
          <div>
            <h3><NuxtLink :to="fleetPage(f)">{{ f.name }}</NuxtLink></h3>
            <p class="soft">{{ statLine(f) }}</p>
          </div>
          <p>{{ f.summary }}</p>
          <b>{{ priceLabel(f.set) }}</b>
        </li>
      </ul>
      <p class="measure foot">The base set also has the islands, rocks, reefs and coins, and the masts, cannons and wheels the add-on fleets share.</p>
    </section>
  </div>
</template>

<style scoped>
.every { padding-top: 1.6rem; }
.top { display: grid; grid-template-columns: 1fr 1.1fr; gap: 2.5rem 3.5rem; align-items: center; margin-top: 1.2rem; }
.box > * + * { margin-top: 1.2rem; }
.price { display: flex; align-items: center; gap: 1rem; } .price .k-coin { width: 5.4rem; font: 400 2.1rem var(--font-display); }
.links { font-size: 1.1rem; }
.ships { display: grid; grid-template-columns: repeat(6, 1fr); gap: 1rem .6rem; } .ships li { grid-column: span 2; } .ships li:nth-child(-n+4) { grid-column: span 3; }
.ships a { display: block; text-align: center; text-decoration: none; font-size: 1.1rem; } .ships a:hover { text-decoration: underline; } .ships img { width: 100%; height: auto; max-height: 13rem; object-fit: contain; }
.list { margin-top: 1.6rem; } .list li { display: grid; grid-template-columns: 1fr 1.7fr 3rem; gap: .4rem 2rem; align-items: start; padding: 1rem 0; } .list li + li { border-top: 1px solid var(--rule); } .list li:first-child { padding-top: 0; } .list li:last-child { padding-bottom: 0; } .list b { text-align: right; }
.foot { margin-top: 1.2rem; }
@media (max-width: 60rem) { .top { grid-template-columns: minmax(0, 1fr); } .list li { grid-template-columns: 1fr auto; } .list li > p { grid-row: 2; grid-column: 1 / -1; } }
</style>
