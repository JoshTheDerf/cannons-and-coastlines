<script setup lang="ts">
// /print-guide: the print guide and the free base set's print list in one.
// How to do it, the settings, the base set's tables and CubbySlicer plates,
// the assembly steps and a card for each add-on fleet (whose own lists are
// /print-list/<set>). /print-list/base-set and /parts redirect here.
//
// The copy is content/pages/print-guide.yml (settings, fleets, assembly
// lead) and print-lists.yml (the tables, howTo, steps, kit), the same files
// PRINTING.pdf and PRINTING.md are built from. Hull pictures come from
// shared/data/fleets.json.
import { findFleet, fleetPage } from '#shared/utils/fleets'
import { BASE_SET_ID, printListPath, usePrintList, type GuideFleet } from '~/composables/usePrintList'

const pl = await usePrintList(BASE_SET_ID)
const { L, G, orderKey, share, downloadUrl, pdfUrl, versions } = pl

useSeoMeta({
  title: G.seo?.title,
  description: G.seo?.description,
  // Order page links carry the order key (a credential) in the URL.
  ...(orderKey || share ? { robots: 'noindex, nofollow' } : {}),
  referrer: 'no-referrer'
})

const addonFleets = (G.fleets.items as GuideFleet[]).filter(f => f.set !== BASE_SET_ID)

function rows(f: GuideFleet): [string, string][] {
  return [
    ...(f.hull ? [['Hull', f.hull] as [string, string]] : []),
    ['Masts and sails', f.matchRigging ? 'Same color as the hull' : 'Brown masts, white sails'],
    ...(f.parts ?? []),
    ['Supports', f.supports ? 'Yes' : 'No']
  ]
}
const hullFor = (id: string): string | undefined => findFleet(id)?.hull
const steps = (L.steps.items as { text: string }[])

const sections = [
  { id: 'settings', label: 'Settings' },
  { id: 'queens-fleet', label: 'Parts list' },
  { id: 'slicer', label: 'CubbySlicer' },
  { id: 'assembly', label: 'Putting it together' },
  { id: 'fleets', label: 'Add-on fleets' }
]
</script>

<template>
  <div>
    <PageHead :title="G.hero.title" :lead="G.hero.intro" :pics="['obr-queens-fleet', 'lor-corsairs']">
      <KitBtn v-if="downloadUrl" :to="downloadUrl" external>Download the base set (zip)</KitBtn>
      <p class="row">
        <a :href="pdfUrl" target="_blank">This list as a PDF</a>
        <NuxtLink v-if="orderKey" :to="`/shop/order/${orderKey}`">Back to your order</NuxtLink>
      </p>
      <p class="soft">{{ versions }}</p>
    </PageHead>

    <div class="wrap narrow start">
      <nav class="k-strip" aria-label="On this page"><a v-for="s in sections" :key="s.id" :href="`#${s.id}`" class="k-tile">{{ s.label }}</a></nav>
      <HowToSteps :title="L.howTo.title" :steps="pl.howTo" />

      <!-- Settings -->
      <section id="settings">
        <h2 class="h2-sm">{{ G.settings.title }}</h2>
        <p class="sub">{{ G.settings.lead }}</p>
        <dl class="sheet facts">
          <template v-for="[label, value] in (G.settings.rows as [string, string][])" :key="label"><dt>{{ label }}</dt><dd>{{ value }}</dd></template>
        </dl>
      </section>
    </div>

    <!-- The base set's print list and plates. #pieces is for old /parts#pieces links. -->
    <div id="pieces"><PrintListBody :pl="pl" /></div>

    <!-- Assembly -->
    <section id="assembly" class="wrap narrow sec">
      <h2 class="h2-sm">{{ G.assembly.title }}</h2>
      <p class="sub measure">{{ G.assembly.lead }}</p>
      <div class="sheet">
        <ol class="steps">
          <li v-for="(st, i) in steps" :key="st.text"><span class="k-coin" aria-hidden="true">{{ i + 1 }}</span><RichText :text="st.text" /></li>
        </ol>
        <h3>{{ L.kit.title }}</h3>
        <RichText tag="p" :text="L.kit.body" />
      </div>
    </section>

    <!-- Add-on fleets -->
    <section id="fleets" class="wrap sec">
      <h2 class="h2-sm">{{ G.fleets.title }}</h2>
      <p class="sub measure">{{ G.fleets.lead }}</p>
      <div class="addons">
        <div v-for="f in addonFleets" :id="f.id" :key="f.id" class="sheet">
          <img v-if="hullFor(f.id)" :src="`/assets/images/site/obl-${f.id}.webp?v=4`" alt="" loading="lazy" width="820" height="656">
          <h3><NuxtLink :to="fleetPage(f)">{{ f.name }}</NuxtLink></h3>
          <dl class="facts">
            <template v-for="[label, value] in rows(f)" :key="label"><dt>{{ label }}</dt><dd><RichText :text="value" /></dd></template>
          </dl>
          <div class="row"><FilesButtons :fleet="f.id" /><NuxtLink :to="printListPath(f.set)">Print list</NuxtLink></div>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.start { display: grid; gap: 2rem; margin-top: 2.4rem; } .sub { margin: .5rem 0 1rem; font-size: 1.12rem; }
#assembly h3 { margin: 2rem 0 .5rem; }
.addons { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(20rem, 100%), 1fr)); gap: 1.6rem; margin-top: 1.4rem; } .addons .sheet { display: flex; flex-direction: column; }
.addons img { width: 78%; height: auto; margin: -.6rem auto 0; } .addons .facts { margin: .6rem 0 1.2rem; font-size: 1.02rem; } .addons .row { margin-top: auto; justify-content: space-between; }
.addons .facts { grid-template-columns: 7.5rem 1fr; }
</style>
