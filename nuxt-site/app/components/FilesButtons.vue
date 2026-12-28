<script setup lang="ts">
// Buying one add-on fleet's STL files. Renders nothing for a fleet that
// isn't on sale (the free base fleets, or a set still coming soon).
//
//   <FilesButtons fleet="Stone Fleet" />            the price on a coin, "Add to cart"
//   <FilesButtons fleet="stone-fleet" buy-now />    Buy now + Add to cart, side by side
//
// `fleet` is a name, shop handle or set id (see ADDON_FLEETS). The buy-now
// form sits next to the price on the fleet page and shop tile, so it leaves
// it off.
const props = withDefaults(defineProps<{
  fleet: string
  buyNow?: boolean
  small?: boolean
  ownedNote?: boolean
}>(), { buyNow: false, small: false, ownedNote: false })

const route = useRoute()
const { data: setsData } = await useFleetSets()
const cart = useFilesCart()

const f = computed(() => findAddonFleet(props.fleet))
const set = computed(() => setsData.value?.all.find(s => s.id === f.value?.setId && s.purchasable) ?? null)
const inCart = computed(() => !!set.value && cart.has(set.value.id))
const owned = computed(() => !!set.value && cart.owned.value.includes(set.value.id))

function addToCart() {
  if (!set.value) return
  cart.add(set.value.id)
  cart.open.value = true
}

const buying = ref(false)
const error = ref('')
async function buy() {
  if (!set.value) return
  buying.value = true
  error.value = ''
  try {
    await cart.checkout([set.value.id], route.path)
  } catch (e) {
    error.value = checkoutError(e)
    buying.value = false
  }
}
</script>

<template>
  <div v-if="set && f">
    <div v-if="buyNow" class="pair">
      <KitBtn :small="small" :loading="buying" @click="buy">Buy now</KitBtn>
      <KitBtn tile :small="small" @click="addToCart">{{ inCart ? 'In your cart' : 'Add to cart' }}</KitBtn>
    </div>
    <button v-else type="button" class="k-price" :aria-label="inCart ? `${set.title} is in your cart` : `Add ${set.title} to cart, ${formatPrice(set.priceUsd)}`" @click="addToCart">
      <span class="k-coin">{{ formatPrice(set.priceUsd) }}</span><span class="t">{{ inCart ? 'In your cart' : 'Add to cart' }}</span>
    </button>
    <p v-if="owned && ownedNote" class="small soft note">You've bought this on this device before. The download link is in your receipt email.</p>
    <p v-if="error" class="note" role="alert">{{ error }}</p>
  </div>
</template>

<style scoped>
.pair { display: flex; flex-wrap: wrap; align-items: center; gap: .3rem 1rem; }
.note { margin-top: .6rem; }
</style>
