<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from 'vue'
import { useEdges } from '../composables/useEdges'
import { useHeldFocus } from '../composables/useHeldFocus'
import { useKeys } from '../composables/useKeys'
import type { Move } from '../grid'
import { modded, plain } from '../stores/keys'
import { useCollectionStore } from '../stores/collection'
import { useDrawerStore } from '../stores/drawer'
import { clock, useLiveStore } from '../stores/live'
import { tileMoved, tileRow } from '../thumbs'
import {
  allRemoved,
  confirmation,
  drawnVideos,
  makeTitle,
  outOf,
  rentsNothing,
  videoReason,
  videoTotal,
  type VideoTile,
} from '../videoSession'
import { quoteVideos, startVideos, type VideoOut } from '../videoSessionApi'
import type { VideoQuote, VideoRow } from '../wireVideo'
import { noun } from '../words'
import KeyHint from './KeyHint.vue'

/* The video dialog (design spec J10·14),the Render dialog's sibling: a row per collection
   with videos queued, in the Library's order, each ticked; per flow a tile per video,
   captioned by its source and its motion. Unticking a row quotes the rest again, and so
   does taking a video out by its tile's `×` or `⌫`; it stays queued for a later session,
   and a row with none left reads *all removed*. It has no URL, so a reload never reopens
   a confirmation that spends; ⌘↵ is the only act here that rents. */
const emit = defineEmits<{ close: [] }>()
const live = useLiveStore()
const store = useCollectionStore()
const drawer = useDrawerStore()
/* Every row the first quote listed; a row unticked keeps its place. */
const rows = ref<VideoRow[]>([])
const ticked = ref<Set<string>>(new Set())
/* The videos taken out, by their tile's key. */
const out = ref<Map<string, VideoOut>>(new Map())
const outKeys = computed(() => new Set(out.value.keys()))
const quote = ref<VideoQuote | null>(null)
const quoting = ref(true)
const refusal = ref<string | null>(null)
const keepOpen = ref(false)
const starting = ref(false)
const dialog = ref<HTMLDialogElement | null>(null)
const keep = ref<HTMLInputElement | null>(null)
const list = ref<HTMLElement | null>(null)
/* The focused tile's place across the dialog, or null off the tiles. */
const focused = ref<number | null>(null)
const reveal = useEdges(() => list.value, true)
/* The newest quote asked for; an answer to an older one is dropped. */
let asked = 0

/* Each row as the newest quote reads it, else as the first did; a row all out is gone. */
const shown = computed(() => {
  const fresh = new Map((quote.value?.collections ?? []).map((one) => [one.collection, one]))
  return rows.value.map((first) => {
    const row = fresh.get(first.collection) ?? first
    return { ...row, gone: allRemoved(first, outKeys.value), drawn: drawnVideos(row, outKeys.value) }
  })
})
/* Each tile drawn, in the dialog's order, with its row. */
const tiles = computed(() =>
  shown.value.flatMap((row) => row.drawn.flatMap((one) => one.tiles)),
)
const places = computed(() => new Map(tiles.value.map((one, index) => [one.key, index])))
/* Each drawn flow's tile count: the tiles' grid rows. */
const sizes = computed(() => shown.value.flatMap((row) => row.drawn.map((one) => one.tiles.length)))
const names = computed(() =>
  rows.value
    .filter((one) => ticked.value.has(one.collection) && !allRemoved(one, outKeys.value))
    .map((one) => one.collection),
)
const taken = computed(() =>
  [...out.value.values()].filter((one) => names.value.includes(one.collection)),
)
const reason = computed(() =>
  quote.value ? videoReason(rows.value, outKeys.value, quote.value.disabled) : null,
)
const total = computed(() => videoTotal(quote.value))
const free = computed(() => rentsNothing(quote.value))
const dollars = (amount: number) => (amount < 0.01 ? 'under $0.01' : `$${amount.toFixed(2)}`)
const minutes = (seconds: number) => `${Math.ceil(seconds / 60)} min`

