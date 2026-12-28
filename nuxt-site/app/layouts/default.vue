<script setup lang="ts">
const { data: site } = await useAsyncData('site', () =>
  queryCollection('site').first()
)
</script>

<template>
  <div class="page">
    <a class="k-skip" href="#main">Skip to the page</a>
    <template v-if="site">
      <SiteAnnounce v-if="site.announce" :data="site.announce" />
      <SiteNav :data="site" />
      <main id="main" tabindex="-1">
        <slot />
      </main>
      <SiteFooter :data="site.footer" />
    </template>
    <ClientOnly>
      <CartDrawer />
    </ClientOnly>
  </div>
</template>

<style scoped>
.page { min-height: 100vh; display: flex; flex-direction: column; }
main { flex: 1; outline: none; }
</style>
