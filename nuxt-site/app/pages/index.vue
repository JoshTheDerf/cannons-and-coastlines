<script setup lang="ts">
import { FLEETS } from '#shared/utils/fleets'

const { data: page } = await useAsyncData('home', () =>
  queryCollection('pages').where('stem', '=', 'pages/home').first()
)

if (!page.value) throw createError({ statusCode: 404, statusMessage: 'Home content missing' })

// The home title already leads with the name, so skip the site-wide suffix.
useHead({ titleTemplate: '%s' })

useSeoMeta({
  title: page.value.seo?.title,
  description: page.value.seo?.description,
  ogTitle: page.value.seo?.title,
  ogDescription: page.value.seo?.description,
  ogImage: 'https://cannonsandcoastlines.com/assets/photos/playtest-2/table-wide.jpg',
  twitterCard: 'summary_large_image'
})

const p = computed(() => page.value!)
const baseFleets = FLEETS.filter(f => f.group === 'base')
const addonFleets = FLEETS.filter(f => f.group === 'addon')

// What all the add-ons cost together, once every one of them is on sale.
const { data: sets } = await useFleetSets()
const addonTotal = computed(() => {
  const mine = addonFleets.map(f => sets.value?.all.find(s => s.id === f.set))
  return mine.every(s => s?.purchasable) ? mine.reduce((n, s) => n + (s!.priceUsd ?? 0), 0) : 0
})

// The frigate's gun really fires: the ball starts at its muzzle and flies along the barrel to the Corsair.
const ball = ref<HTMLElement | null>(null)
const target = ref<HTMLElement | null>(null)
const hits = ref(0)
let flying = false
function fire() {
  const b = ball.value, t = target.value
  if (flying || !b || !t) return
  const a = b.getBoundingClientRect(), z = t.getBoundingClientRect()
  const x = z.left + z.width * .46 - a.left - a.width / 2, y = z.top + z.height * .52 - a.top - a.height / 2
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches
  flying = true
  const done = () => {
    hits.value++
    flying = false
    if (!still) t.animate([{ rotate: '0deg' }, { rotate: '5deg' }, { rotate: '-3deg' }, { rotate: '0deg' }], { duration: 420, easing: 'ease-out' })
  }
  if (still) return done()
  b.animate([
    { transform: 'none', opacity: 1 },
    { transform: `translate(${x / 2}px, ${y / 2 - Math.hypot(x, y) * .06}px) scale(1.15)`, opacity: 1, offset: .5, easing: 'linear' },
    { transform: `translate(${x}px, ${y}px)`, opacity: 1 }
  ], { duration: 520, easing: 'linear' }).onfinish = done
}
const pic = (n: string) => `/assets/images/site/${n}.webp?v=2`
</script>

