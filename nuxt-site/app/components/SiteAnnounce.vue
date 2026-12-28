<script setup lang="ts">
defineProps<{ data: { text: string, cta: string, to: string } }>()
</script>

<!-- One line along the wooden edge of the table -->
<template>
  <aside class="edge" aria-label="News">
    <p class="wrap">{{ data.text }} <NuxtLink :to="data.to">{{ data.cta }}</NuxtLink></p>
  </aside>
</template>

<style scoped>
.edge { background: var(--wood); color: var(--white); padding: .5rem 0; font-size: 1.02rem; line-height: 1.35; }
.edge a { white-space: nowrap; margin-left: .3rem; }
</style>
