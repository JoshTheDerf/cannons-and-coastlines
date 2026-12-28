<script setup lang="ts">
// /print-list/<set-id or bundle-id>: what to print from one paid set or the
// all-fleets bundle, and the button that downloads it. The order page's
// download links land here. The free base set's list is /print-guide, and
// /print-list/base-set redirects there (nuxt.config.ts routeRules, and the
// check below for a client-side visit).
//
// The settings, colors and assembly are on /print-guide, so this page has
// the tables and plates (usePrintList, PrintListBody) and links there.
import { BASE_SET_ID, usePrintList } from '~/composables/usePrintList'

const route = useRoute()
const id = String(route.params.set)
if (id === BASE_SET_ID) {
  await navigateTo({ path: '/print-guide', query: route.query, hash: route.hash || undefined }, { redirectCode: 301, replace: true })
}

const pl = await usePrintList(id)
const { L, bundle, title, orderKey, share, free, downloadUrl, shopHandle, pdfUrl, versions } = pl

useSeoMeta({
  title: `${title} print list`,
  description: `What to print for ${title}: every STL, how many copies, what color and whether it needs supports.`,
  // The order key and share token are credentials in the URL.
  ...(orderKey || share ? { robots: 'noindex, nofollow' } : {}),
  referrer: 'no-referrer'
})
</script>

<template>
  <div>
    <PageHead :title="`${title} print list`" :lead="L.hero.intro" :pics="[`obl-${bundle ? 'queens-fleet' : pl.fleets[0]!.id}`]">
      <p v-if="bundle" class="measure">{{ L.bundle.intro }}</p>
      <div>
        <KitBtn v-if="downloadUrl" :to="downloadUrl" external>{{ bundle ? 'Download every fleet (zip)' : 'Download the STLs (zip)' }}</KitBtn>
        <FilesButtons v-else-if="shopHandle" :fleet="shopHandle" buy-now />
        <KitBtn v-else to="/shop/all-fleets">Get every fleet</KitBtn>
      </div>
      <p class="row">
        <a :href="pdfUrl" target="_blank">This list as a PDF</a>
        <NuxtLink v-if="orderKey" :to="`/shop/order/${orderKey}`">Back to your order</NuxtLink>
        <NuxtLink v-else-if="shopHandle && !free" :to="`/shop/${shopHandle}`">The shop page</NuxtLink>
      </p>
      <p class="soft">{{ versions }}</p>
    </PageHead>

    <div class="wrap narrow how"><HowToSteps :title="L.howTo.title" :steps="pl.howTo" /></div>
    <PrintListBody :pl="pl" />
  </div>
</template>

<style scoped>
.how { margin-top: 2.4rem; }
</style>
