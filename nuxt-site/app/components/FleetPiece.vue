<script setup lang="ts">
// One fleet as its ship standing on the cloth: what it's like, a one-line stat summary, and its price on a coin.
// The ship and name go to the fleet's page, which has everything else.
import { fleetPage, statLine, type Fleet } from '#shared/utils/fleets'
import { printListPath } from '~/composables/usePrintList'

const props = defineProps<{ fleet: Fleet, flip?: boolean }>()
const to = computed(() => fleetPage(props.fleet))
</script>

<template>
  <li class="fp">
    <NuxtLink :to="to" class="ship" tabindex="-1"><img :src="`/assets/images/site/${flip ? 'obr' : 'obl'}-${fleet.id}.webp`" loading="lazy" :alt="`A printed ${fleet.name} ship, fully rigged.`" width="820" height="656"></NuxtLink>
    <div>
      <h3><NuxtLink :to="to">{{ fleet.name }}</NuxtLink></h3>
      <p class="soft">{{ statLine(fleet) }}</p>
      <p class="say">{{ fleet.summary }}</p>
      <div class="buy">
        <FilesButtons v-if="fleet.group === 'addon'" :fleet="fleet.id" />
        <NuxtLink v-else :to="printListPath(fleet.set)" class="k-price"><span class="k-coin">Free</span><span class="t">Get the STLs</span></NuxtLink>
      </div>
    </div>
  </li>
</template>

<style scoped>
.fp { display: flex; flex-direction: column; }
.ship img { width: 100%; height: auto; aspect-ratio: 6 / 5; object-fit: contain; object-position: 50% 100%; }
h3 { font-size: clamp(2.1rem, 3vw, 2.6rem); }
.say { margin-top: .4rem; font-size: 1.18rem; max-width: 44ch; }
.buy { margin-top: 1rem; }
</style>
