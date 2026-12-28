<script setup lang="ts">
// /playtests: both playtest recordings, newest first, plus stills and clips
// from playtest #2 and what changed in between. The copy is
// content/pages/playtests.yml. /playtest-2 and /live redirect here, and the
// full rule changes are their own page (/changes).
import { FLEETS, fleetPage } from '#shared/utils/fleets'

type Playtest = { id: string, title: string, when: string, lead: string, video: string, start?: number, note?: string }
type GalleryItem = { clip?: string, src?: string, alt: string }

const [{ data: page }, { data: home }] = await Promise.all([
  useAsyncData('playtests', () => queryCollection('pages').where('stem', '=', 'pages/playtests').first()),
  useAsyncData('home', () => queryCollection('pages').where('stem', '=', 'pages/home').first())
])

if (!page.value) throw createError({ statusCode: 404, statusMessage: 'Playtests page missing' })

const p = computed(() => page.value!)
const playtests = computed(() => (p.value.playtests ?? []) as Playtest[])
const gallery = computed(() => (p.value.gallery?.items ?? []) as GalleryItem[])

const channelUrl = 'https://www.twitch.tv/cannonsandcoastlines'
const watchUrl = (t: Playtest) => `https://youtu.be/${t.video}${t.start ? `?t=${t.start}` : ''}`

useSeoMeta({
  title: p.value.seo?.title,
  description: p.value.seo?.description,
  ogTitle: p.value.seo?.title,
  ogDescription: p.value.seo?.description,
  ogImage: 'https://cannonsandcoastlines.com/assets/photos/playtest-2/table-wide.jpg'
})

// The changelog used to live at /live#changes and /playtest-2#changes. Those
// redirect here with the fragment kept (a server redirect can't see it), so
// hop the rest of the way.
const route = useRoute()
onMounted(() => {
  if (route.hash === '#changes') navigateTo('/changes', { replace: true })
})
</script>

<template>
  <div>
    <PageHead :title="p.hero.title" :lead="p.hero.lead">
      <nav class="k-strip" aria-label="On this page">
        <a v-for="t in playtests" :key="t.id" :href="`#${t.id}`" class="k-tile">{{ t.title }}</a>
        <NuxtLink to="/changes" class="k-tile">Rule changes</NuxtLink>
      </nav>
    </PageHead>

    <template v-for="(t, i) in playtests" :key="t.id">
      <section :id="t.id" class="wrap sec">
        <div class="intro">
          <div><h2>{{ t.title }}</h2><p class="soft">{{ t.when }}</p></div>
          <p class="lead">{{ t.lead }}</p>
        </div>
        <YouTube :id="t.video" :title="`${t.title} recording`" :start="t.start" big :lazy="i > 0" />
        <p class="under">
          <template v-if="t.note">{{ t.note }} </template>
          Video not loading? <a :href="watchUrl(t)" target="_blank" rel="noopener">Watch it on YouTube</a>.
          The full stream is on <a :href="channelUrl" target="_blank" rel="noopener">Twitch</a>.
        </p>
      </section>

      <!-- After playtest #2: stills and clips from it, then what changed since the first one. -->
      <template v-if="i === 0">
        <section v-if="gallery.length" class="wrap shots">
          <div v-for="g in gallery" :key="g.clip ?? g.src" class="k-frame">
            <LoopClip v-if="g.clip" :src="g.clip" :alt="g.alt" />
            <img v-else :src="g.src" :alt="g.alt" loading="lazy" decoding="async" width="720" height="900">
          </div>
        </section>

        <section class="wrap sec">
          <div class="sheet changed">
            <div>
              <h2 class="h2-sm">{{ p.contents.rulesTitle }}</h2>
              <p>{{ p.contents.rulesLead }}</p>
              <ul class="dots"><RichText v-for="(item, j) in p.contents.rules" :key="j" tag="li" :text="item" /></ul>
              <p>The full rules are in the <a href="/rulebook/pdf/rulebook.pdf" target="_blank">current rulebook</a>, and <NuxtLink to="/changes">here's every change</NuxtLink>.</p>
            </div>
            <div>
              <h2 class="h2-sm">{{ p.contents.kitTitle }}</h2>
              <p>{{ p.contents.kitLead }}</p>
              <ul class="dots"><RichText v-for="(item, j) in p.contents.kit" :key="j" tag="li" :text="item" /></ul>
            </div>
          </div>
          <ul class="ships">
            <li v-for="f in FLEETS" :key="f.id">
              <NuxtLink :to="fleetPage(f)"><img :src="`/assets/images/site/obl-${f.id}.webp?v=2`" alt="" loading="lazy" width="820" height="656">{{ f.name }}</NuxtLink>
            </li>
          </ul>
        </section>
      </template>
    </template>

    <SignupSection v-if="home?.signup" :data="home.signup" />
  </div>
</template>

<style scoped>
.intro { display: grid; grid-template-columns: 1fr 1.5fr; gap: .8rem 3rem; align-items: end; margin-bottom: 1.6rem; } .intro .lead { max-width: 56ch; } .intro .soft { font-size: 1.12rem; margin-top: .3rem; }
.under { margin-top: 1rem; }
.shots { display: grid; grid-template-columns: repeat(6, 1fr); gap: 1rem; margin-top: 2.6rem; } .shots :is(img, video) { width: 100%; height: auto; aspect-ratio: 4 / 5; object-fit: cover; }
.changed { display: grid; grid-template-columns: 1.4fr 1fr; gap: 2.4rem 4rem; } .changed > div > * + * { margin-top: 1rem; }
.ships { display: grid; grid-template-columns: repeat(7, 1fr); gap: 1rem; margin-top: 2.6rem; } .ships a { display: block; text-align: center; text-decoration: none; font-size: 1.08rem; line-height: 1.2; } .ships a:hover { text-decoration: underline; } .ships img { width: 100%; height: auto; }
@media (max-width: 60rem) { .intro, .changed { grid-template-columns: minmax(0, 1fr); } .shots { grid-template-columns: repeat(3, 1fr); } .ships { grid-template-columns: repeat(4, 1fr); } }
@media (max-width: 34rem) { .shots, .ships { grid-template-columns: 1fr 1fr; } }
</style>