<template>
  <div class="home">
    <section class="hero">
      <div class="words">
        <h1><span class="sr-only">Cannons &amp; Coastlines</span><span class="k-word" aria-hidden="true" /></h1>
        <p class="tag">{{ p.hero.tagline }}</p>
        <p class="lead">{{ p.hero.description }}</p>
        <ul class="nums">
          <li v-for="[n, l] in p.hero.facts" :key="l"><span class="k-coin">{{ n }}</span>{{ l }}</li>
        </ul>
        <div class="row go">
          <KitBtn :to="p.hero.actions[0].to">{{ p.hero.actions[0].label }}</KitBtn>
          <NuxtLink :to="p.hero.actions[1].to">{{ p.hero.actions[1].label }}</NuxtLink>
        </div>
      </div>
      <div class="sea" aria-hidden="true">
        <img class="s isle" :src="pic('look-island-queens')" alt="">
        <img class="s rock" :src="pic('look-rock')" alt="" loading="lazy" width="700" height="700">
        <img class="s reef" :src="pic('look-reef')" alt="" loading="lazy" width="700" height="700">
        <div class="duel">
          <img ref="target" class="s c1" :src="pic('lor-corsairs')" alt="">
          <img class="s q1" :src="pic('obr-queens-fleet')" alt="" fetchpriority="high">
          <span ref="ball" class="s ball" />
        </div>
      </div>
      <button class="fire" type="button" @click="fire">
        <img :src="pic('part-coin-skilled-gunner')" alt="" width="96" height="96">
        <span aria-live="polite">{{ hits ? `${hits} ${hits === 1 ? 'hit' : 'hits'}` : 'Fire' }}</span>
      </button>
    </section>

    <section id="what-it-is" class="wrap sec print">
      <h2>{{ p.intro.title }}</h2>
      <picture>
        <source media="(max-width: 700px)" :srcset="pic('knoll-queens-fleet-tall')">
        <img :src="pic('knoll-queens-fleet')" :alt="p.intro.alt" width="1800" height="660" loading="lazy">
      </picture>
      <div class="two">
        <RichText v-for="(t, i) in p.intro.paragraphs" :key="i" tag="p" :text="t" />
      </div>
    </section>

    <section class="wrap sec shoot">
      <div>
        <h2>{{ p.intro.cannon.title }}</h2>
        <div class="stack">
          <RichText v-for="(t, i) in p.intro.cannon.paragraphs" :key="i" tag="p" :text="t" />
          <p><a :href="p.intro.reel.url" target="_blank" rel="noopener">{{ p.intro.reel.label }}</a></p>
        </div>
      </div>
      <div v-for="c in p.intro.cannon.clips" :key="c.clip" class="k-frame"><LoopClip :src="c.clip" :alt="c.alt" /></div>
    </section>

    <figure class="photo">
      <img :src="pic('table-wide')" :srcset="`${pic('table-wide-sm')} 1000w, ${pic('table-wide')} 1600w`" sizes="104vw" alt="Six people around a table covered in a sea cloth, with ships, islands and rocks all over it." width="1600" height="836" loading="lazy">
    </figure>

    <section id="how-to-play" class="wrap sec how">
      <h2>{{ p.howToPlay.title }}</h2>
      <p class="lead">{{ p.howToPlay.lead }}</p>
      <ol>
        <li v-for="(step, n) in p.howToPlay.steps" :key="step.title" class="st" :class="[`st${n + 1}`, { cards: step.actions, coins: step.coins }]">
          <div class="say">
            <h3><span class="k-coin" aria-hidden="true">{{ n + 1 }}</span>{{ step.title }}</h3>
            <RichText v-for="(t, i) in step.body" :key="i" tag="p" :text="t" />
            <RichText v-if="step.note && !step.actions && !step.coins" tag="p" :text="step.note" />
          </div>

          <div v-if="step.actions" class="k-frame acts">
            <div v-for="a in step.actions" :key="a.name" class="on-paper"><img :src="a.picture" loading="lazy" alt="" width="1200" height="900"><p><b>{{ a.name }}.</b> {{ a.body }}</p></div>
          </div>
          <ul v-else-if="step.coins" class="pouch">
            <li v-for="c in step.coins" :key="c.name"><img :src="pic(`part-${c.image.split('/').pop().replace('.webp', '')}`)" loading="lazy" alt="" width="420" height="420"><p><b>{{ c.name }}</b>{{ c.body }}</p></li>
          </ul>
          <div v-else class="pics" :class="{ pair: step.clip }">
            <div class="k-frame"><img :src="step.picture.src" loading="lazy" :alt="step.picture.alt" width="1200" height="900"></div>
            <div v-if="step.clip" class="k-frame"><LoopClip :src="step.clip.clip" :alt="step.clip.alt" /></div>
          </div>
          <RichText v-if="step.note && (step.actions || step.coins)" tag="p" :text="step.note" class="note" />
        </li>
      </ol>

      <div class="book">
        <p class="lead">{{ p.howToPlay.outro }}</p>
        <div class="row">
          <KitBtn :to="p.howToPlay.rulebook[0].href" external new-tab>{{ p.howToPlay.rulebook[0].label }}</KitBtn>
          <KitBtn v-for="r in p.howToPlay.rulebook.slice(1)" :key="r.href" tile :to="r.href" external new-tab>{{ r.label }}</KitBtn>
        </div>
        <p class="soft">Rulebook {{ p.howToPlay.version }}. <NuxtLink :to="p.howToPlay.changesHref">What changed</NuxtLink></p>
      </div>
    </section>

    <section id="fleets" class="wrap sec">
      <h2>{{ p.fleets.title }}</h2>
      <p class="lead">{{ p.fleets.lead }}</p>
      <ul class="fleets foes"><FleetPiece v-for="(f, i) in baseFleets" :key="f.id" :fleet="f" :side="i ? 'obr' : 'lor'" /></ul>
      <h2 class="more h2-sm">{{ p.fleets.addonsTitle }}</h2>
      <p class="lead">{{ p.fleets.addonsLead }}</p>
      <ul class="fleets three">
        <FleetPiece v-for="f in addonFleets" :key="f.id" :fleet="f" />
        <li v-if="addonTotal" class="all">
          <h3><NuxtLink to="/shop/all-fleets">Every fleet at once</NuxtLink></h3>
          <p>All five add-ons in one zip with the base set, and one print list for the lot.</p>
          <NuxtLink to="/shop/all-fleets" class="k-price"><span class="k-coin">{{ formatPrice(addonTotal) }}</span><span class="t">See the set</span></NuxtLink>
        </li>
      </ul>

      <h2 class="more h2-sm">{{ p.fleets.gallery.title }}</h2>
      <p class="lead">{{ p.fleets.gallery.lead }}</p>
      <div class="shots">
        <div v-for="g in p.fleets.gallery.photos" :key="g.src" class="k-frame"><img :src="g.src" :alt="g.alt" loading="lazy" decoding="async" width="720" height="900"></div>
      </div>
    </section>

    <section v-if="p.playOnline" id="play-online" class="wrap sec online">
      <div>
        <h2>{{ p.playOnline.title }}</h2>
        <p class="lead">{{ p.playOnline.lead }}</p>
        <div class="row">
          <KitBtn :to="p.playOnline.actions[0].to" external new-tab>{{ p.playOnline.actions[0].label }}</KitBtn>
          <KitBtn tile :to="p.playOnline.actions[1].to" external new-tab>{{ p.playOnline.actions[1].label }}</KitBtn>
        </div>
      </div>
      <div class="screens">
        <div v-for="s in p.playOnline.shots" :key="s.src" class="k-frame"><img :src="s.src" :alt="s.alt" loading="lazy" decoding="async" width="980" height="735"></div>
      </div>
    </section>

    <section id="videos" class="wrap sec">
      <h2>{{ p.videos.title }}</h2>
      <p class="lead">{{ p.videos.lead }}</p>
      <div class="vids">
        <YouTube class="main" v-bind="p.videos.main" big lazy />
        <figure v-for="v in p.videos.more" :key="v.id"><YouTube v-bind="v" lazy /><figcaption>{{ v.title }}</figcaption></figure>
      </div>
      <p v-if="p.videos.page" class="after"><NuxtLink :to="p.videos.page.to">{{ p.videos.page.label }}</NuxtLink></p>
    </section>

    <SignupSection :data="p.signup" />

    <section id="about" class="wrap sec about">
      <div>
        <h2>{{ p.about.title }}</h2>
        <div class="stack"><RichText v-for="(t, i) in p.about.paragraphs" :key="i" tag="p" :text="t" /></div>
      </div>
      <figure><YouTube v-bind="p.about.video" lazy /><figcaption>{{ p.about.video.title }}</figcaption></figure>
    </section>
  </div>
