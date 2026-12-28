<script setup lang="ts">
// Kit's email form. Its script puts the form next to its own <script> tag, so the tag has to be added here once the page is up.
const props = defineProps<{ uid: string, src: string }>()
const el = ref<HTMLElement | null>(null)
onMounted(() => {
  const s = document.createElement('script')
  s.async = true
  s.dataset.uid = props.uid
  s.src = props.src
  el.value?.appendChild(s)
})
</script>

<template>
  <div ref="el" class="k-signup" />
</template>
