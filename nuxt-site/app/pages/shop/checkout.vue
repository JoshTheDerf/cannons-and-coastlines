<script setup lang="ts">
// Stub for the Shopify-hosted checkout. In production this URL lives on a
// Shopify subdomain (e.g. checkout.cannonsandcoastlines.com) and renders
// Shopify's own checkout — addresses, shipping rates, taxes, payment.
const route = useRoute()
const cartId = computed(() => String(route.query.cart ?? ''))
useSeoMeta({ title: 'Checkout' })
</script>

<template>
  <div>
    <PageHead title="Shopify checkout (stub)" lead="On the live site, this redirects to Shopify's hosted checkout where the customer enters address, picks shipping, and pays.">
      <p v-if="cartId" class="soft">Cart ID: {{ cartId }}</p>
      <p><NuxtLink to="/shop/cart">Back to cart</NuxtLink></p>
    </PageHead>
  </div>
</template>