/* Quote `collections`, less what is taken out, or every collection with videos with none named. */
async function ask(collections?: string[]): Promise<VideoQuote | null> {
  const mine = ++asked
  quoting.value = true
  try {
    const found = await quoteVideos(collections, taken.value)
    if (mine !== asked) return null
    quote.value = found
    refusal.value = null
    return found
  } catch (reason) {
    if (mine === asked) refusal.value = (reason as Error).message
    return null
  } finally {
    if (mine === asked) quoting.value = false
  }
}

function toggle(name: string): void {
  const next = new Set(ticked.value)
  if (!next.delete(name)) next.add(name)
  ticked.value = next
  void ask(names.value)
}

/* Focus tile `index`; a key's move reveals it by the edges' rule, its row its flow's. */
function focusTile(index: number, key = false): void {
  void nextTick(() => {
    const found = list.value?.querySelectorAll<HTMLElement>('[data-tile]')[index]
    if (!found) return
    if (!key) return found.focus()
    found.focus({ preventScroll: true })
    reveal(found, tileRow(sizes.value, index), sizes.value.length)
  })
}

function move(to: Move): void {
  if (focused.value !== null) focusTile(tileMoved(sizes.value, focused.value, to), true)
}

/* Take a video out of this session and quote the rest; the focus takes the tile now in its
   place, else the last, else *Keep the volume open*. */
function takeOut(one: VideoTile): void {
  const at = places.value.get(one.key) ?? 0
  out.value = new Map(out.value).set(one.key, outOf(one.video))
  void ask(names.value)
  void nextTick(() => {
    const left = tiles.value.length
    if (left) focusTile(Math.min(at, left - 1))
    else keep.value?.focus()
  })
}

async function confirm(): Promise<void> {
  if (!quote.value || reason.value || quoting.value || starting.value) return
  starting.value = true
  try {
    const sent = confirmation(rows.value, ticked.value, out.value, quote.value, keepOpen.value)
    const { job } = await startVideos(
      sent.collections,
      sent.keepOpen,
      sent.limitS,
      sent.videos,
      sent.without,
    )
    live.hold(job)
    store.closeVideoDialog()
    drawer.openVideo()
  } catch (reason) {
    refusal.value = (reason as Error).message
  } finally {
    starting.value = false
  }
}

const onTile = () => focused.value !== null

useKeys('overlay', [
  { id: 'cancel', keys: plain('Escape'), label: 'cancel', run: () => emit('close') },
  { id: 'confirm', keys: [modded('Enter')], label: 'make videos', run: () => void confirm() },
  ...(
    [
      ['video-left', plain('KeyH', 'ArrowLeft'), 'column-'],
      ['video-right', plain('KeyL', 'ArrowRight'), 'column+'],
      ['video-up', plain('KeyK', 'ArrowUp'), 'row-'],
      ['video-down', plain('KeyJ', 'ArrowDown'), 'row+'],
    ] as const
  ).map(([id, keys, to]) => ({
    id,
    keys: [...keys],
    label: 'move',
    run: () => move(to),
    when: onTile,
  })),
  {
    id: 'take-out',
    keys: plain('Backspace'),
    label: 'take the video out',
    run: () => {
      const one = focused.value === null ? undefined : tiles.value[focused.value]
      if (one) takeOut(one)
    },
    when: onTile,
  },
])

useHeldFocus(dialog, () => emit('close'))

/* The tiles are drawn with the quote, so the first takes the focus once the quote lands,
   else the checkbox. */
onMounted(async () => {
  dialog.value?.showModal()
  const found = await ask()
  if (!found) return
  rows.value = found.collections
  ticked.value = new Set(found.collections.map((one) => one.collection))
  await nextTick()
  if (tiles.value.length) focusTile(0)
  else keep.value?.focus()
})
</script>

