<script setup lang="ts">
import type { ShopVariant } from '~/composables/useShop'
import assemblies from '#shared/data/ship-assemblies.json'
import { findFleet } from '#shared/utils/fleets'
import { printListPath } from '~/composables/usePrintList'

const route = useRoute()
const handle = computed(() => String(route.params.handle))
const { getProduct, listProducts, addToCart, cart, loadCart } = useShop()

const { data: product } = await useAsyncData(
  () => `shop-product-${handle.value}`,
  () => getProduct(handle.value),
  { watch: [handle] }
)

if (!product.value) throw createError({ statusCode: 404, statusMessage: 'Product not found' })

// Old handles (…-starter-set, …-files) resolve to the same product; send
// them to the canonical URL so shared links keep working and search engines
// settle on one address.
if (product.value.handle !== handle.value) {
  await navigateTo({ path: `/shop/${product.value.handle}`, query: route.query }, { redirectCode: 301, replace: true })
}

const { data: allProducts } = await useAsyncData('shop-products-list', () => listProducts())
const { data: setsData } = await useFleetSets()

// Link previews (Instagram, Facebook, iMessage) and search. The offer is the
// STL files, the one thing on the page that can be bought today.
{
  const p = product.value
  const set = setsData.value?.all.find(s => s.id === p.setId) ?? null
  const offer = !set ? null : !set.paid ? { price: 0, available: true } : set.purchasable ? { price: set.priceUsd!, available: true } : null
  // The base-set download page's tagline already says what the files cost.
  const files = !set || p.kind !== 'faction' ? '' : !set.paid ? ' The STL files are free.' : set.purchasable
    ? ` STL files, ${formatPrice(set.priceUsd)}${set.earlyBird ? ' at the early-bird price' : ''}.`
    : ' STL files coming soon.'
  useProductSeo({
    path: `/shop/${p.handle}`,
    social: p.handle,
    title: p.group === 'addon' ? `${p.title} STL files` : p.title,
    description: `${p.tagline}${files}`,
    imageAlt: p.featuredImage.altText,
    offer,
    sku: p.setId ?? p.handle
  })
}

// The fleet's stats, ability and faction card (shared/data/fleets.json).
// This page is their one full home; other pages link here. Null on the
// base-set download page, which isn't one fleet.
const fleet = computed(() => product.value!.kind === 'faction' ? findFleet(product.value!.handle) : null)
const suggestions = computed(() => {
  const all = allProducts.value ?? []
  return product.value!.pairings
    .map(p => ({ pairing: p, product: all.find(x => x.handle === p.with) }))
    .filter(s => s.product)
})
const moreFleets = computed(() =>
  (allProducts.value ?? []).filter(p => p.kind === 'faction' && p.handle !== product.value!.handle).slice(0, 6)
)

// ── The two ways to buy ────────────────────────────────────────────────
// A printed kit (Shopify variants, colors, shipping) and the STL files
// (server/data/sets.json, Stripe, a download page). Either can be
// unavailable (add-on kits aren't boxed yet, and unreleased files are Coming
// Soon), so both are always described and only the buyable one is primary.
const digital = computed(() => setsData.value?.all.find(s => s.id === product.value?.setId) ?? null)
const hasKit = computed(() => product.value!.kitStatus !== 'none')
const kitBuyable = computed(() => product.value!.kitStatus === 'available' && product.value!.variants.length > 0)
const filesBuyable = computed(() => !!digital.value && (!digital.value.paid || digital.value.purchasable))

const format = ref<'kit' | 'files'>(
  route.query.format === 'files' || !hasKit.value || (!kitBuyable.value && filesBuyable.value)
    ? 'files' : 'kit'
)

const initialVariant = product.value.variants.find(v => v.availableForSale) ?? product.value.variants[0]
const selectedVariant = ref<ShopVariant | undefined>(initialVariant)
const quantity = ref(1)
const adding = ref(false)
const justAdded = ref(false)

const unitPrice = computed(() => Number(selectedVariant.value?.price.amount ?? 0))
const totalPrice = computed(() => (unitPrice.value * quantity.value).toFixed(2))
const kitPrice = computed(() => product.value!.variants.length ? `$${Math.round(unitPrice.value)}` : null)
const filesPrice = computed(() => {
  const d = digital.value
  if (!d) return null
  if (!d.paid) return 'Free'
  return d.purchasable ? formatPrice(d.priceUsd) : null
})

