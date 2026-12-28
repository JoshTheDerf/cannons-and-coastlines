<script setup lang="ts">
// A small "open in CubbySlicer" link for a print list row. Renders
// nothing without a URL (a paid file on a list opened without an order key).
defineProps<{ to: string | null }>()
</script>

<template>
  <a v-if="to" :href="to" target="_blank" rel="noopener" aria-label="Open in CubbySlicer" title="Open in CubbySlicer">slice it</a>
</template>
