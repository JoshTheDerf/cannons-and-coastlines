<script setup lang="ts">
// The top of a page: its title and what you'd do first, with a printed piece or two lying beside it.
defineProps<{ title: string, lead?: string, pics?: string[] }>()
</script>

<template>
  <header class="ph wrap" :class="{ 'has-pics': pics?.length }">
    <div class="ph-words">
      <slot name="above" />
      <h1>{{ title }}</h1>
      <p v-if="lead" class="lead">{{ lead }}</p>
      <slot />
    </div>
    <div v-if="pics?.length" class="ph-pics" :class="`n${pics.length}`" aria-hidden="true">
      <img v-for="p in pics" :key="p" :src="`/assets/images/site/${p}.webp`" alt="">
    </div>
  </header>
</template>

<style scoped>
.ph { padding-top: clamp(2.2rem, 5vw, 4.2rem); }
.ph .lead { margin-top: 1rem; }
.ph-words > :deep(* + *) { margin-top: 1.2rem; }
.ph-pics { position: relative; }
.ph-pics img { display: block; width: 100%; height: auto; }
@media (min-width: 900px) {
  .has-pics { display: grid; grid-template-columns: 1.15fr 1fr; gap: 3rem; align-items: center; }
  .ph-pics.n2 { min-height: 22rem; }
  .ph-pics.n2 img { position: absolute; width: 72%; } .ph-pics.n2 img:first-child { top: -8%; right: -6%; } .ph-pics.n2 img:last-child { bottom: -6%; left: -4%; }
  .ph-pics.n1 img { max-height: 21rem; object-fit: contain; }
}
@media (max-width: 899px) {
  .ph-pics { display: flex; justify-content: center; margin-top: 1.2rem; } .ph-pics img { width: 50%; max-width: 15rem; object-fit: contain; } .ph-pics.n1 img { width: 58%; }
}
</style>
