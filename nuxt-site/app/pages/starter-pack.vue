<script setup lang="ts">
const { data: page } = await useAsyncData('starter-pack', () =>
  queryCollection('pages').where('stem', '=', 'pages/starter-pack').first()
)

if (!page.value) throw createError({ statusCode: 404, statusMessage: 'Starter pack content missing' })

useSeoMeta({
  title: page.value.seo?.title,
  description: page.value.seo?.description,
})

const p = computed(() => page.value!)
</script>

<template>
  <div>
    <PageHead :title="p.hero.title">
      <p><span class="k-slip out">{{ p.hero.badge }}</span></p>
      <p class="lead">{{ p.hero.headline }} <RichText :text="p.hero.subtitle" /></p>
      <KitBtn :to="p.hero.cta.to">{{ p.hero.cta.label }}</KitBtn>
    </PageHead>

    <!-- Story -->
    <section class="wrap sec story">
      <div>
        <h2>{{ p.story.title }}</h2>
        <div class="stack"><RichText v-for="(para, i) in p.story.paragraphs" :key="i" tag="p" :text="para" /></div>
      </div>
      <div class="k-frame"><iframe :src="p.story.reelEmbed" loading="lazy" title="Cannons &amp; Coastlines reel" /></div>
    </section>

    <!-- Contents -->
    <section class="wrap sec">
      <h2>{{ p.contents.title }}</h2>
      <p class="lead">{{ p.contents.lead }}</p>
      <div class="pack">
        <figure v-for="s in p.contents.showcase" :key="s.src"><div class="k-frame"><img :src="s.src" :alt="s.alt" loading="lazy"></div><figcaption>{{ s.caption }}</figcaption></figure>
      </div>
      <div class="sheet lists">
        <div v-for="inc in p.contents.includes" :key="inc.title">
          <h3>{{ inc.title }}</h3>
          <ul class="dots"><li v-for="(it, i) in inc.items" :key="i"><RichText :text="it" /></li></ul>
        </div>
      </div>
      <figure class="all"><div class="k-frame"><img :src="p.contents.wide.src" :alt="p.contents.wide.alt" loading="lazy"></div><figcaption>{{ p.contents.wide.caption }} {{ p.contents.note }}</figcaption></figure>
    </section>

    <!-- Form -->
    <section id="order" class="wrap narrow sec">
      <h2>{{ p.form.title }}</h2>
      <RichText tag="p" :text="p.form.intro" class="lead" />
      <div class="form"><iframe :src="p.form.embed" title="Starter Pack Form" loading="lazy">Loading form…</iframe></div>
      <p>Form not loading? <a :href="p.form.fallback" target="_blank" rel="noopener">Open it in a new tab</a>.</p>
    </section>

    <!-- Donate -->
    <section class="wrap sec chip">
      <div>
        <h2>{{ p.donate.title }}</h2>
        <p class="lead">{{ p.donate.body }}</p>
        <KitBtn tile new-tab :to="p.donate.cta.url">{{ p.donate.cta.label }}</KitBtn>
      </div>
      <figure><div class="k-frame"><img :src="p.donate.image.src" :alt="p.donate.image.alt" loading="lazy"></div><figcaption>{{ p.donate.image.caption }}</figcaption></figure>
    </section>
  </div>
</template>

<style scoped>
.out { background: var(--white); color: var(--dark); font-size: 1.15rem; }
.story { display: grid; grid-template-columns: 1.5fr 1fr; gap: 2.4rem 4rem; align-items: center; } .story .stack { margin-top: 1rem; font-size: 1.2rem; max-width: 52ch; } .story .k-frame { width: 100%; max-width: 24rem; justify-self: end; } .story iframe { aspect-ratio: 3 / 4; background: var(--cloth-deep); }
.pack { display: grid; grid-template-columns: 1fr 1fr; gap: 1.8rem; margin-top: 1.6rem; } .pack img { aspect-ratio: 4 / 3; object-fit: cover; } figcaption { margin-top: .6rem; }
.lists { display: grid; grid-template-columns: 1.4fr 1fr; gap: 1.6rem 3rem; margin-top: 2rem; } .lists ul { margin-top: .8rem; } .all { margin-top: 2.2rem; }
.form { margin: 1.4rem 0 .8rem; background: #fff; border-radius: 4px; overflow: hidden; } .form iframe { display: block; width: 100%; height: 1200px; }
.chip { display: grid; grid-template-columns: 1.4fr 1fr; gap: 2rem 4rem; align-items: center; } .chip .lead { margin: .8rem 0 1.4rem; } .chip img { aspect-ratio: 1; object-fit: cover; }
@media (max-width: 52rem) { .story, .lists, .chip { grid-template-columns: minmax(0, 1fr); } .story .k-frame { justify-self: start; } }
@media (max-width: 34rem) { .pack { grid-template-columns: 1fr; } }
</style>
