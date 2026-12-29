<script setup lang="ts">
// The home page's sea: a picture of two ships that turns into a small battle
// (lib/heroGame.ts) once the page has finished loading. It plays itself until
// someone clicks, taps or presses a key, and then the white ship is theirs. With
// reduced motion, data saver or a weak device it stays a picture until
// someone presses the button.
import type { HeroEvent, HeroGame, HeroOptions } from '~/lib/heroGame'

const props = defineProps<{ words: Record<string, any> }>()

const sea = ref<HTMLElement | null>(null)
const stage = ref<HTMLElement | null>(null)
const live = ref(false)
const loading = ref(false)
const busy = ref(false)
const over = ref(false)
const manual = ref(false)
const none = ref(false)
const said = ref('')
const good = ref(true)
const played = ref(false)
const auto = ref(false)
const held = ref(false)

let game: HeroGame | null = null
let fireNext = false
let gone = false
const wide = '(min-width: 62.01rem)'

const label = computed(() => (over.value ? props.words.again : manual.value && !live.value ? props.words.play : props.words.fire))

function onEvent(e: HeroEvent) {
  if (e.type === 'busy') {
    busy.value = e.busy
    if (e.busy) { if (played.value) said.value = ''; played.value = true }
  }
  if (e.type === 'reset') { over.value = false; said.value = '' }
  if (e.type === 'aim') good.value = e.good
  if (e.type === 'over') over.value = true
  if (e.type === 'auto') {
    auto.value = e.auto
    played.value = over.value = busy.value = false
    said.value = e.auto ? '' : props.words.yours
    if (e.auto && held.value) game?.hold(true)
  }
  if (e.type === 'tooSlow') held.value = true
  if (e.type === 'shot') said.value = props.words[e.by][e.what]
}

async function start() {
  if (game || loading.value || !sea.value || !stage.value) return
  loading.value = true
  try {
    const { createHeroGame } = await import('~/lib/heroGame')
    const opts: HeroOptions = { layout: matchMedia(wide).matches ? 'wide' : 'tall', stage: stage.value, still: matchMedia('(prefers-reduced-motion: reduce)').matches, auto: !manual.value, held: held.value, onEvent }
    const g = await createHeroGame(sea.value, opts)
    if (gone) return g.destroy()
    game = g
    auto.value = opts.auto
    if (import.meta.dev) (window as any).heroGame = g
    live.value = true
    if (fireNext && !manual.value) g.fire()
  } catch (err) {
    console.warn('The hero game did not start', err)
    none.value = true
  } finally {
    loading.value = false
    fireNext = false
  }
}

function press() {
  if (!game) { fireNext = true; start(); return }
  if (over.value) game.reset()
  else game.fire()
}

// Anyone can stop things that move by themselves, and it stays stopped
// while they look round the site.
const KEY = 'hero-still'
function hold(v: boolean, keep = true) {
  held.value = v
  game?.hold(v)
  if (keep) try { sessionStorage.setItem(KEY, v ? '1' : '') } catch { /* no storage */ }
}
let less: MediaQueryList | null = null
const onLess = () => { if (less?.matches) hold(true, false) }

function onKey(e: KeyboardEvent) {
  if (!game || e.target !== sea.value || e.altKey || e.ctrlKey || e.metaKey) return
  const k = e.key
  if (k === 'ArrowLeft' || k === 'ArrowRight') game.steer((k === 'ArrowLeft' ? -1 : 1) * Math.PI / 12)
  else if (k === 'Enter') { if (over.value) game.reset(); else game.go() }
  else if (k === ' ') press()
  else return
  e.preventDefault()
}

// The two layouts put the ships in different places, so crossing the
// breakpoint (a tablet turned round) deals the table again.
let mq: MediaQueryList | null = null
function relayout() {
  if (!game) return
  game.destroy()
  game = null
  live.value = over.value = busy.value = played.value = false
  said.value = ''
  start()
}

let sight: IntersectionObserver | null = null
onMounted(async () => {
  const { canPlay } = await import('~/lib/heroCheck')
  const can = canPlay()
  if (can === 'no') { none.value = true; return }
  mq = matchMedia(wide)
  mq.addEventListener('change', relayout)
  if (can === 'ask') { manual.value = true; return }
  try { held.value = !!sessionStorage.getItem(KEY) } catch { /* no storage */ }
  less = matchMedia('(prefers-reduced-motion: reduce)')
  less.addEventListener('change', onLess)
  const whenIdle = () => {
    const idle = window.requestIdleCallback ?? ((f: () => void) => setTimeout(f, 300))
    idle(() => {
      if (gone || !sea.value) return
      sight = new IntersectionObserver(([e]) => { if (e?.isIntersecting) { sight?.disconnect(); start() } })
      sight.observe(sea.value)
    }, { timeout: 2500 })
  }
  if (document.readyState === 'complete') whenIdle()
  else window.addEventListener('load', whenIdle, { once: true })
})
onBeforeUnmount(() => {
  gone = true
  sight?.disconnect()
  mq?.removeEventListener('change', relayout)
  less?.removeEventListener('change', onLess)
  game?.destroy()
  game = null
})

