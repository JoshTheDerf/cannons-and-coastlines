<script setup lang="ts">
// Every button and button-like link on the site. The default is the flag, for the one main thing to do somewhere.
// `tile` is for everything else.
const props = defineProps<{ to?: string, external?: boolean, newTab?: boolean, tile?: boolean, small?: boolean, wide?: boolean, loading?: boolean, disabled?: boolean }>()
const Link = resolveComponent('NuxtLink')
const cls = computed(() => [props.tile ? 'k-tile' : 'k-flag', { sm: props.small, wide: props.wide }])
</script>

<template>
  <a v-if="to && external" :href="to" :target="newTab ? '_blank' : undefined" :rel="newTab ? 'noopener' : undefined" :class="cls"><slot /></a>
  <component :is="Link" v-else-if="to" :to="to" :target="newTab ? '_blank' : undefined" :rel="newTab ? 'noopener' : undefined" :class="cls"><slot /></component>
  <button v-else type="button" :class="cls" :disabled="disabled || loading" :aria-busy="loading || undefined">
    <span v-if="loading" class="k-wheel" aria-hidden="true" /><slot />
  </button>
</template>

<style scoped>
.k-wheel { margin-right: .6rem; }
</style>
