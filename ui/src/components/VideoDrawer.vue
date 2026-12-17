<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { progress } from '../bars'
import { useHeldFocus } from '../composables/useHeldFocus'
import { useKeys } from '../composables/useKeys'
import { type Focus, type Move, moved } from '../grid'
import { lasted } from '../sessions'
import { useDrawerStore } from '../stores/drawer'
import { type Key, isControl } from '../stores/keys'
import { clock, collectionsOf, useLiveStore } from '../stores/live'
import {
  type SessionTile,
  clipOf,
  ending,
  failures,
  madeAt,
  nothingBilling,
  sessionGrids,
  videoCounts,
  videoDrawerKeys,
  videoSteps,
} from '../videoSession'
import { noun } from '../words'
import DrawerSwitch from './DrawerSwitch.vue'
import VideoPlayer from './VideoPlayer.vue'

/* The video drawer (ui spec *A video session opens in the drawer*): the video slot's
   session in the session drawer, its time against its limit, its steps, and a grid per
   collection of a tile per video, in the order the session makes them. `h` `l` move
   among tiles, `j` `k` among collections, and `↵` plays a made video over the drawer,
   which `Esc` closes first. The slot keeps an ended session until the next starts.
   `toggle` is the key that opens it. */
const props = defineProps<{ toggle: Key }>()
const drawer = useDrawerStore()
const live = useLiveStore()
const { jobs, billing, now } = storeToRefs(live)
const stopRefusal = ref<string | null>(null)
const dialog = ref<HTMLDialogElement | null>(null)
const theater = ref<HTMLDialogElement | null>(null)
const player = ref<InstanceType<typeof VideoPlayer> | null>(null)
/* The made video whose player is open over the drawer. */
const playing = ref<SessionTile | null>(null)

const slot = computed(() => (jobs.value.video?.session ? jobs.value.video : null))
const session = computed(() => slot.value?.session ?? null)
const running = computed(() => slot.value?.state === 'running')
const collections = computed(() => (slot.value ? collectionsOf(slot.value) : []))
const of = computed(() => session.value?.of ?? 0)
const grids = computed(() => (session.value ? sessionGrids(session.value, running.value) : []))
const steps = computed(() => (session.value ? videoSteps(session.value, running.value) : []))
const counts = computed(() =>
  session.value ? videoCounts(session.value) : { made: 0, reported: 0 },
)
/* The videos reported over the videos asked; null slides. */
const filled = computed(() => progress({ done: counts.value.reported, of: of.value }))
const elapsed = computed(() =>
  session.value
    ? lasted(session.value.started, session.value.ended, running.value, now.value)
    : null,
)
const said = computed(() => failures(grids.value))
const failure = computed(() => (slot.value?.state === 'failed' ? slot.value.message : null))
const ended = computed(() =>
  slot.value && session.value && !running.value
    ? ending(slot.value.state, session.value.ended, counts.value.made, of.value)
    : null,
)
const quiet = computed(
  () =>
    !running.value &&
    session.value !== null &&
    nothingBilling(session.value.steps, billing.value, live.renderRunning),
)

/* The focus on the grids: a collection's row, a video's column. */
const focus = ref<Focus>({ row: 0, column: 0 })
const focused = (row: number, column: number) =>
  focus.value.row === row && focus.value.column === column
const last = computed(() => grids.value.map((one) => one.tiles.length - 1))

/* Focus the tile at `at`, scrolled into view. */
function place(at: Focus): void {
  focus.value = at
  void nextTick(() =>
    dialog.value?.querySelector<HTMLElement>(`[data-tile="${at.row}-${at.column}"]`)?.focus(),
  )
}

/* Open the player over the focused tile when it is a made video. */
function play(): void {
  playing.value = madeAt(grids.value, focus.value)
}

function view(at: Focus): void {
  place(at)
  play()
}

useKeys('overlay', [
  ...videoDrawerKeys(
    {
      move: (to: Move) => place(moved(last.value, focus.value, to)),
      playable: () =>
        madeAt(grids.value, focus.value) !== null && !isControl(document.activeElement),
      play,
      playing: () => playing.value !== null,
      pause: () => player.value?.toggle(),
      stopPlaying: () => (playing.value = null),
      close: drawer.close,
    },
    props.toggle,
  ),
  ...drawer.switches,
])

useHeldFocus(dialog, drawer.close)

