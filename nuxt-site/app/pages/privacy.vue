<script setup lang="ts">
const { data: page } = await useAsyncData('privacy', () =>
  queryCollection('prose').path('/prose/privacy').first()
)

if (!page.value) throw createError({ statusCode: 404, statusMessage: 'Privacy policy missing' })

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