const pic = (n: string) => `/assets/images/site/${n}.webp?v=2`
</script>

<template>
  <div class="game" :class="{ live }">
    <div
      ref="sea" class="sea" :tabindex="live ? 0 : undefined" :role="live ? 'application' : undefined"
      :aria-label="live ? words.label : undefined" @keydown="onKey"
    >
      <div ref="stage" class="stage">
        <picture>
          <source media="(max-width: 62rem)" :srcset="pic('hero-tall')" width="900" height="1000">
          <img :src="pic('hero-wide')" :alt="words.alt" width="1500" height="1000" fetchpriority="high">
        </picture>
      </div>
    </div>
    <div class="deck">
      <div class="say">
        <p class="now" aria-live="polite">{{ said }}</p>
        <p v-if="live && played && !busy && !over && !good">{{ words.noShot }}</p>
        <p v-if="live && !played" class="hint"><span class="mouse">{{ words.hint }}</span><span class="touch">{{ words.hintTouch }}</span></p>
        <p class="more">
          <button v-if="live && auto" class="hold" type="button" @click="hold(!held)">{{ held ? words.resume : words.pause }}</button>
          <a :href="words.full.to">{{ words.full.label }}</a>
        </p>
      </div>
      <button v-if="!none" class="fire" type="button" :aria-disabled="busy || undefined" :aria-busy="(loading && manual) || undefined" @click="press">
        <img src="/assets/images/site/part-coin-skilled-gunner.webp?v=2" alt="" width="96" height="96">
        <span>{{ label }}</span>
      </button>
    </div>
  </div>
</template>

<style scoped>
.sea { position: absolute; inset: 0; outline-offset: -6px; }
.sea :deep(canvas) { position: absolute; inset: 0; width: 100%; height: 100%; animation: in .35s; -webkit-mask: linear-gradient(transparent, #000 1.5rem calc(100% - 1.5rem), transparent); mask: linear-gradient(transparent, #000 1.5rem calc(100% - 1.5rem), transparent); }
@keyframes in { from { opacity: 0; } }
.stage { position: absolute; right: max(0rem, 50vw - 50rem); bottom: 4.6rem; height: min(100% - 8.5rem, 40vw, 46rem); aspect-ratio: 3 / 2; pointer-events: none; }
.stage img { display: block; width: 100%; height: 100%; transition: opacity .15s .35s; }
.live .stage img { opacity: 0; }

.deck { position: absolute; z-index: 4; right: max(1.25rem, 50vw - 39rem); bottom: 1.2rem; display: flex; align-items: flex-end; gap: 1.6rem; pointer-events: none; }
.deck a, .deck button { pointer-events: auto; }
.say { display: grid; align-content: end; padding-bottom: 1.2rem; text-align: right; font-size: 1.1rem; line-height: 1.35; } .now { font-weight: 700; font-size: 1.25rem; }
.more { display: flex; justify-content: flex-end; gap: 1.4rem; }
.hold { position: relative; border: 0; padding: 0; background: none; color: inherit; font: inherit; text-decoration: underline; text-underline-offset: .18em; } .hold::after { content: ''; position: absolute; inset: -.7rem -.6rem; }
.fire { flex: none; display: grid; justify-items: center; min-width: 6rem; border: 0; padding: 0; background: none; color: inherit; font: 400 1.8rem/1 var(--font-display); }
.fire img { width: 5.4rem; transition: opacity .15s; } .fire:hover img { filter: brightness(.92); }
.fire[aria-disabled] { cursor: default; } .fire[aria-disabled] img { opacity: .55; }
.touch { display: none; }
@media (hover: none) { .touch { display: inline; } .mouse { display: none; } }

@media (max-width: 62rem) {
  .game { position: relative; margin: 0 -1.25rem; }
  .sea { position: relative; inset: auto; height: min(112vw, 46rem); }
  .stage { right: auto; left: 50%; bottom: 0; translate: -50% 0; height: 100%; aspect-ratio: 9 / 10; }
  .deck { position: relative; right: auto; bottom: auto; margin: -.6rem 1.25rem 0; justify-content: space-between; }
  .say { text-align: left; min-height: 7rem; padding-bottom: .3rem; }
  .more { justify-content: flex-start; } .hold { order: 1; }
}
</style>
