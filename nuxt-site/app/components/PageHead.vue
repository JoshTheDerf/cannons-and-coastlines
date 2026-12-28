<script setup lang="ts">
// The top of a page: its title and what you'd do first, with a printed piece or two lying beside it.
// Two ships are shooting at each other: the first is at the upper right (obl or obr), the second at the lower left (lol or lor).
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
      <img v-for="p in pics" :key="p" :src="`/assets/images/site/${p}.webp?v=2`" alt="">
    </div>
  </header>
</template>

<style scoped>
.ph { padding-top: clamp(2.2rem, 5vw, 4.2rem); }
.ph .lead { margin-top: 1rem; }
.ph-words > :deep(* + *) { margin-top: 1.2rem; }
.ph-pics { position: relative; }
.ph-pics img { display: block; width: 100%; height: auto; }
.ph-pics.n2 { aspect-ratio: 1717 / 1041; } .ph-pics.n2 img { position: absolute; width: 58.24%; } .ph-pics.n2 img:first-child { top: 0; right: 0; } .ph-pics.n2 img:last-child { bottom: 0; left: 0; }
@media (min-width: 900px) {
  .has-pics { display: grid; grid-template-columns: 1.15fr 1fr; gap: 3rem; align-items: center; }
  .ph-pics.n1 img { max-height: 21rem; object-fit: contain; }
}
@media (max-width: 899px) {
  .ph-pics { margin: 1.2rem auto 0; max-width: 28rem; } .ph-pics.n1 img { width: 58%; max-width: 15rem; margin: auto; object-fit: contain; }
}
</style>
