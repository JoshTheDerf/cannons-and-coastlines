<script setup lang="ts">
defineProps<{
  data: {
    blurb: string
    columns: Array<{ title: string, links: Array<{ label: string, to: string, external?: boolean }> }>
    social: Array<{ label: string, to: string }>
    by?: string
    license: string
    licenseUrl: string
  }
}>()
</script>

<!-- The edge of the table -->
<template>
  <footer class="foot">
    <div class="wrap">
      <div class="who">
        <span class="k-word" role="img" aria-label="Cannons &amp; Coastlines" />
        <p>{{ data.blurb }}</p>
      </div>
      <div v-for="col in data.columns" :key="col.title">
        <h2>{{ col.title }}</h2>
        <ul>
          <li v-for="l in col.links" :key="l.label">
            <a v-if="l.external" :href="l.to" target="_blank" rel="noopener">{{ l.label }}</a>
            <NuxtLink v-else :to="l.to">{{ l.label }}</NuxtLink>
          </li>
        </ul>
      </div>
      <p class="legal-line">
        {{ data.license.replace('CC BY-NC-SA 4.0.', '') }}
        <a :href="data.licenseUrl" target="_blank" rel="noopener">CC BY-NC-SA 4.0</a>.
        <span v-if="data.by" class="by">{{ data.by }}</span>
      </p>
    </div>
  </footer>
</template>

<style scoped>
.foot { background: var(--wood); color: var(--white); padding: 3rem 0 2.2rem; margin-top: var(--gap); }
.foot .wrap { display: grid; grid-template-columns: 1.7fr repeat(3, 1fr); gap: 2.2rem 2.5rem; }
.k-word { width: min(22rem, 100%); }
.who p { margin-top: 1.1rem; max-width: 34ch; }
h2 { font-size: 1.75rem; margin-bottom: .5rem; }
ul a { display: inline-block; padding: .2rem 0; text-decoration: none; } ul a:hover { text-decoration: underline; }
.legal-line { grid-column: 1 / -1; padding-top: 1.2rem; border-top: 1px solid rgba(251, 248, 240, .25); }
.by { float: right; margin-left: 1.5rem; font-size: .85em; opacity: .75; }
@media (max-width: 56rem) { .foot .wrap { grid-template-columns: 1fr 1fr; } .who { grid-column: 1 / -1; } }
@media (max-width: 30rem) { .foot .wrap { grid-template-columns: 1.15fr 1fr; column-gap: 1.2rem; } }
</style>
