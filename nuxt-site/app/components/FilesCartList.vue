<script setup lang="ts">
// The STL files in the cart, their prices and the checkout button. Used by
// the cart drawer and /shop/cart. Prices here are for display: /api/checkout
// prices each set from server/data/sets.json.
const emit = defineEmits<{ navigate: [] }>()

const route = useRoute()
const { data: setsData } = useFleetSets()
const cart = useFilesCart()

const buyable = computed(() => (setsData.value?.all ?? []).filter(s => s.purchasable))
// Anything no longer on sale (or never was) is shown so it can be removed,
// but it stays out of the checkout.
const items = computed(() => cart.ids.value.map(id => ({
  id,
  set: buyable.value.find(s => s.id === id) ?? null,
  fleet: findAddonFleet(id)
})))
const valid = computed(() => items.value.filter(i => i.set))
const subtotal = computed(() => valid.value.reduce((n, i) => n + (i.set!.priceUsd ?? 0), 0))
const missing = computed(() => buyable.value.filter(s => !cart.has(s.id)))
const everyFleet = computed(() => buyable.value.length > 1 && missing.value.length === 0)

const busy = ref(false)
const error = ref('')
async function checkout() {
  busy.value = true
  error.value = ''
  try {
    await cart.checkout(valid.value.map(i => i.id), route.path)
  } catch (e) {
    error.value = checkoutError(e)
    busy.value = false
  }
}
</script>

<template>
  <div>
    <p v-if="!items.length">No STL files in your cart.</p>
    <template v-else>
      <ul class="lines">
        <li v-for="i in items" :key="i.id">
          <img v-if="i.fleet" :src="`/assets/images/site/obl-${i.fleet.handle}.webp?v=2`" alt="" width="820" height="656">
          <div>
            <h3><NuxtLink v-if="i.fleet" :to="`/shop/${i.fleet.handle}`" @click="emit('navigate')">{{ i.set?.title ?? i.fleet.name }}</NuxtLink><template v-else>{{ i.id }}</template></h3>
            <p class="small soft">
              <template v-if="!i.set">Not on sale right now, so it won't be in the checkout.</template>
              <template v-else-if="cart.owned.value.includes(i.id)">You've bought this on this device before.</template>
              <template v-else>STL files</template>
            </p>
          </div>
          <div class="end">
            <p v-if="i.set"><b>{{ formatPrice(i.set.priceUsd) }}</b></p>
            <button type="button" class="linkish small" :aria-label="`Remove ${i.set?.title ?? i.id}`" @click="cart.remove(i.id)">Remove</button>
          </div>
        </li>
      </ul>

      <p v-if="everyFleet">That's every add-on fleet, so your order page will also have them all in one zip.</p>
      <button v-else-if="missing.length && valid.length" type="button" class="linkish" @click="cart.addMany(missing.map(s => s.id))">
        Add the other {{ missing.length === 1 ? 'fleet' : `${missing.length} fleets` }}
      </button>

      <p class="total"><span>Total</span><b>{{ formatPrice(subtotal) }}</b></p>
      <KitBtn wide :disabled="!valid.length" :loading="busy" @click="checkout">Check out</KitBtn>
      <p v-if="error" role="alert">{{ error }}</p>
      <p class="small soft">You pay through Stripe, then download right after. The link is in your receipt too.</p>
    </template>
  </div>
</template>

<style scoped>
.lines li { display: grid; grid-template-columns: 5.4rem 1fr auto; gap: 1rem; align-items: center; padding: .8rem 0; border-bottom: 1px solid var(--rule); }
.lines img { width: 100%; height: auto; } h3 { font-size: 1.7rem; } .end { text-align: right; }
.lines ~ * { margin-top: .9rem; }
.total { display: flex; justify-content: space-between; font-size: 1.3rem; }
</style>
