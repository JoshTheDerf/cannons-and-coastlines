<script setup lang="ts">
// /changes: what each rulebook update changed, newest first. The notes are
// content/pages/changes.yml. Old /playtest-2#changes links (and in-app
// /live#changes) end up here (see playtests.vue and live.vue).
const { data: page } = await useAsyncData('changes', () =>
  queryCollection('pages').where('stem', '=', 'pages/changes').first()
)

if (!page.value) throw createError({ statusCode: 404, statusMessage: 'Rule changes missing' })

const p = computed(() => page.value!)

useSeoMeta({
  title: p.value.seo?.title,
  description: p.value.seo?.description,
  ogTitle: p.value.seo?.title,
  ogDescription: p.value.seo?.description
})
</script>

<template>
  <div>
    <PageHead :title="p.changelog.title" :lead="p.changelog.description">
      <p class="row">
        <a href="/rulebook/pdf/rulebook.pdf" target="_blank">Current rulebook (PDF)</a>
        <NuxtLink to="/playtests">Playtest recordings</NuxtLink>
      </p>
    </PageHead>
    <section class="wrap"><div class="sheet notes"><ChangelogList :releases="p.changelog.releases" /></div></section>
  </div>
</template>

<style scoped>
.notes { margin-top: 2.4rem; }
</style>