/* The player is a dialog of its own, over the drawer; a click on its backdrop closes it. */
watch(playing, (held) => {
  if (held) void nextTick(() => theater.value?.showModal())
})
function outside(event: MouseEvent): void {
  if (event.target === theater.value) playing.value = null
}

async function stop(): Promise<void> {
  try {
    await live.stop('video')
  } catch (reason) {
    stopRefusal.value = (reason as Error).message
  }
}

onMounted(() => {
  dialog.value?.showModal()
  if (grids.value.length) place({ row: 0, column: 0 })
})
</script>

<template>
  <dialog ref="dialog" class="drawer" aria-label="Video session" data-drawer data-video-drawer @cancel.prevent>
    <DrawerSwitch />
    <section v-if="slot && session" class="session" :data-session="session.id">
      <span class="section-label">
        Video session · {{ collections.join(' · ') }} · {{ counts.made }} of {{ of }}
        {{ noun(of, 'video') }} made
      </span>
      <p class="session__timer mono" data-session-timer>
        {{ elapsed === null ? '—' : clock(elapsed)
        }}<span class="session__limit"> of {{ clock(session.limit) }} at most</span>
      </p>
      <div class="session__bar">
        <span
          class="session__fill"
          :class="{ 'session__fill--sliding': filled === null && running }"
          :style="filled === null ? undefined : { width: `${filled * 100}%` }"
        />
      </div>
      <ol class="session__steps mono">
        <li v-for="step in steps" :key="step.name" :data-step="step.name" :data-state="step.state">
          <span class="session__mark" :class="`session__mark--${step.state || 'waiting'}`" />
          {{ step.name }}
          <span class="session__state">{{ step.note ?? step.state }}</span>
        </li>
      </ol>
      <section
        v-for="(one, row) in grids"
        :key="one.collection"
        class="session__stack"
        :data-session-collection="one.collection"
      >
        <span class="section-label session__collection">{{ one.collection }}</span>
        <div class="session__videos">
          <figure
            v-for="(video, column) in one.tiles"
            :key="video.key"
            class="session__video"
            :class="{ 'session__cell--focused': focused(row, column) }"
            :data-tile="`${row}-${column}`"
            :data-state="video.state"
            :tabindex="focused(row, column) ? 0 : -1"
            @click="focus = { row, column }"
          >
            <button
              v-if="video.state === 'made'"
              class="session__tile session__tile--done"
              type="button"
              tabindex="-1"
              :aria-label="`play ${video.name}, ${video.motion}`"
              @click.stop="view({ row, column })"
            >
              <img :src="video.src" alt="" loading="lazy" />
            </button>
            <span v-else class="session__tile" :class="`session__tile--${video.state.replace(' ', '-')}`">
              <img :src="video.src" alt="" loading="lazy" />
            </span>
            <figcaption class="video-dialog__caption mono">
              <span>{{ video.name }}</span><span>{{ video.motion }}</span
              ><span class="session__said" data-tile-state>{{ video.state }}</span>
            </figcaption>
          </figure>
        </div>
      </section>
      <p v-for="one in said" :key="one.key" class="session__refusal" data-video-failure>
        <span class="refusal__mark" />{{ one.text }}
      </p>
      <p v-if="failure" class="session__refusal"><span class="refusal__mark" />{{ failure }}</p>
      <p v-if="stopRefusal" class="session__refusal">
        <span class="refusal__mark" />{{ stopRefusal }}
      </p>
      <footer class="session__actions">
        <button v-if="running" class="btn btn-secondary" type="button" @click="stop">
          Stop session now
        </button>
        <template v-else>
          <span v-if="quiet" class="session__quiet" data-quiet>Nothing is billing.</span>
          <span v-if="ended" class="mono" data-outcome>{{ ended }}</span>
        </template>
      </footer>
    </section>
    <p v-else class="drawer__empty" data-drawer-empty>No video session running.</p>
    <dialog
      v-if="playing"
      ref="theater"
      class="viewer"
      data-player
      @cancel.prevent
      @click="outside"
    >
      <p class="viewer__title mono">{{ playing.name }} · {{ playing.motion }}</p>
      <div class="session__theater">
        <VideoPlayer
          ref="player"
          :src="clipOf(playing.video)"
          :poster="playing.src"
          :label="`${playing.name}, ${playing.motion}`"
        />
      </div>
    </dialog>
  </dialog>
</template>
