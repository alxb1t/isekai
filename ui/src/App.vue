<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { storeToRefs } from 'pinia'
import KeyHint from './components/KeyHint.vue'
import KeyList from './components/KeyList.vue'
import SessionDrawer from './components/SessionDrawer.vue'
import ThemeDialog from './components/ThemeDialog.vue'
import VideoDrawer from './components/VideoDrawer.vue'
import { useKeys } from './composables/useKeys'
import { queue } from './composables/useQueue'
import { useCollectionStore } from './stores/collection'
import { useDrawerStore } from './stores/drawer'
import { type Key, keyList, shifted, useKeyStore } from './stores/keys'
import { alerting, receipt, useLiveStore } from './stores/live'
import type { JobSlot } from './types'
import { HUB_SCREENS, viewKey } from './viewkey'
import type { ProjectBilling } from './wire'

/* The shell: the AppBar, the BillingBanner's slot, the route's screen and the
   JobStrip (design spec §3). Review is keyed by collection and flow, so moving to
   another run keeps the view and its autosave; another flow is a new view. */
const route = useRoute()
const router = useRouter()
const live = useLiveStore()
const { jobs, billing, activeRender, renderConfirmed, sessionsRefusal, clocks } = storeToRefs(live)
const { prepareTotals, renderTotals, videoTotals } = live

const alert = computed(() => alerting(billing.value))
/* Each kind's job, running or ended: Prepare's, the render's, the video's. */
const held = computed(() =>
  [jobs.value.prepare, jobs.value.render, jobs.value.video].filter((slot) => slot != null),
)
const running = computed(() => held.value.some((slot) => slot.state === 'running'))
/* `HH:MM` of a UTC time gpunit recorded, on this machine's clock. */
const hour = (at: string | null) =>
  at ? new Date(at).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' }) : ''

/* One project's band sentence, its pod before its `volume`; null without an alert. */
function banded(found: ProjectBilling | undefined, pod: string, volume: string): string | null {
  if (found?.pod) return pod
  if (found?.volume?.state !== 'band') return null
  const ended = found.volume.ends ? ` Window ended ${hour(found.volume.ends)}.` : ''
  return `Volume ${volume} is still open past its window and is billing.${ended}`
}
/* The band's sentences, the image project's and the video project's apart. */
const sentences = computed(() =>
  [
    banded(billing.value ?? undefined, 'A pod may still be billing.', 'gpunit-isekai'),
    banded(billing.value?.video, 'A video pod may still be billing.', 'gpunit-isekai-video'),
  ].filter((one) => one !== null),
)
/* Each project's volume open inside its window, for the strip's quiet items. */
const windows = computed(() =>
  [
    { name: 'volume', found: billing.value?.volume },
    { name: 'video volume', found: billing.value?.video.volume },
  ].flatMap(({ name, found }) =>
    found?.state === 'open' ? [{ name, until: hour(found.ends) }] : [],
  ),
)

/* The strip's items: one per running job, sharing its totals and the live clock
   with its bar; with none running, each kind's last outcome. */
const items = computed(() =>
  running.value ? held.value.filter((slot) => slot.state === 'running') : held.value,
)
const totals = (slot: JobSlot) =>
  running.value ? renderTotals(slot) || videoTotals(slot) || prepareTotals(slot) : receipt(slot)

const collection = computed(() => (typeof route.params.collection === 'string' ? route.params.collection : null))
/* The page's one stream names the collection the screen shows, and the collection store holds it. */
const collectionStore = useCollectionStore()
watch(
  collection,
  (shown) => {
    collectionStore.open(shown)
    live.follow({ collection: shown })
  },
  { immediate: true },
)
const place = computed(() => collection.value ?? 'library')
const screen = computed(() => route.name)
const hubLit = computed(() => HUB_SCREENS.includes(String(screen.value)))
const key = computed(() => viewKey(route))

/* The Review tab counts the collection's unapproved sheets, every flow's. */
const unapproved = computed(() => {
  const held = collectionStore.hub
  return held ? held.flows.reduce((sum, flow) => sum + queue(held, flow).length, 0) : 0
})
const listing = ref(false)
const theming = ref(false)

const onCollection = () => collection.value !== null
function open(name: string): void {
  void router.push({ name, params: collection.value ? { collection: collection.value } : {} })
}

/* The session drawer's key: real Ctrl on every platform, from a field too (D25). */
const DRAWER: Key = { code: 'Semicolon', ctrl: true }
const drawer = useDrawerStore()

