<script setup lang="ts">
// Two carts share the drawer: the STL files (useFilesCart, Stripe) and the
// printed kits (useShop, a Shopify stub while KITS_ON_SALE is off).
const { cart, loadCart, updateQuantity, removeLine } = useShop()
const files = useFilesCart()
const open = files.open
const kitLines = computed(() => cart.value?.lines.length ?? 0)
const count = computed(() => files.ids.value.length + (cart.value?.totalQuantity ?? 0))

onMounted(() => { if (!cart.value) loadCart() })

watch(open, (isOpen) => {
  if (!import.meta.client) return
  document.body.style.overflow = isOpen ? 'hidden' : ''
})

function close() { open.value = false }

// Keyboard: start inside the cart, stay in it, and go back to where you were.
const panel = ref<HTMLElement | null>(null)
let before: HTMLElement | null = null
watch(open, async (isOpen) => {
  if (!import.meta.client) return
  if (!isOpen) { document.removeEventListener('keydown', onKey); before?.focus(); return }
  document.addEventListener('keydown', onKey)
  before = document.activeElement as HTMLElement | null
  await nextTick()
  panel.value?.focus()
})
function onKey(e: KeyboardEvent) {
  if (e.key === 'Escape') return close()
  if (e.key !== 'Tab' || !panel.value) return
  const all = [...panel.value.querySelectorAll<HTMLElement>('a[href], button:not(:disabled)')]
  const first = all[0], last = all.at(-1)
  // Removing a line can leave the focus on nothing, so bring it back in.
  if (!panel.value.contains(document.activeElement)) { e.preventDefault(); return first?.focus() }
  if (e.shiftKey && (document.activeElement === first || document.activeElement === panel.value)) { e.preventDefault(); last?.focus() }
  else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first?.focus() }
}

const updating = ref<string | null>(null)
async function setQty(lineId: string, qty: number) {
  updating.value = lineId
  try { await updateQuantity(lineId, Math.max(0, qty)) }
  finally { updating.value = null }
}

async function checkout() {
  if (!cart.value) return
  close()
  await navigateTo(cart.value.checkoutUrl, { external: true })
}
</script>

<template>
  <Teleport to="body">
    <Transition name="fade"><div v-if="open" class="shade" @click="close" /></Transition>
    <Transition name="slide">
      <aside v-if="open" ref="panel" class="drawer on-paper" role="dialog" aria-modal="true" aria-label="Your cart" tabindex="-1">
        <header>
          <h2>Your cart</h2>
          <button type="button" class="k-tile sm" @click="close">Close</button>
        </header>

        <div v-if="count === 0" class="empty">
          <p class="lead">There's nothing in it yet.</p>
          <KitBtn to="/shop" @click="close">See the fleets</KitBtn>
        </div>

        <div v-else class="in">
          <FilesCartList v-if="files.ids.value.length" @navigate="close" />
          <template v-if="kitLines && cart">
            <h3>Printed kits</h3>
            <ul class="kits">
              <li v-for="line in cart.lines" :key="line.id">
                <img :src="line.product.image.url" :alt="line.product.image.altText">
                <div>
                  <NuxtLink :to="`/shop/${line.product.handle}`" @click="close">{{ line.product.title }}</NuxtLink>
                  <p class="small soft">{{ line.variant.title }}</p>
                  <div class="qty">
                  <button type="button" aria-label="One fewer" :disabled="updating === line.id" @click="setQty(line.id, line.quantity - 1)">−</button>
                  <span>{{ line.quantity }}</span>
                  <button type="button" aria-label="One more" :disabled="updating === line.id" @click="setQty(line.id, line.quantity + 1)">+</button>
                </div>
                </div>
                <div class="end"><p><b>${{ line.lineTotal.amount }}</b></p><button type="button" class="linkish small" @click="removeLine(line.id)">Remove</button></div>
              </li>
            </ul>
            <p>Subtotal <b>${{ cart.subtotal.amount }}</b>. Shipping and tax are worked out at checkout.</p>
            <KitBtn @click="checkout">Check out the kits</KitBtn>
          </template>
          <p><NuxtLink to="/shop/cart" @click="close">Open the full cart</NuxtLink></p>
        </div>
      </aside>
    </Transition>
  </Teleport>
</template>

<style scoped>
.shade { position: fixed; inset: 0; z-index: 60; background: rgba(8, 20, 36, .6); }
.drawer { position: fixed; z-index: 61; top: 0; right: 0; height: 100%; width: min(29rem, 100%); display: flex; flex-direction: column; background: var(--white); outline: none; }
header { display: flex; align-items: center; justify-content: space-between; padding: 1.2rem 1.5rem .6rem; } header h2 { font-size: 2.6rem; } header .k-tile { background: #e8e0cc; } header .k-tile:hover { background: #ddd3ba; }
.empty, .in { flex: 1; overflow-y: auto; padding: .4rem 1.5rem 1.5rem; } .empty > * + *, .in > * + * { margin-top: 1.2rem; }
.kits li { display: grid; grid-template-columns: 5rem 1fr auto; gap: 1rem; padding: .8rem 0; border-bottom: 1px solid var(--rule); } .kits img { width: 100%; aspect-ratio: 1; object-fit: cover; border-radius: 3px; } .end { text-align: right; }
.qty { display: inline-flex; align-items: center; margin-top: .4rem; border: 1px solid var(--rule); border-radius: 3px; } .qty button { width: 2.1rem; border: 0; background: none; } .qty span { width: 1.6rem; text-align: center; }
.fade-enter-active, .fade-leave-active { transition: opacity .2s; } .fade-enter-from, .fade-leave-to { opacity: 0; }
.slide-enter-active, .slide-leave-active { transition: transform .25s ease-out; } .slide-enter-from, .slide-leave-to { transform: translateX(100%); }
@media (prefers-reduced-motion: reduce) { .slide-enter-active, .slide-leave-active, .fade-enter-active, .fade-leave-active { transition: none; } }
</style>
