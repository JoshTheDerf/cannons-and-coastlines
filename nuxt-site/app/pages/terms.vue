<script setup lang="ts">
const { data: page } = await useAsyncData('terms', () =>
  queryCollection('prose').path('/prose/terms').first()
)

if (!page.value) throw createError({ statusCode: 404, statusMessage: 'Terms missing' })

useSeoMeta({
  title: page.value.title,
  description: page.value.description
})
</script>

<template>
  <article class="wrap narrow legal-page">
    <div class="sheet legal"><ContentRenderer v-if="page" :value="page" /></div>
  </article>
</template>

<style scoped>
.legal-page { padding-top: 3rem; }
</style>
