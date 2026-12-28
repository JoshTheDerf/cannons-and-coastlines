<script setup lang="ts">
// The tables and CubbySlicer plates of one print list (usePrintList), on
// /print-guide for the base set and /print-list/<set> for the rest.
import type { PrintList, PrintPart } from '~/composables/usePrintList'

const props = defineProps<{ pl: PrintList }>()
const L = computed(() => props.pl.L)
const general = computed(() => ['perPlayer', 'perTable'].map(k => L.value.general[k] as { title: string, parts: PrintPart[] }))
</script>

<template>
  <div class="wrap narrow lists">
    <!-- One list per fleet -->
    <section v-for="f in pl.fleets" :id="f.id" :key="f.id">
      <h2 v-if="pl.fleets.length > 1" class="h2-sm">{{ pl.guideFleet(f.id).name }}</h2>
      <p class="sub">{{ f.ships }} {{ f.shipType }} with {{ f.fittings }}</p>
      <div class="sheet">
        <div class="scroll">
          <table class="table">
            <thead><tr><th class="pic"><span class="sr-only">Picture</span></th><th>Part</th><th>Qty</th><th>Color</th><th>Supports</th></tr></thead>
            <tbody>
              <tr v-for="p in f.parts" :key="p.file + p.part">
                <td class="pic"><img :src="pl.renderOf(p)" alt="" loading="lazy"></td>
                <td>
                  <b>{{ p.part }}</b>
                  <span class="file">{{ p.file }}<template v-if="p.base && pl.isPaid(f.set)"> from the base set</template> <SlicerLink :to="pl.openPart(p, f)" /></span>
                  <RichText v-if="p.note" tag="p" :text="p.note" class="small" />
                </td>
                <td class="n"><b>{{ pl.qtyOf(p, f) }}</b></td>
                <td><RichText :text="pl.colorOf(p.color, f)" /></td>
                <td class="sup">{{ p.supports ? 'Yes' : 'No' }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- Shared pieces -->
    <section v-if="pl.hasBase" id="general">
      <h2 class="h2-sm">{{ L.general.title }}</h2>
      <div v-for="sec in general" :key="sec.title" class="sheet">
        <h3>{{ sec.title }}</h3>
        <div class="scroll">
          <table class="table">
            <thead><tr><th class="pic"><span class="sr-only">Picture</span></th><th>Part</th><th>Qty</th><th>Color</th><th>Supports</th></tr></thead>
            <tbody>
              <tr v-for="p in sec.parts" :key="p.file + p.part">
                <td class="pic"><img :src="pl.renderOf(p)" alt="" loading="lazy"></td>
                <td>
                  <b>{{ p.part }}</b>
                  <span class="file">{{ p.file }} <SlicerLink :to="pl.openPart(p)" /></span>
                  <RichText v-if="p.note" tag="p" :text="p.note" class="small" />
                </td>
                <td class="n"><b>{{ pl.qtyOf(p) }}</b></td>
                <td><RichText :text="pl.colorOf(p.color)" /></td>
                <td class="sup">{{ p.supports ? 'Yes' : 'No' }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- Plate files for CubbySlicer, one per color -->
    <section id="slicer">
      <h2 class="h2-sm">Print it in CubbySlicer</h2>
      <p class="sub measure">
        Each file is one color's parts from this list, laid out on a 256 mm plate with the settings.
        Open one in <a href="https://cubbycad.com/slicer/" target="_blank" rel="noopener">CubbySlicer</a>
        (it runs in your browser) or download the .3mf for OrcaSlicer.
        "Slice it" next to a file name in the tables opens just that file.
      </p>
      <div class="sheet">
        <div v-for="sec in pl.plateSections" :key="sec.key" class="plate">
          <h3 v-if="pl.plateSections.length > 1">{{ sec.title }}</h3>
          <PrintPlates :plates="sec.plates" />
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.lists > section { padding-top: 3rem; } .sub { margin-top: .5rem; font-size: 1.12rem; }
.sheet { margin-top: 1rem; padding-block: 1.2rem; } .scroll { overflow-x: auto; }
.pic { width: 4.4rem; } .pic img { width: 3.2rem; height: 3.2rem; object-fit: contain; }
.file { display: block; font-size: 1rem; color: var(--soft); overflow-wrap: anywhere; }
td:nth-child(3) { white-space: nowrap; }
.plate + .plate { margin-top: 1.8rem; }
@media (max-width: 40rem) { .pic, thead { display: none; } .sheet { padding-inline: 1.1rem; }
  .table tr { display: grid; grid-template-columns: 1fr auto; gap: 0 1rem; padding: .7rem 0; border-bottom: 1px solid var(--rule); } .table td { padding: 0; border: 0; }
  td.n { font-size: 1.2rem; } td.n::before { content: "\00d7 "; } .sup { color: var(--soft); } .sup::before { content: "Supports: "; }
}
</style>
