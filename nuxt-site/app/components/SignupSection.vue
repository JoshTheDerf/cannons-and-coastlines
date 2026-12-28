<script setup lang="ts">
defineProps<{
  data: {
    title: string
    body: string
    publicRulebook?: { label: string, href: string }
    partsLink?: { label: string, to: string }
    kitUid: string
    kitSrc: string
    discord: { title: string, body: string, url: string, qr: string }
  }
}>()
</script>

<!-- Land: the island green, with the coast of the printed island along the top -->
<template>
  <div class="land">
    <div class="k-coast" />
    <section id="files" class="ground on-paper">
      <span id="signup" />
      <div class="wrap">
        <div>
          <h2>{{ data.title }}</h2>
          <p class="lead">{{ data.body }}</p>
          <KitSignup :uid="data.kitUid" :src="data.kitSrc" />
          <ul class="links">
            <li v-if="data.partsLink"><NuxtLink :to="data.partsLink.to">{{ data.partsLink.label }}</NuxtLink></li>
            <li v-if="data.publicRulebook"><a :href="data.publicRulebook.href">{{ data.publicRulebook.label }}</a></li>
            <li><NuxtLink to="/privacy">Privacy policy</NuxtLink></li>
          </ul>
        </div>
        <div class="discord">
          <h3>{{ data.discord.title }}</h3>
          <p>{{ data.discord.body }}</p>
          <div class="row">
            <KitBtn tile new-tab :to="data.discord.url">Open Discord</KitBtn>
            <img :src="data.discord.qr" alt="Discord invite QR code" width="120" height="120" loading="lazy">
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.land { margin-top: var(--gap); }
.ground { --ink: #14210e; --link: #14210e; --soft: #14210e; background: var(--land); padding: 3rem 0 4.5rem; }
.wrap { display: grid; grid-template-columns: 1.5fr 1fr; gap: 3rem 5rem; align-items: start; }
.lead { margin-top: .9rem; max-width: 46ch; }
.links { display: flex; flex-wrap: wrap; gap: .4rem 1.6rem; margin-top: 1rem; }
.discord p { margin: .7rem 0 1.1rem; }
.discord img { background: #fff; padding: 6px; border-radius: 3px; }
@media (max-width: 52rem) { .wrap { grid-template-columns: 1fr; } .discord img { display: none; } }
</style>

<style>
/* Kit's form, which comes with its own look */
.k-signup { margin-top: 1.4rem; max-width: 34rem; min-height: 4.6rem; }
.k-signup form.formkit-form { max-width: none !important; margin: 0 !important; background: none !important; border: 0 !important; box-shadow: none !important; }
.k-signup .formkit-form [data-style="clean"], .k-signup .formkit-form [data-style="minimal"] { padding: 0 !important; }
.k-signup .formkit-input { font: 1.1rem var(--font-serif) !important; color: var(--dark) !important; background: var(--white) !important; border: 2px solid #14210e !important; border-radius: 3px !important; min-height: 3.2rem; }
.k-signup .formkit-submit { font: 700 1.1rem var(--font-serif) !important; color: #1d1a16 !important; background: var(--gold) !important; border-radius: 3px !important; min-height: 3.2rem; }
.k-signup .formkit-submit:hover { background: var(--gold-over) !important; } .k-signup .formkit-submit > span { background: none !important; color: inherit !important; }
</style>
