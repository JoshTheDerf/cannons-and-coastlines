<script setup lang="ts">
import type { ShopProductCard } from '~/composables/useShop'
import { findFleet, statLine } from '#shared/utils/fleets'

const { listProducts, cart, loadCart } = useShop()
const { data: products } = await useAsyncData('shop-products', () => listProducts())
const { data: setsData } = await useFleetSets()
// "3 frigates · 4 fittings · Move 3"; the full stats are on each fleet's page.
const statsFor = (p: ShopProductCard) => {
  const f = p.kind === 'faction' ? findFleet(p.handle) : null
  return f ? statLine(f) : undefined
}

onMounted(() => { if (!cart.value) loadCart() })

useSeoMeta({
  title: 'Shop',
  description: 'STL files for every Cannons & Coastlines fleet. The base game is free, and the five add-on fleets are $5 each at the early-bird price.'
})

// One filter row instead of separate pages: most people arrive wanting one
// format, and the same faction appears under both.
type Filter = 'all' | 'kits' | 'files'
const route = useRoute()
const filter = ref<Filter>(['kits', 'files'].includes(String(route.query.show)) ? route.query.show as Filter : 'all')
watch(filter, f => navigateTo({ query: f === 'all' ? {} : { show: f } }, { replace: true }))

const setFor = (p: ShopProductCard) => setsData.value?.all.find(s => s.id === p.setId) ?? null

function kitLabel(p: ShopProductCard) {
  if (p.kitStatus === 'available') return `from $${Math.round(Number(p.priceRange.minVariantPrice.amount))}`
  if (p.kitStatus === 'coming-soon') return 'Coming soon'
  return null
}

function filesLabel(p: ShopProductCard) {
  const set = setFor(p)
  if (!set) return null
  if (!set.paid) return 'Free'
  if (set.purchasable) return formatPrice(set.priceUsd)
  return 'Coming soon'
}

const visible = (p: ShopProductCard) =>
  filter.value === 'all'
  || (filter.value === 'kits' && p.kind === 'faction')
  || (filter.value === 'files' && !!p.setId)

// Every add-on fleet in one checkout. Stripe takes several line items, so
// this is the same checkout with more set ids, not a separate product.
const paidSets = computed(() => (setsData.value?.all ?? []).filter(s => s.purchasable))
const bundleTotal = computed(() => paidSets.value.reduce((n, s) => n + (s.priceUsd ?? 0), 0))
const earlyBird = computed(() => paidSets.value.some(s => s.earlyBird))
const filesCart = useFilesCart()
const allInCart = computed(() => paidSets.value.length > 0 && paidSets.value.every(s => filesCart.has(s.id)))
function addAll() {
  filesCart.addMany(paidSets.value.map(s => s.id))
  filesCart.open.value = true
}
const buyingAll = ref(false)
const buyAllError = ref('')
async function buyAll() {
  buyingAll.value = true
  buyAllError.value = ''
  try {
    await filesCart.checkout(paidSets.value.map(s => s.id), '/shop')
  } catch (e) {
    buyAllError.value = checkoutError(e)
    buyingAll.value = false
  }
}

const base = computed(() => (products.value ?? []).filter(p => p.group === 'base' && visible(p)))
const addons = computed(() => (products.value ?? []).filter(p => p.group === 'addon' && visible(p)))
</script>

<template>
  <div>
    <PageHead title="Fleets to print" :pics="['obl-treasure-fleet', 'lor-shadow-fleet']">
      <p class="lead">
        The base game is free. The other fleets are {{ formatPrice(paidSets[0]?.priceUsd ?? null) }} each<template v-if="earlyBird"> at the early-bird price</template>.
        You get the STL files as soon as you've paid, and you can print as many as you like for your own table.
      </p>
      <p class="measure">Printed kits are coming, but we're not taking orders yet.</p>
    </PageHead>

    <div class="wrap">
      <div class="k-strip filter" role="group" aria-label="Show">
        <button
          v-for="f in ([['all', 'Everything'], ['files', 'STL files'], ['kits', 'Printed kits']] as const)"
          :key="f[0]"
          type="button"
          class="k-tile"
          :class="{ 'is-on': filter === f[0] }"
          :aria-pressed="filter === f[0]"
          @click="filter = f[0]"
        >{{ f[1] }}</button>
      </div>

      <section v-if="base.length" class="group">
        <h2>The base game</h2>
        <p class="lead">These two are free, and one of each is all you need for a game.</p>
        <div class="grid">
          <ShopProductTile v-for="p in base" :key="p.id" :product="p" :kit-label="kitLabel(p)" :files-label="filesLabel(p)" :stats="statsFor(p)" />
        </div>
      </section>

      <section v-if="addons.length" class="sec">
        <h2>Add-on fleets</h2>
        <p class="lead">We're still playtesting these. You'll need the free base set too, since they share its masts, cannons and wheels.</p>
        <div v-if="paidSets.length > 1" class="sheet all">
          <div>
            <h3><NuxtLink to="/shop/all-fleets">All {{ paidSets.length }} add-on fleets</NuxtLink></h3>
            <p>{{ paidSets.map(s => s.title).join(', ') }}. You get them all in one zip. <NuxtLink to="/shop/all-fleets">See the set</NuxtLink></p>
            <p v-if="buyAllError" role="alert">{{ buyAllError }}</p>
          </div>
          <div class="row">
            <KitBtn :loading="buyingAll" @click="buyAll">Buy all {{ paidSets.length }} for {{ formatPrice(bundleTotal) }}</KitBtn>
            <KitBtn tile @click="allInCart ? (filesCart.open.value = true) : addAll()">{{ allInCart ? 'All in your cart' : 'Add all to cart' }}</KitBtn>
          </div>
        </div>
        <div class="grid">
          <ShopProductTile v-for="p in addons" :key="p.id" :product="p" :kit-label="kitLabel(p)" :files-label="filesLabel(p)" :stats="statsFor(p)" />
        </div>
      </section>

      <p class="ask">
        Have a question first?
        <a href="https://discord.gg/DMuFEWJtZq" target="_blank" rel="noopener">Ask on Discord</a>
        or join the <NuxtLink to="/#files">mailing list</NuxtLink>.
      </p>
    </div>
  </div>
</template>

<style scoped>
.filter { margin-top: 2.6rem; }
.group { padding-top: 2.6rem; }
.grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 3rem 2.6rem; margin-top: 2rem; }
.all { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 1rem 2.5rem; margin-top: 1.8rem; } .all > :first-child { flex: 1 1 24rem; } .all p { margin-top: .4rem; max-width: 52ch; }
.ask { margin-top: 4rem; font-size: 1.15rem; }
@media (max-width: 60rem) { .grid { grid-template-columns: 1fr 1fr; gap: 2.4rem 1.6rem; } }
@media (max-width: 40rem) { .grid { grid-template-columns: minmax(0, 1fr); } }
</style>