</template>

<style scoped>
.home img { height: auto; }
.home .sec { padding-top: clamp(4rem, 7.5vw, 7rem); }
.home .stack, .home .stack > :deep(p) { font-size: 1.2rem; }

.hero { position: relative; min-height: min(56rem, 100svh - 5rem); display: grid; align-items: center; padding: 2rem max(1.25rem, 50vw - 39rem) 5rem; }
.words { position: relative; z-index: 3; width: min(33rem, 100%); }
.k-word { width: min(40rem, 88vw); }
.tag { margin-top: 1rem; font-size: 1.3rem; }
.hero .lead { margin-top: 1rem; font-size: clamp(1.45rem, 2.1vw, 1.85rem); line-height: 1.28; max-width: 25ch; }
.nums { display: flex; gap: 1.5rem; margin-top: 1.8rem; font-size: 1.1rem; }
.nums li { display: grid; justify-items: center; gap: .55rem; } .nums .k-coin { width: 5.4rem; font: 400 1.6rem var(--font-display); }
.go { margin-top: 1.8rem; font-size: 1.2rem; } .go .k-flag { min-height: 4.3rem; font-size: 1.35rem; padding-inline: 2rem 2.9rem; --tail: 1.15rem; }
.sea { position: absolute; inset: 0; max-width: 100rem; margin: auto; }
.s { position: absolute; height: auto; }
.isle { width: 25%; left: 69%; top: 60%; } .rock { width: 9%; left: 48%; top: 22%; } .reef { width: 10%; left: 57%; top: 82%; }
/* The two ships are placed in one box that keeps its shape, so the frigate's gun lines up with the Corsair at any size. */
.duel { position: absolute; left: 34%; top: 9%; width: 67%; aspect-ratio: 1717 / 1041; } .duel .s { width: 58.24%; } .q1 { right: 0; top: 0; } .c1 { left: 0; bottom: 0; }
.duel .ball { width: 1rem; height: 1rem; left: 59.4%; top: 37.8%; margin: -.5rem; border-radius: 50%; background: #83e04e; opacity: 0; }
.fire { position: absolute; z-index: 4; right: max(1.25rem, 50vw - 39rem); bottom: 3.5rem; display: grid; justify-items: center; border: 0; background: none; color: inherit; font: 400 1.8rem/1 var(--font-display); }
.fire img { width: 6rem; } .fire:hover img { filter: brightness(.92); }

.print img { width: 100%; margin: 2rem 0 1.6rem; }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem 4rem; font-size: 1.2rem; }
.shoot { display: grid; grid-template-columns: 1.35fr 1fr 1fr; gap: 2.2rem; align-items: center; } .shoot h2 { margin-bottom: 1rem; }
.shoot video { width: 100%; aspect-ratio: 5 / 6; object-fit: cover; }
.photo { margin-top: 5rem; transform: rotate(-1.2deg) scale(1.03); } .photo img { width: 100%; max-height: 80vh; object-fit: cover; object-position: 50% 70%; border-block: 10px solid var(--white); }