/* The keys every screen answers, outside a text field but for the drawer's and the key list's (D25). */
useKeys('everywhere', [
  { id: 'library', keys: [shifted('KeyL')], label: 'library', run: () => open('home') },
  { id: 'hub', keys: [shifted('KeyH')], label: 'hub', run: () => open('hub'), when: onCollection },
  { id: 'review', keys: [shifted('KeyR')], label: 'review', run: () => open('review-head'), when: onCollection },
  { id: 'theme', keys: [shifted('KeyT')], label: 'theme', run: () => (theming.value = true) },
  { id: 'drawer', keys: [DRAWER], label: 'the session drawer', run: drawer.toggle, inField: true },
  keyList(() => (listing.value = true)),
])

/* The page's one key listener: every command is a declaration in the key store. */
const keys = useKeyStore()
onMounted(() => window.addEventListener('keydown', keys.press))
onUnmounted(() => window.removeEventListener('keydown', keys.press))
</script>

<template>
  <div class="app">
    <header class="appbar">
      <RouterLink to="/" class="appbar__mark">isekai</RouterLink>
      <span class="appbar__place">{{ place }}</span>
      <template v-if="collection">
        <RouterLink
          :to="{ name: 'hub', params: { collection } }"
          class="appbar__tab"
          :class="{ 'appbar__tab--active': hubLit }"
          >Hub<KeyHint command="hub" /></RouterLink
        >
        <RouterLink
          :to="{ name: 'review-head', params: { collection } }"
          class="appbar__tab"
          :class="{ 'appbar__tab--active': screen === 'review' || screen === 'review-head' }"
          data-review-tab
          >Review<span v-if="unapproved" class="appbar__count">{{ unapproved }}</span
          ><KeyHint command="review" /></RouterLink
        >
      </template>
      <!-- A running session bills by the minute, so every screen shows each one. -->
      <button
        v-if="activeRender"
        class="appbar__render mono"
        type="button"
        :title="`the session drawer ${keys.hint('drawer') ?? ''}`"
        data-rendering
        @click="drawer.openOn(activeRender.collections, activeRender.id)"
      >
        ● render {{ clocks.render }}
      </button>
      <button
        v-if="clocks.video"
        class="appbar__render mono"
        type="button"
        :title="`the session drawer ${keys.hint('drawer') ?? ''}`"
        data-filming
        @click="drawer.openVideo()"
      >
        ● video {{ clocks.video }}
      </button>
      <!-- A failed read of the disk's running renders leaves its last answer unconfirmed. -->
      <span
        v-if="!renderConfirmed"
        class="appbar__render mono"
        :title="sessionsRefusal ?? ''"
        data-sessions-unconfirmed
        >running renders unconfirmed</span
      >
      <button
        class="appbar__keys mono"
        type="button"
        aria-label="the key list"
        :title="`the key list ${keys.hint('keys') ?? ''}`"
        data-keys-button
        @click="listing = true"
      >
        ?
      </button>
    </header>
    <!-- The BillingBanner: only when something may be billing; esc never closes it. -->
    <div v-if="alert" class="band" role="alert">
      <span v-for="sentence in sentences" :key="sentence">{{ sentence }}</span>
      <RouterLink :to="{ name: 'billing' }" class="band__resolve">Resolve</RouterLink>
    </div>
    <main class="app__screen">
      <RouterView :key="key" />
    </main>
    <KeyList v-if="listing" @close="listing = false" />
    <ThemeDialog v-if="theming" @close="theming = false" />
    <VideoDrawer v-if="drawer.open && drawer.kind === 'video'" :toggle="DRAWER" />
    <SessionDrawer v-else-if="drawer.open" :toggle="DRAWER" />
    <footer class="jobstrip">
      <span
        class="jobstrip__dot"
        :class="{ 'jobstrip__dot--running': running, 'jobstrip__dot--alert': alert }"
      />
      <span v-if="!running">job · idle</span>
      <template v-for="slot in items" :key="slot.kind">
        <span v-if="running">job · {{ slot.kind }}</span>
        <span class="jobstrip__totals" :data-job-item="slot.kind">{{ totals(slot) }}</span>
      </template>
      <span v-for="one in windows" :key="one.name" class="jobstrip__volume" data-volume-item
        >{{ one.name }} open · until {{ one.until }}</span
      >
    </footer>
  </div>
</template>
