<script setup lang="ts">
// Where Stripe sends a buyer after checkout, and the link in their receipt
// email. The URL is the credential (see server/utils/entitlement.ts), so the
// page is fetched client-side only, never indexed, and sends no referrer.
import { printListPath } from '~/composables/usePrintList'

type OrderSet = {
  id: string
  title: string
  version: string
  image: string
  handle: string | null
  downloadUrl: string | null
}
// Every add-on fleet in one zip, when the order has them all (see BUNDLES in
// server/data/sets.json). Null until that zip is published.
type OrderBundle = { id: string, title: string, folders: string[], downloadUrl: string }
type OrderResponse = {
  state: 'paid' | 'pending' | 'expired' | 'refunded'
  email: string | null
  sets: OrderSet[]
  bundle?: OrderBundle | null
}

const route = useRoute()
const key = String(route.params.key)

useSeoMeta({ title: 'Your downloads', robots: 'noindex, nofollow', referrer: 'no-referrer' })

const order = ref<OrderResponse | null>(null)
const notFound = ref(false)
const failed = ref(false)

let timer: ReturnType<typeof setTimeout> | undefined
let tries = 0

async function load() {
  try {
    order.value = await $fetch<OrderResponse>(`/api/order/${key}`)
    failed.value = false
  } catch (e: any) {
    if (e?.statusCode === 404 || e?.response?.status === 404) notFound.value = true
    else failed.value = true
  }
  // A card payment usually settles before Stripe redirects here, but give a
  // slow one a minute before asking the buyer to come back later.
  if (order.value?.state === 'pending' && tries++ < 30) timer = setTimeout(load, 2000)
}

// Once paid, these sets leave the cart, and the cart remembers they were
// bought here so it can say so if someone adds one again.
const filesCart = useFilesCart()
watch(() => order.value?.state, (state) => {
  if (state !== 'paid' || !order.value) return
  const ids = order.value.sets.map(s => s.id)
  // Read storage too, in case the cart plugin hasn't loaded it yet.
  const cartIds = [...new Set([...readStoredIds(FILES_CART_KEY), ...filesCart.ids.value])].filter(id => !ids.includes(id))
  const owned = [...new Set([...readStoredIds(OWNED_SETS_KEY), ...filesCart.owned.value, ...ids])]
  writeStoredIds(FILES_CART_KEY, cartIds)
  writeStoredIds(OWNED_SETS_KEY, owned)
  filesCart.ids.value = cartIds
  filesCart.owned.value = owned
})

onMounted(load)
onBeforeUnmount(() => clearTimeout(timer))

// Each download opens its print list first; the zip button is on that page,
// which passes the order key on to /api/download.
const printList = (id: string) => `${printListPath(id)}?order=${key}`

const copied = ref(false)
async function copyLink() {
  await navigator.clipboard.writeText(window.location.href)
  copied.value = true
  setTimeout(() => { copied.value = false }, 2000)
}
</script>

<template>
  <div>
    <PageHead v-if="notFound" title="We couldn't find that order">
      <p class="lead">
        Check that the link matches the one in your receipt email. If it still doesn't work, email
        <a href="mailto:josh@thederf.com">josh@thederf.com</a> with the address you paid with.
      </p>
    </PageHead>

    <PageHead v-else-if="!order" title="Your order">
      <template v-if="failed">
        <p class="lead">Something went wrong loading your order.</p>
        <KitBtn @click="load">Try again</KitBtn>
      </template>
      <p v-else class="lead" role="status"><span class="k-wheel" /> Loading your order</p>
    </PageHead>

    <template v-else>
      <PageHead
        :title="order.state === 'paid' ? 'Thanks! Your files are ready.'
          : order.state === 'pending' ? 'Confirming your payment'
            : order.state === 'refunded' ? 'This order was refunded'
              : 'This checkout was not completed'"
      >
        <p v-if="order.state === 'paid'" class="lead">
          This page is your download link. It's also in the receipt Stripe sent to <b>{{ order.email }}</b>, so you can
          come back any time, including for updated versions when the models change.
        </p>
        <p v-else-if="order.state === 'pending'" class="lead" role="status">
          <span class="k-wheel" /> It's usually only a few seconds. This page updates on its own.
        </p>
        <p v-else-if="order.state === 'refunded'" class="lead">
          The downloads are no longer available. Questions? Email <a href="mailto:josh@thederf.com">josh@thederf.com</a>.
        </p>
        <p v-else class="lead">
          No payment was taken. Head back to <NuxtLink to="/shop">the shop</NuxtLink> to try again.
        </p>
      </PageHead>

      <div class="wrap body">
        <div v-if="order.sets.length" class="sheet">
          <div v-if="order.bundle" class="bundle">
            <div>
              <h2 class="h2-sm">{{ order.bundle.title }}, in one zip</h2>
              <p>A folder for each fleet, plus the base set's masts, cannons and terrain, with one print list for all of them.</p>
            </div>
            <KitBtn :to="printList(order.bundle.id)">Download all</KitBtn>
          </div>
          <p v-if="order.bundle" class="or">Or one fleet at a time:</p>
          <ul>
            <li v-for="s in order.sets" :key="s.id">
              <img v-if="s.handle" :src="`/assets/images/site/obl-${s.handle}.webp?v=4`" alt="" width="820" height="656"><img v-else :src="s.image" alt="">
              <div>
                <h3>{{ s.title }}</h3>
                <p class="soft">STL files, version {{ s.version }}</p>
                <NuxtLink v-if="s.handle" :to="`/shop/${s.handle}`">Fleet page and faction card</NuxtLink>
              </div>
              <KitBtn v-if="s.downloadUrl" :tile="!!order.bundle" :to="printList(s.id)" :aria-label="`Download ${s.title}`">Download</KitBtn>
            </li>
          </ul>
        </div>

        <div v-if="order.state === 'paid'" class="stack measure">
          <KitBtn tile @click="copyLink">{{ copied ? 'Copied' : 'Copy this link' }}</KitBtn>
          <p>The files are for your own prints, so please don't share the link (<NuxtLink to="/terms#paid-models-add-on-fleets">license</NuxtLink>).</p>
          <p>
            Each download opens its print list first, which is also PRINTING.pdf in the zip. The
            <NuxtLink to="/print-guide">print guide</NuxtLink> has the settings and how it goes together, and the
            <a href="/rulebook/pdf/rulebook.pdf" target="_blank">rulebook</a> is free.
          </p>
          <p>Is a file broken or missing? Email <a href="mailto:josh@thederf.com">josh@thederf.com</a>.</p>
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.body { display: grid; gap: 2rem; margin-top: 2.2rem; } .sheet { max-width: 52rem; } .k-wheel { vertical-align: -.2em; margin-right: .4rem; }
.bundle { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 1rem 2rem; } .bundle > :first-child { flex: 1 1 20rem; } .bundle p { margin-top: .4rem; } .or { margin: 1.2rem 0 0; padding-top: 1rem; border-top: 1px solid var(--rule); }
li { display: grid; grid-template-columns: 7rem 1fr auto; gap: 1.2rem; align-items: center; padding: .9rem 0; } li + li { border-top: 1px solid var(--rule); } li img { width: 100%; height: auto; }
@media (max-width: 34rem) { li { grid-template-columns: 5rem 1fr; } li > :last-child { grid-column: 2; justify-self: start; } }
</style>
