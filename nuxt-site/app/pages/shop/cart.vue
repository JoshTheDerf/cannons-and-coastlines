<script setup lang="ts">
const { cart, loadCart, updateQuantity, removeLine } = useShop()
const files = useFilesCart()

onMounted(() => { if (!cart.value) loadCart() })

useSeoMeta({ title: 'Cart' })

const updating = ref<string | null>(null)
async function setQty(lineId: string, qty: number) {
  updating.value = lineId
  try { await updateQuantity(lineId, Math.max(0, qty)) }
  finally { updating.value = null }
}

function checkout() {
  if (!cart.value) return
  // On real Shopify this is an external URL on the shop's domain.
  navigateTo(cart.value.checkoutUrl, { external: true })
}
</script>

<template>
  <div>
    <PageHead title="Your cart">
      <p v-if="files.ids.value.length === 0 && (!cart || cart.lines.length === 0)" class="lead">There's nothing in it yet.</p>
      <p><NuxtLink to="/shop">Back to the fleets</NuxtLink></p>
    </PageHead>

    <div class="wrap body">
      <section v-if="files.ids.value.length" class="sheet files"><FilesCartList /></section>

      <section v-if="cart && cart.lines.length" class="sheet">
        <h2 class="h2-sm">Printed kits</h2>
        <ul class="kits">
          <li v-for="line in cart.lines" :key="line.id">
            <img :src="line.product.image.url" :alt="line.product.image.altText">
            <div>
              <NuxtLink :to="`/shop/${line.product.handle}`">{{ line.product.title }}</NuxtLink>
              <p class="soft">{{ line.variant.title }}</p>
              <div class="qty">
                  <button type="button" aria-label="One fewer" :disabled="updating === line.id" @click="setQty(line.id, line.quantity - 1)">−</button>
                  <span>{{ line.quantity }}</span>
                  <button type="button" aria-label="One more" :disabled="updating === line.id" @click="setQty(line.id, line.quantity + 1)">+</button>
                </div>
            </div>
            <div class="end"><p><b>${{ line.lineTotal.amount }}</b></p><button type="button" class="linkish" @click="removeLine(line.id)">Remove</button></div>
          </li>
        </ul>
        <p>Subtotal <b>${{ cart.subtotal.amount }}</b>. Shipping and tax are worked out at checkout.</p>
        <KitBtn @click="checkout">Check out the kits</KitBtn>
      </section>
    </div>
  </div>
</template>

<style scoped>
.body { display: grid; gap: 2rem; margin-top: 2rem; } .sheet { max-width: 44rem; } .sheet > * + * { margin-top: 1.1rem; }
.kits li { display: grid; grid-template-columns: 6rem 1fr auto; gap: 1.2rem; padding: 1rem 0; border-bottom: 1px solid var(--rule); } .kits img { width: 100%; aspect-ratio: 1; object-fit: cover; border-radius: 3px; } .end { text-align: right; }
.qty { display: inline-flex; align-items: center; margin-top: .5rem; border: 1px solid var(--rule); border-radius: 3px; } .qty button { width: 2.4rem; height: 2.2rem; border: 0; background: none; } .qty span { width: 1.8rem; text-align: center; }
</style>