onMounted(() => { if (!cart.value) loadCart() })

async function addNow() {
  if (!selectedVariant.value?.availableForSale) return
  adding.value = true
  try {
    await addToCart(selectedVariant.value.id, quantity.value)
    justAdded.value = true
    setTimeout(() => { justAdded.value = false }, 2200)
  } finally {
    adding.value = false
  }
}

async function buyNow() {
  if (!selectedVariant.value?.availableForSale) return
  await addToCart(selectedVariant.value.id, quantity.value)
  await navigateTo('/shop/cart')
}

// The files are bought through <FilesButtons> (Add to cart or Buy now).
// Stripe sends the buyer on to their order page (/shop/order/<key>), which
// holds the downloads; cancelling comes back here.

// ── Gallery: the assembled 3D ship first, then photos and the card ─────
const has3d = computed(() => !!product.value!.assembly)
const media = ref<'3d' | string>(has3d.value ? '3d' : (product.value.images[0]?.url ?? product.value.featuredImage.url))
// The printed kit recolors the hull to the chosen filament; the files view
// shows the fleet in the filament it is designed for.
const hullColor = computed(() => format.value === 'kit' && kitBuyable.value ? selectedVariant.value?.swatch ?? null : null)

// ── Kit contents, counted from the assembly ────────────────────────────
const PART_NAMES: Record<string, string> = {
  'mast': 'Mast', 'mast-short': 'Short mast', 'cannon': 'Cannon', 'cargo': 'Cargo', 'barrel': 'Barrel',
  'movement-wheel': 'Movement wheel', 'sail': 'Sail', 'sail-damaged': 'Torn sail',
  'sail-treasure-fleet': 'Treasure Fleet sail', 'sail-stone-fleet': 'Stone Fleet sail', 'sail-islanders': 'Islander sail',
  'industry-turret': 'Turret', 'industry-smokestack': 'Smokestack',
  'rock1': 'Rock', 'reef': 'Reef', 'island-topper': 'Island topper',
  'cannonball': 'Cannonball', 'coins': 'Coins'
}
// Every piece has a gallery render at assets/images/renders/<stem>.png
// (npx jake renders). Those are cached as immutable, so a piece re-rendered
// in place carries a version here, as in content/pages/print-guide.yml.
const RENDER_VERSION: Record<string, string> = {
  'mast': '?v=0.5', 'cannon': '?v=0.5', 'cargo': '?v=0.5', 'movement-wheel': '?v=0.5',
  'ship-queens-fleet': '?v=0.5', 'ship-corsair': '?v=0.5', 'ship-shadow-fleet': '?v=2',
  'cannonball': '?v=3', 'rock1': '?v=2', 'reef': '?v=2', 'sail-damaged': '?v=2',
  'sail-stone-fleet': '?v=2', 'sail-islanders': '?v=2'
}
// "coins" is the whole bag, pictured by one of its coins.
const render = (stem: string) => stem === 'coins'
  ? '/assets/images/renders/coin-skilled-gunner.png'
  : `/assets/images/renders/${stem}.png${RENDER_VERSION[stem] ?? ''}`

// A printed kit is `kitShips` ships, each carrying what its placements put
// on one hull, plus the kit-wide extras and the coastline, all from
// shared/data/ship-assemblies.json. The cannon and coin placed on the 3D
// model are not extra pieces: cannons are counted per kit (players move them
// between slots) and the coin is one of the bag's twenty.
type Row = { name: string, count: number, img: string, note?: string }
const kitContents = computed((): Row[] => {
  const asm = assemblies as any
  const key = product.value!.assembly
  const ship = key ? asm.ships[key] : undefined
  if (!ship || product.value!.kind === 'download') return []
  const n: number = ship.kitShips ?? 1
  const hullStem = ship.hull.source.split('/').pop()!.replace('.stl', '')
  const rows: Row[] = [{ name: 'Hull', count: n, img: render(hullStem) }]
  for (const f of ship.fittings ?? []) rows.push({ name: PART_NAMES[f.name] ?? f.name, count: n, img: render(f.name) })
  const perShip = new Map<string, number>()
  for (const p of ship.placements as { part: string }[]) {
    if (p.part === 'cannon' || p.part.startsWith('coin-')) continue
    perShip.set(p.part, (perShip.get(p.part) ?? 0) + 1)
  }
  for (const [part, c] of perShip) rows.push({ name: PART_NAMES[part] ?? part, count: c * n, img: render(part) })
  for (const e of asm.kit.extras as { part: string, count: number, note?: string }[]) {
    rows.push({ name: PART_NAMES[e.part] ?? e.part, count: e.count, img: render(e.part), note: e.note })
  }
  const terrain = new Map<string, number>()
  for (const t of asm.scene.terrain as { part: string }[]) terrain.set(t.part, (terrain.get(t.part) ?? 0) + 1)
  for (const [part, c] of terrain) rows.push({ name: PART_NAMES[part] ?? part, count: c, img: render(part) })
  return rows
})
</script>

