<script setup lang="ts">
// The rulebook change notes, newest release first. Shown on /changes.
defineProps<{
  releases: Array<{ version: string, released: string, items: string[] }>
}>()
const when = (d: string) => new Date(`${d}T12:00:00Z`).toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric', timeZone: 'UTC' })
</script>

<template>
  <ol class="rels">
    <li v-for="rel in releases" :id="rel.version" :key="rel.version">
      <header>
        <h2 class="h2-sm">{{ rel.version }}</h2>
        <time :datetime="rel.released" class="soft">{{ when(rel.released) }}</time>
      </header>
      <ul class="dots">
        <li v-for="(item, i) in rel.items" :key="i"><RichText :text="item" /></li>
      </ul>
    </li>
  </ol>
</template>

<style scoped>
.rels > li { display: grid; grid-template-columns: 11rem 1fr; gap: .6rem 2rem; padding: 1.8rem 0; }
.rels > li:first-child { padding-top: 0; } .rels > li:last-child { padding-bottom: 0; }
.rels > li + li { border-top: 1px solid var(--rule); }
time { display: block; margin-top: .3rem; }
@media (max-width: 44rem) { .rels > li { grid-template-columns: 1fr; } }
</style>