.how ol { display: grid; gap: clamp(3.5rem, 6.5vw, 6rem); margin-top: 2.6rem; }
.st { display: grid; gap: 1.8rem clamp(2rem, 4.5vw, 4.5rem); align-items: center; grid-template-columns: 1fr 1.35fr; }
.st3 { grid-template-columns: 1.55fr 1fr; } .st3 .say { order: 2; }
.st5 { width: 92%; }
.say h3 { display: flex; align-items: center; gap: 1rem; font-size: clamp(2.1rem, 3vw, 2.6rem); } .say .k-coin { width: 4rem; font: 400 2.1rem var(--font-display); }
.say p { margin-top: .8rem; font-size: 1.2rem; max-width: 46ch; }
.st.cards, .st.coins { grid-template-columns: 1fr; gap: 1.5rem; } .cards .say p, .coins .say p { max-width: 62ch; }
.acts { display: grid; grid-template-columns: repeat(3, 1fr); gap: 7px; } .acts > div { background: var(--white); border-radius: 3px; overflow: hidden; }
.acts img { width: 100%; aspect-ratio: 5 / 4; object-fit: cover; } .acts p { padding: .9rem 1.1rem 1.1rem; font-size: 1.12rem; }
.note { font-size: 1.2rem; }
.pics.pair { display: grid; grid-template-columns: 1.5fr 1fr; gap: 1.2rem; align-items: center; } .pair video { width: 100%; aspect-ratio: 4 / 5; object-fit: cover; }
.pouch { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.8rem 2rem; } .pouch li { display: flex; align-items: center; gap: 1rem; } .pouch img { width: 6.2rem; flex: none; } .pouch b { display: block; font-size: 1.2rem; line-height: 1.2; }
.book { margin-top: 4.5rem; display: grid; gap: 1.2rem; }