<template>
  <div v-if="product" class="wrap fleet">
    <p class="crumb"><NuxtLink to="/shop">Shop</NuxtLink> / {{ product.group === 'base' ? 'Base game' : 'Add-on fleets' }}</p>

    <div class="top">
      <!-- Gallery -->
      <div class="look">
        <div class="k-frame stage">
          <div>
            <ClientOnly v-if="media === '3d' && product.assembly">
              <ShipPreview :ship="product.assembly" :hull-color="hullColor" :alt="`${product.title}, fully assembled, in 3D`" />
              <template #fallback><p class="wait"><span class="k-wheel" /> Loading the 3D ship</p></template>
            </ClientOnly>
            <img v-else :src="media" :alt="product.images.find(i => i.url === media)?.altText ?? product.featuredImage.altText">
          </div>
        </div>
        <div v-if="has3d || product.images.length > 1" class="k-strip thumbs">
          <button v-if="has3d" type="button" class="k-tile" :class="{ 'is-on': media === '3d' }" :aria-pressed="media === '3d'" @click="media = '3d'">3D</button>
          <button v-for="img in product.images" :key="img.url" type="button" class="k-tile" :class="{ 'is-on': media === img.url }" :aria-label="img.altText" :aria-pressed="media === img.url" @click="media = img.url">
            <img :src="img.url" alt="">
          </button>
        </div>
      </div>

      <!-- Buy box -->
      <div class="box">
        <h1>{{ product.title }}</h1>
        <p class="lead">{{ product.tagline }}</p>

        <div class="sheet stack">
          <!-- Format choice: both options are always visible and priced. -->
          <div v-if="hasKit && digital" class="pick" role="radiogroup" aria-label="How do you want it?">
            <button type="button" role="radio" :aria-checked="format === 'files'" @click="format = 'files'">
              <b>STL files</b><span>{{ filesPrice ?? 'Coming soon' }}</span>
            </button>
            <button type="button" role="radio" :aria-checked="format === 'kit'" @click="format = 'kit'">
              <b>Printed kit</b><span>{{ kitBuyable ? kitPrice : 'Coming soon' }}</span>
            </button>
          </div>

          <!-- Printed kit -->
          <template v-if="format === 'kit' && hasKit">
            <template v-if="kitBuyable && selectedVariant">
              <p>Hull color: <b>{{ selectedVariant.title }}</b><template v-if="!selectedVariant.availableForSale"> (sold out)</template></p>
              <div class="row swatches">
                <button v-for="v in product.variants" :key="v.id" type="button" :style="{ background: v.swatch }" :title="`${v.title}${v.availableForSale ? '' : ' (sold out)'}`" :aria-label="v.title" :aria-pressed="selectedVariant.id === v.id" @click="selectedVariant = v" />
              </div>
              <div class="row">
                <div class="qty">
                  <button type="button" aria-label="One fewer" @click="quantity = Math.max(1, quantity - 1)">−</button>
                  <input v-model.number="quantity" type="number" min="1" aria-label="Quantity">
                  <button type="button" aria-label="One more" @click="quantity = quantity + 1">+</button>
                </div>
                <KitBtn :loading="adding" :disabled="!selectedVariant.availableForSale" @click="addNow">{{ justAdded ? 'Added to cart' : `Add to cart, $${totalPrice}` }}</KitBtn>
                <KitBtn tile :disabled="!selectedVariant.availableForSale" @click="buyNow">Buy it now</KitBtn>
              </div>
              <p v-if="cart && cart.totalQuantity > 0"><NuxtLink to="/shop/cart">View cart ({{ cart.totalQuantity }})</NuxtLink></p>
              <p>Printed and packed by hand, so allow about two weeks. US shipping only for now.</p>
              <p v-if="digital && !digital.paid">The files are free too, if you'd rather print your own.</p>
            </template>
            <p v-else>
              {{ product.group === 'base' ? "We're not taking orders for printed kits yet." : "We're still playtesting this fleet, so there's no printed kit yet." }}
              Join <NuxtLink to="/#files">the mailing list</NuxtLink> and we'll email you when there is.
            </p>
          </template>

          <!-- STL files -->
          <template v-else-if="digital">
            <template v-if="!digital.paid">
              <p>Part of the free base set (CC BY-NC-SA).</p>
              <KitBtn v-if="digital.freeDownloadUrl" :to="printListPath(digital.id)">Download the STLs</KitBtn>
            </template>

            <template v-else-if="digital.purchasable">
              <div class="price"><span class="k-coin">{{ formatPrice(digital.priceUsd) }}</span><span v-if="digital.earlyBird" class="k-slip">Early-bird price</span></div>
              <FilesButtons :fleet="product.handle" buy-now owned-note />
              <p>Print as many as you like for your own table (<NuxtLink to="/terms#paid-models-add-on-fleets">license</NuxtLink>). You get the new version free when a model changes.</p>
              <p v-if="product.group === 'addon'">Want them all? <NuxtLink to="/shop/all-fleets">Get every fleet at once</NuxtLink>.</p>
              <p class="small soft">
                Lost your download link? Email <a href="mailto:josh@thederf.com">josh@thederf.com</a> from the address you paid with.
              </p>
            </template>

            <p v-else>
              We're still working on these files. Join <NuxtLink to="/#files">the mailing list</NuxtLink> and we'll email you when they're out.
            </p>
          </template>
        </div>

        <template v-if="fleet">
          <p class="ability"><b>{{ fleet.ability }}.</b> {{ fleet.abilityBody }}</p>
          <dl class="facts">
            <template v-for="[k, v] in fleet.stats" :key="k"><dt>{{ k }}</dt><dd>{{ v }}</dd></template>
          </dl>
        </template>

        <div class="row links">
          <a v-if="fleet" :href="fleet.card" target="_blank">Faction card (PDF)</a>
          <NuxtLink v-if="digital && digital.paid" :to="printListPath(digital.id)">Print list</NuxtLink>
          <NuxtLink :to="product.kind === 'faction' ? `/print-guide#${product.handle}` : '/print-guide'">Print guide</NuxtLink>
        </div>
      </div>
    </div>

    <!-- What's in the pack. A fleet's printed kit is listed piece by piece
         under Kit contents, and its files are described in the buy box, so
         this is only for the base-set download. -->
    <section v-if="product.kind === 'download'" class="sec">
      <h2>What's in the zip</h2>
      <div class="sheet pack">
        <div v-for="inc in product.includes" :key="inc.title">
          <h3>{{ inc.title }}</h3>
          <ul class="dots"><li v-for="(it, i) in inc.items" :key="i">{{ it }}</li></ul>
        </div>
      </div>
    </section>

    <section v-if="hasKit && kitContents.length" class="sec">
      <h2>What's in a printed kit</h2>
      <p v-if="!kitBuyable" class="lead">You can't buy one yet, but this is what we'll put in the box.</p>
      <ul class="sheet parts">
        <li v-for="row in kitContents" :key="`${row.name}|${row.note ?? ''}`">
          <img :src="row.img" alt="" loading="lazy">
          <p><b>{{ row.count }}</b> {{ row.name }}</p>
          <p v-if="row.note" class="small soft">{{ row.note }}</p>
        </li>
      </ul>
    </section>

    <section v-if="suggestions.length" class="sec">
      <h2>Something to shoot at</h2>
      <ul class="foes">
        <li v-for="s in suggestions" :key="s.product!.id">
          <NuxtLink :to="`/shop/${s.product!.handle}`" tabindex="-1"><img :src="`/assets/images/site/obr-${s.product!.handle}.webp?v=2`" :alt="s.product!.featuredImage.altText" loading="lazy" width="820" height="656"></NuxtLink>
          <div>
            <h3><NuxtLink :to="`/shop/${s.product!.handle}`">{{ s.product!.title }}</NuxtLink></h3>
            <p>{{ s.pairing.blurb }}</p>
          </div>
        </li>
      </ul>
    </section>

    <section class="sec">
      <h2 class="h2-sm">More fleets</h2>
      <ul class="others">
        <li v-for="p in moreFleets" :key="p.id">
          <NuxtLink :to="`/shop/${p.handle}`"><img :src="`/assets/images/site/obl-${p.handle}.webp?v=2`" alt="" loading="lazy" width="820" height="656">{{ p.title }}</NuxtLink>
        </li>
      </ul>
    </section>
  </div>
