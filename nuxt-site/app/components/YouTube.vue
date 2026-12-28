<script setup lang="ts">
// A video as its still picture. YouTube's player only loads when somebody presses play.
const props = defineProps<{ id: string, title: string, start?: number, lazy?: boolean, big?: boolean }>()
const on = ref(false)
const frame = ref<HTMLIFrameElement | null>(null)
const src = computed(() => `https://www.youtube.com/embed/${props.id}?autoplay=1${props.start ? `&start=${props.start}` : ''}`)
async function play() {
  on.value = true
  await nextTick()
  frame.value?.focus()
}
</script>

<template>
  <div class="k-frame yt">
    <iframe v-if="on" ref="frame" :src="src" :title="title" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen />
    <a v-else :href="`https://youtu.be/${id}${start ? `?t=${start}` : ''}`" :aria-label="`Play ${title}`" @click.prevent="play">
      <img :src="`https://i.ytimg.com/vi/${id}/${big ? 'maxresdefault' : 'hqdefault'}.jpg`" alt="" width="480" height="360" :loading="lazy ? 'lazy' : undefined" referrerpolicy="no-referrer">
      <span class="k-tile" aria-hidden="true">Play</span>
    </a>
  </div>
</template>

<style scoped>
.yt > * { display: block; position: relative; width: 100%; aspect-ratio: 16 / 9; border: 0; border-radius: 3px; overflow: hidden; background: #0d1b2c; }
.yt img { width: 100%; height: 100%; object-fit: cover; }
.yt .k-tile { position: absolute; left: .7rem; bottom: .7rem; }
.yt a:hover .k-tile { background: #e9e2d0; }
</style>
