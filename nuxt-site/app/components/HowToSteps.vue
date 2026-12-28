<script setup lang="ts">
// The numbered "How to do it" at the top of a print list (print-lists.yml
// `howTo`, links filled in by usePrintList).
defineProps<{ title: string, steps: string[] }>()
</script>

<template>
  <div class="sheet">
    <h2 class="h2-sm">{{ title }}</h2>
    <ol class="steps">
      <li v-for="(step, i) in steps" :key="i"><span class="k-coin" aria-hidden="true">{{ i + 1 }}</span><RichText :text="step" /></li>
    </ol>
  </div>
</template>

<style scoped>
.steps { margin-top: 1.2rem; }
</style>
