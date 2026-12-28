<script setup lang="ts">
const props = defineProps<{ error: { statusCode?: number } }>()
const missing = computed(() => props.error.statusCode === 404)
useSeoMeta({ title: () => missing.value ? 'Page not found' : 'Something went wrong', robots: 'noindex' })
</script>

<template>
  <NuxtLayout>
    <PageHead :title="missing ? 'There\'s nothing here' : 'Something went wrong'" :lead="missing ? 'This page has moved, or the link is wrong.' : 'Try loading the page again. If it keeps happening, let me know on Discord.'" :pics="['look-reef']">
      <KitBtn @click="clearError({ redirect: '/' })">Go to the home page</KitBtn>
    </PageHead>
  </NuxtLayout>
</template>