.fleets { display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem 4rem; margin-top: 1rem; }
@media (min-width: 44.01rem) { .foes > :first-child :deep(.ship) { translate: 0 2rem; } .foes > :last-child :deep(.ship) { translate: 0 -3.5rem; } }
.three { grid-template-columns: repeat(3, 1fr); gap: 1.5rem 3rem; }
.all { align-self: end; padding-bottom: .2rem; } .all h3 { font-size: clamp(2.1rem, 3vw, 2.6rem); } .all p { margin: .5rem 0 1rem; font-size: 1.18rem; }
.more { margin-top: 5rem; }
.shots { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.3rem; margin-top: 1.6rem; } .shots img { aspect-ratio: 4 / 5; object-fit: cover; }

.online { display: grid; grid-template-columns: 1fr 1.5fr; gap: 2.5rem 4rem; align-items: center; } .online .row { margin-top: 1.5rem; }
.screens { display: grid; grid-template-columns: 1.6fr 1fr; gap: 1rem; align-items: end; }

.vids { display: grid; grid-template-columns: repeat(5, 1fr); gap: 1.6rem 1.2rem; margin-top: 1.8rem; } .vids .main { grid-column: 1 / -1; } .vids .main :deep(> *) { aspect-ratio: 2 / 1; }
figcaption { margin-top: .5rem; line-height: 1.3; } .after { margin-top: 1.4rem; font-size: 1.15rem; }
.about { display: grid; grid-template-columns: 1.25fr 1fr; gap: 3rem 4.5rem; align-items: center; } .about .stack { margin-top: 1rem; }

@media (max-width: 62rem) {
  .hero { display: block; min-height: 0; padding: 2rem 1.25rem 0; } .sea { position: relative; height: 104vw; max-height: 46rem; margin: -1rem -1.25rem 0; }
  .duel { left: -3%; top: 4%; width: 106%; } .isle { width: 42%; left: 26%; top: 58%; } .rock, .reef { display: none; }
  .fire { right: 1.25rem; bottom: 1rem; } .nums { gap: 1rem; justify-content: space-between; max-width: 26rem; } .nums .k-coin { width: 5rem; font-size: 1.45rem; }
  .shoot { grid-template-columns: 1fr 1fr; gap: 1.2rem; } .shoot > :first-child { grid-column: 1 / -1; }
  .st, .st3, .online, .about, .two { grid-template-columns: minmax(0, 1fr); } .st5 { width: 100%; } .st3 .say { order: 0; }
  .pouch { grid-template-columns: 1fr 1fr; } .vids { grid-template-columns: 1fr 1fr; } .fleets { grid-template-columns: 1fr 1fr; gap: 1.5rem 2rem; }
}
@media (max-width: 21rem) { .nums .k-coin { width: 4.2rem; font-size: 1.2rem; } .nums { gap: .5rem; } }
@media (max-width: 44rem) {
  .acts, .pouch, .fleets { grid-template-columns: minmax(0, 1fr); } .pouch { gap: .9rem; } .pouch img { width: 5rem; } .fleets { gap: 2.6rem; }
  .shots { grid-template-columns: 1fr 1fr; gap: .8rem; } .shots > :first-child { grid-column: 1 / -1; } .shots > :first-child img { aspect-ratio: 1; }
  .vids .main :deep(> *) { aspect-ratio: 16 / 9; } .photo img { height: 70vw; } .photo { margin-top: 3.5rem; }
  .book .k-tile { flex: 1 1 100%; }
}
</style>