</template>

<style scoped>
.fleet { padding-top: 1.6rem; }
.top { display: grid; grid-template-columns: 1.2fr 1fr; gap: 2rem 3.5rem; align-items: start; margin-top: 1.2rem; }
.look { min-width: 0; } .stage > div { aspect-ratio: 4 / 3; border-radius: 3px; overflow: hidden; background: var(--cloth-deep); display: grid; place-items: center; } .stage :deep(> div > *) { width: 100%; height: 100%; } .stage img { object-fit: contain; }
.wait { display: flex; align-items: center; justify-content: center; gap: .7rem; }
.thumbs { margin-top: 1rem; } .thumbs .k-tile { flex: 0 0 auto; width: 4.6rem; height: 4rem; padding: 4px; font-size: 1.2rem; } .thumbs img { width: 100%; height: 100%; object-fit: contain; }
.box > * + * { margin-top: 1.1rem; } h1 { font-size: clamp(3rem, 5vw, 4.4rem); }
.box .sheet { padding: 1.5rem; }
.pick { display: grid; grid-template-columns: 1fr 1fr; gap: .7rem; }
.pick button { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0 .8rem; padding: .7rem .9rem; border: 2px solid var(--rule); border-radius: 3px; background: none; color: inherit; text-align: left; font: inherit; }
.pick button:hover { background: var(--tint); } .pick [aria-checked="true"] { border-color: var(--dark); background: var(--tint); }
.price { display: flex; align-items: center; gap: 1rem; } .price .k-coin { width: 4.8rem; font: 400 1.9rem var(--font-display); }
.swatches button { width: 2.5rem; height: 2.5rem; border: 2px solid var(--rule); border-radius: 50%; } .swatches [aria-pressed="true"] { border: 4px solid var(--dark); }
.qty { display: inline-flex; border: 2px solid var(--rule); border-radius: 3px; } .qty button { width: 2.6rem; min-height: 2.6rem; border: 0; background: none; } .qty input { width: 2.6rem; text-align: center; background: none; }
.ability { font-size: 1.15rem; }
.facts { max-width: 24rem; } .links { font-size: 1.1rem; gap: .4rem 1.6rem; }
.pack { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.6rem 2.6rem; margin-top: 1.6rem; } .pack ul { margin-top: .8rem; }
.parts { display: grid; grid-template-columns: repeat(auto-fill, minmax(8.6rem, 1fr)); gap: 1.4rem 1rem; margin-top: 1.6rem; text-align: center; } .parts img { width: 5.6rem; height: 5.6rem; object-fit: contain; margin: 0 auto .4rem; }
.foes { display: grid; grid-template-columns: 1fr 1fr; gap: 2rem 3rem; margin-top: 1rem; } .foes li { display: grid; grid-template-columns: 1.1fr 1fr; gap: 1.4rem; align-items: center; } .foes li:only-child { grid-column: 1 / -1; max-width: 46rem; } .foes img { width: 100%; height: auto; } .foes p { margin-top: .5rem; font-size: 1.15rem; }
.others { display: grid; grid-template-columns: repeat(6, 1fr); gap: 1.4rem; margin-top: 1rem; } .others a { display: block; text-align: center; font-size: 1.12rem; text-decoration: none; } .others a:hover { text-decoration: underline; } .others img { width: 100%; height: auto; aspect-ratio: 6 / 5; object-fit: contain; }
@media (max-width: 60rem) { .top, .foes, .pack { grid-template-columns: minmax(0, 1fr); } .others { grid-template-columns: repeat(3, 1fr); } }
@media (max-width: 30rem) { .others { grid-template-columns: 1fr 1fr; } .parts { grid-template-columns: repeat(3, 1fr); gap: 1.2rem .5rem; font-size: 1rem; } .parts img { width: 4.4rem; height: 4.4rem; } .foes li { grid-template-columns: 8rem 1fr; gap: 1rem; } }
</style>
