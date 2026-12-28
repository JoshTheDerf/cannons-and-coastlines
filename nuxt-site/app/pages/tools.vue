<script setup lang="ts">
// /tools: CubbyCAD and CubbySlicer. Copy is content/pages/tools.yml.

const { data: page } = await useAsyncData('tools', () =>
  queryCollection('pages').where('stem', '=', 'pages/tools').first()
)

if (!page.value) throw createError({ statusCode: 404, statusMessage: 'Tools content missing' })

useSeoMeta({
  title: page.value.seo?.title,
  description: page.value.seo?.description
})

const p = computed(() => page.value!)

type Shot = { src: string, alt: string, caption?: string }
type Tool = {
  id: string, name: string, url: string, lead: string, note?: string
  shots: Shot[]
  features: { title: string, body: string }[]
  links: { label: string, to: string }[]
}

const tools = computed(() => (p.value.tools?.items ?? []) as Tool[])
</script>

<template>
  <div>
    <PageHead :title="p.hero.title" :lead="p.hero.intro">
      <nav class="k-strip" aria-label="Tools"><a v-for="t in tools" :key="t.id" :href="`#${t.id}`" class="k-tile">{{ t.name }}</a></nav>
    </PageHead>

    <!-- Why -->
    <section class="wrap sec why">
      <h2 class="h2-sm">{{ p.intro.title }}</h2>
      <div class="stack measure"><RichText v-for="(para, i) in p.intro.paragraphs" :key="i" tag="p" :text="para" /></div>
    </section>

    <!-- One section per app -->
    <section v-for="t in tools" :id="t.id" :key="t.id" class="wrap sec">
      <h2>{{ t.name }}</h2>
      <p class="lead">{{ t.lead }}</p>
      <div class="app">
        <div class="shots" :class="{ one: t.shots.length === 1 }">
          <figure v-for="s in t.shots" :key="s.src">
            <a :href="s.src" target="_blank" rel="noopener" class="k-frame"><img :src="s.src" :alt="s.alt" loading="lazy" decoding="async" width="1200" height="750"></a>
            <figcaption v-if="s.caption">{{ s.caption }}</figcaption>
          </figure>
        </div>
        <div class="sheet">
          <dl>
            <div v-for="f in t.features" :key="f.title"><dt>{{ f.title }}</dt><dd><RichText :text="f.body" /></dd></div>
          </dl>
          <RichText v-if="t.note" tag="p" :text="t.note" />
          <div class="row"><KitBtn v-for="(l, li) in t.links" :key="l.to" :tile="li > 0" :to="l.to" new-tab>{{ l.label }}</KitBtn></div>
        </div>
      </div>
    </section>

    <p class="wrap sec lead-out">{{ p.cta.text }} <NuxtLink to="/print-guide">print guide</NuxtLink>.</p>
  </div>
</template>

<style scoped>
.why { display: grid; grid-template-columns: 1fr 2fr; gap: 1rem 3rem; } .why .stack { font-size: 1.18rem; }
.app { display: grid; grid-template-columns: 1.5fr 1fr; gap: 2rem 2.6rem; align-items: start; margin-top: 1.6rem; }
.shots { display: grid; grid-template-columns: 1fr 1fr; gap: 1.2rem; } .shots > :first-child { grid-column: 1 / -1; } .shots img { height: auto; } figcaption { margin-top: .5rem; line-height: 1.35; }
dl > div + div { margin-top: 1rem; } dt { font-weight: 700; font-size: 1.15rem; } .sheet > * + * { margin-top: 1.3rem; }
.lead-out { font-size: 1.18rem; }
@media (max-width: 60rem) { .why, .app { grid-template-columns: minmax(0, 1fr); } }
</style>
