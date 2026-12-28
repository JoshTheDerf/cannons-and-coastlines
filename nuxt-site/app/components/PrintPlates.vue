<script setup lang="ts">
// One row per plate file (a color's parts, ready to slice): what's on it, a
// link that opens it in CubbySlicer, and the .3mf itself for the free ones.
// A paid plate on a list opened without the order key has no link.
defineProps<{
  plates: { file: string, label: string, swatch: string, what: string, plates: number, open: string | null, download: string | null }[]
}>()
</script>

<template>
  <ul v-if="plates.length" class="plates">
    <li v-for="p in plates" :key="p.file">
      <i :style="{ background: p.swatch }" />
      <b>{{ p.label }}</b>
      <span>{{ p.what }}<template v-if="p.plates > 1"> ({{ p.plates }} plates)</template></span>
      <span class="get">
        <span v-if="!p.open" class="soft order">Open it from your order page</span>
        <a v-else :href="p.open" target="_blank" rel="noopener" :aria-label="`Open ${p.label} plate in CubbySlicer`">Open</a>
        <a v-if="p.download" :href="p.download" download :title="`Download ${p.file} (opens in OrcaSlicer too)`">.3mf</a>
      </span>
    </li>
  </ul>
</template>

<style scoped>
li { display: grid; grid-template-columns: 1.1rem 12rem 1fr auto; gap: .2rem .9rem; align-items: baseline; padding: .55rem 0; border-bottom: 1px solid var(--rule); }
i { width: 1rem; height: 1rem; align-self: center; border: 1px solid rgba(0, 0, 0, .35); border-radius: 2px; }
.get { display: flex; gap: 1rem; white-space: nowrap; }
@media (max-width: 44rem) { li { grid-template-columns: 1.1rem 1fr auto; } li > :nth-child(3) { grid-row: 2; grid-column: 2 / -1; } .order { white-space: normal; max-width: 8rem; text-align: right; } }
</style>