<template>
  <dialog ref="dialog" class="render-dialog" aria-label="Make videos" @cancel.prevent>
    <header class="render-dialog__head">
      <span class="section-label">Video · on a rented GPU</span>
      <h2 class="render-dialog__title">{{ makeTitle(total) }}</h2>
    </header>
    <p v-if="refusal" class="render-dialog__refusal">
      <span class="refusal__mark" />{{ refusal }}
    </p>
    <template v-if="quote">
      <div ref="list" class="render-dialog__collections">
        <section
          v-for="row in shown"
          :key="row.collection"
          class="render-dialog__collection"
          :class="{ 'render-dialog__collection--off': !ticked.has(row.collection) }"
          :data-collection="row.collection"
        >
          <label class="render-dialog__tick mono">
            <input
              type="checkbox"
              data-tick
              :checked="ticked.has(row.collection) && !row.gone"
              :disabled="row.gone"
              @change="toggle(row.collection)"
            />
            <span class="render-dialog__name">{{ row.collection }}</span>
            <template v-if="row.gone">all removed</template>
            <template v-else>{{ row.videos.length }} {{ noun(row.videos.length, 'video') }}</template>
          </label>
          <div v-for="one in row.drawn" :key="one.flow" :data-flow="one.flow">
            <p class="render-dialog__flow mono">
              <span class="render-dialog__name">{{ one.flow }}</span>
              {{ one.tiles.length }} {{ noun(one.tiles.length, 'video') }}
            </p>
            <div class="render-dialog__thumbs">
              <figure
                v-for="video in one.tiles"
                :key="video.key"
                class="video-dialog__tile"
                data-tile
                :tabindex="places.get(video.key) === (focused ?? 0) ? 0 : -1"
                @focusin="focused = places.get(video.key) ?? null"
                @focusout="focused = null"
              >
                <div class="render-dialog__thumb">
                  <img alt="" loading="lazy" :src="video.src" />
                  <button
                    class="render-dialog__remove"
                    type="button"
                    tabindex="-1"
                    :aria-label="`Take ${video.name}, ${video.motion}, out`"
                    @click="takeOut(video)"
                  >
                    ×
                  </button>
                </div>
                <figcaption class="video-dialog__caption mono">
                  <span>{{ video.name }}</span><span>{{ video.motion }}</span>
                </figcaption>
              </figure>
            </div>
          </div>
          <p v-if="row.refused" class="render-dialog__left mono">{{ row.refused }}</p>
        </section>
      </div>
      <p v-if="free" class="render-dialog__left mono" data-free>
        Every clip is already on disk, so nothing is rented.
      </p>
      <template v-else>
        <dl class="render-dialog__table mono">
          <dt class="section-label">Estimate</dt>
          <dd>
            boot {{ clock(quote.estimate.boot_s) }} · models {{ clock(quote.estimate.models_s) }} ·
            {{ total }} {{ noun(total, 'video') }} · teardown {{ clock(quote.estimate.teardown_s) }}
          </dd>
          <dd class="render-dialog__figure">{{ minutes(quote.estimate.seconds) }}</dd>
          <dt />
          <dd>limit, at most</dd>
          <dd class="render-dialog__figure" data-limit>{{ clock(quote.estimate.limit_s) }}</dd>
          <dt />
          <dd>video/gpunit.toml's ceiling</dd>
          <dd class="render-dialog__figure" data-ceiling>{{ clock(quote.estimate.ceiling_s) }}</dd>
          <dt class="section-label">Price</dt>
          <dd>the estimate, pod and volume</dd>
          <dd class="render-dialog__figure">about {{ dollars(quote.price.about) }}</dd>
          <dt />
          <dd>at the limit</dd>
          <dd class="render-dialog__figure">at most {{ dollars(quote.price.at_most) }}</dd>
        </dl>
        <label class="render-dialog__keep">
          <input ref="keep" v-model="keepOpen" type="checkbox" data-keep-open />
          Keep the volume open after the session
          <span class="mono">{{ dollars(quote.price.keep_open) }}</span>
        </label>
      </template>
    </template>
    <footer class="render-dialog__actions">
      <span v-if="reason" class="render-dialog__reason">{{ reason }}</span>
      <button class="btn btn-secondary" type="button" @click="emit('close')">
        Cancel<KeyHint command="cancel" />
      </button>
      <button
        class="btn btn-primary"
        type="button"
        data-confirm
        :disabled="!quote || reason !== null || quoting || starting"
        @click="confirm"
      >
        Make videos<template v-if="quote && !free"> · at most {{ dollars(quote.price.at_most) }}</template
        ><KeyHint command="confirm" />
      </button>
    </footer>
  </dialog>
</template>
