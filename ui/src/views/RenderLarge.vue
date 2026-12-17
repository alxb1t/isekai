<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, useTemplateRef } from 'vue'
import { useRouter } from 'vue-router'
import {
  bakeAt,
  bakeDetail,
  clipAt,
  deleteRender,
  discardVideo,
  imageAt,
  photoUrl,
  queueVideoAgain,
  renderDetail,
  takeBack,
  thumbAt,
  versionOf,
  videoDetail,
} from '../api'
import { chainRows, offered } from '../bakes'
import { type PickTile, placeOf, rowOrder, sourceGrid, stepped } from '../cells'
import BakeChain from '../components/BakeChain.vue'
import ComparePick from '../components/ComparePick.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import DraftDialog from '../components/DraftDialog.vue'
import KeyHint from '../components/KeyHint.vue'
import RefusalPage from '../components/RefusalPage.vue'
import VideoPlayer from '../components/VideoPlayer.vue'
import { deletion, videoDeletion } from '../confirm'
import { useDeletion } from '../composables/useDeletion'
import { useKeys } from '../composables/useKeys'
import { useCollectionStore } from '../stores/collection'
import { isControl, plain, shifted } from '../stores/keys'
import type { Bake, RenderDetail, VideoDetail } from '../types'
import { chainStep, comparable, remadeFrom, removable, retryable, videoFrom, videoOffered, videoTo } from '../video'
import { offerTo } from '../viewkey'

/* An image's large view (design spec J5·2): the image on `ground-media`, the
   sheet it was rendered from beside it — filled fields only, read-only. ⇧D
   drafts a flow from it, its own a revision (J5·3); ⇧C compares it with any
   image of its source, the photograph among them, picked in a grid (J5·8).
   ⇧P opens the placement screen's first step on it. ⇧⌫ asks, then deletes the render and opens the Hub on its cell.
   ⇧V opens the make-a-video screen of the image shown, a render's or a baked bake's.
   `h` `l` walk the photograph's row, `j` `k` the render's chain; esc goes back to the Hub, on
   the shown image's cell.
   With `k` it is a bake's view: the bake's image and record, and none of the writes, *Place a tattoo* among them.
   With `n` it is a video's view (design spec J10): a made video's clip in a player, which
   `space` pauses and plays and ⇧C compares, else the image the video is made from; its record, marked where its
   prompt was edited, with the time of its state; while queued, *Take back* and *Make a video*,
   which opens its source's screen; once failed, *Queue again*; and once finished, *Make another*,
   which opens that screen filled from the video, and *Delete*, on ⇧⌫, which asks, then deletes
   the video and opens its source's view; none of the render's writes. */
const props = defineProps<{
  collection: string
  digest: string
  flow: string
  version: string
  seed: string
  k?: string
  n?: string
}>()
const router = useRouter()
const store = useCollectionStore()
const detail = ref<RenderDetail | null>(null)
const bake = ref<Bake | null>(null)
const video = ref<VideoDetail | null>(null)
/* A made video's player, which `space` asks. */
const player = useTemplateRef<InstanceType<typeof VideoPlayer>>('player')
/* Why *Take back* or *Queue again* was refused; the view stays. */
const refused = ref<string | null>(null)
const writing = ref(false)
const refusal = ref<string | null>(null)
const drafting = ref(false)
/* The pick of an image to compare with, while it is open. */
const picking = ref(false)
const deleting = ref(false)

const place = computed(() => ({
  collection: props.collection,
  digest: props.digest,
  flow: props.flow,
  version: versionOf(props.version),
  seed: props.seed,
}))

/* The address's params without `k` and `n`: the render, compare and compare-photo routes have none. */
const params = computed(() => ({
  collection: props.collection,
  digest: props.digest,
  flow: props.flow,
  version: props.version,
  seed: props.seed,
}))

const clock = (at: number) =>
  new Date(at * 1000).toLocaleTimeString('en-GB', { hour12: false })

/* The bake's number, or null on the render's own address. */
const shown = computed(() => (props.k === undefined ? null : Number(props.k)))

/* The bake whose image is drawn, null for the render's: a baked bake's own, for a queued one the
   image it was placed on, and for a video the image it is made from. */
const drawn = computed(() => {
  if (video.value !== null) return video.value.edit
  const held = bake.value
  if (shown.value === null || held === null) return null
  return held.state === 'queued' ? held.placed_on : shown.value
})
const media = computed(() => (drawn.value === null ? imageAt(place.value) : bakeAt(place.value, drawn.value)))
const alt = computed(() => {
  const of = props.n === undefined ? shown.value : drawn.value
  return of === null ? `seed ${props.seed}` : `edit ${of} of seed ${props.seed}`
})

/* The chain's rows, which `j` `k` walk. */
const rows = computed(() => (detail.value ? chainRows(detail.value.bakes, detail.value.videos) : []))

function walk(by: -1 | 1): void {
  const to = chainStep(props, rows.value, by)
  if (to !== null) void router.replace(to)
}

/* The large view of the image a video was made from: the render's, or bake `from`'s. */
const sourceView = (from: number | null) =>
  from === null ? { name: 'render', params: params.value } : { name: 'bake', params: { ...params.value, k: String(from) } }

/* Run one write of the video shown, one at a time; a refusal stays on the view. */
async function write(run: (n: string, shown: VideoDetail) => Promise<void>): Promise<void> {
  if (props.n === undefined || video.value === null || writing.value) return
  writing.value = true
  refused.value = null
  try {
    await run(props.n, video.value)
  } catch (reason) {
    refused.value = (reason as Error).message
  } finally {
    writing.value = false
  }
}

/* Take the queued video back, then show the image it was made from, unless the view was left. */
let gone = false
onUnmounted(() => (gone = true))

const withdraw = () =>
  write(async (n, shown) => {
    await takeBack(place.value, n, shown)
    if (!gone) void router.replace(sourceView(shown.edit))
  })

/* Queue the failed video again, then read it and the render's detail again, in place. */
const again = () =>
  write(async (n, shown) => {
    await queueVideoAgain(place.value, n, shown)
    video.value = await videoDetail(place.value, n)
    detail.value = await renderDetail(place.value)
  })

/* Where *Make a video* goes, or, on a finished video, *Make another*. */
const making = computed(() => videoTo(videoFrom(props, video.value), remadeFrom(props.n, video.value)))

const placedOn = (one: Bake) => (one.placed_on === null ? 'the render' : `edit ${one.placed_on}`)

/* The video shown, by number, which compare starts from; none on a render's view. */
const filmed = computed(() => (props.n === undefined ? undefined : Number(props.n)))

const grid = computed(() => (detail.value ? sourceGrid(detail.value, filmed.value) : null))

/* A tile's thumbnail: the photograph's own bytes, else the render's thumbnail. */
const tileSrc = (tile: PickTile) =>
  tile === null ? photoUrl(place.value) : thumbAt({ ...place.value, ...tile })

/* A video side is named by query: `n` the one compare started from, `withN` the one picked. */
function compare(other: PickTile): void {
  const query = { n: props.n, withN: other?.video }
  void router.push(
    other === null
      ? { name: 'compare-photo', params: params.value, query }
      : {
          name: 'compare',
          params: {
            ...params.value,
            withFlow: other.flow,
            withVersion: `v${other.version}`,
            withSeed: other.seed,
          },
          query,
        },
  )
}

/* The images `h` `l` step through, and where this one stands among them. */
const order = computed(() => (detail.value ? rowOrder(detail.value) : []))
const index = computed(() => placeOf(order.value, place.value))

/* Show the image `by` steps away in place of this one; held at either end. */
function step(by: -1 | 1): void {
  const next = stepped(order.value, place.value, by)
  if (next === null) return
  void router.replace({
    name: 'render',
    params: { ...params.value, flow: next.flow, version: `v${next.version}`, seed: next.seed },
  })
}

/* The Hub, focused on the shown image's cell, named by digest: the view knows it,
   not the source's name `store.focus.hub` keys on. `h` `l` cross flows, so the
   cell may not be the one this view was opened from. */
const hubCell = computed(() => ({
  name: 'hub',
  params: { collection: props.collection },
  state: { cell: { digest: props.digest, flow: props.flow } },
}))

/* After a delete, unless the operator has left this view meanwhile: the Hub on the deleted
   render's cell, or the view of the image a deleted video was made from. */
const { through } = useDeletion({
  reload: () => store.reloadHub(),
  open: () => {
    if (video.value === null) void router.push(hubCell.value)
    else void router.replace(sourceView(video.value.edit))
  },
})

/* The question `⇧⌫` and *Delete* ask on this view, and what *Yes* runs. */
const asked = computed(() => {
  const { n } = props
  if (n !== undefined && video.value !== null) {
    const shown = video.value
    return { ...videoDeletion(n, shown.motion), run: through(() => discardVideo(place.value, n, shown)) }
  }
  if (detail.value === null) return null
  return { ...deletion(detail.value.bakes, detail.value.videos), run: through(() => deleteRender(place.value)) }
})

useKeys('screen', [
  { id: 'previous', keys: plain('KeyH', 'ArrowLeft'), label: 'previous image', run: () => step(-1) },
  { id: 'next', keys: plain('KeyL', 'ArrowRight'), label: 'next image', run: () => step(1) },
  {
    id: 'chain-down',
    keys: plain('KeyJ', 'ArrowDown'),
    label: 'down the chain',
    run: () => walk(1),
    when: () => rows.value.length > 0,
  },
  {
    id: 'chain-up',
    keys: plain('KeyK', 'ArrowUp'),
    label: 'up the chain',
    run: () => walk(-1),
    when: () => rows.value.length > 0,
  },
  {
    id: 'play',
    keys: plain('Space'),
    label: 'play or pause',
    run: () => player.value?.toggle(),
    when: () => video.value?.state === 'made' && !isControl(document.activeElement),
  },
  {
    id: 'draft-from',
    keys: [shifted('KeyD')],
    label: 'draft from this',
    run: () => (drafting.value = true),
    when: () => offered(props.k, props.n) && detail.value !== null,
  },
  {
    id: 'compare',
    keys: [shifted('KeyC')],
    label: 'compare with…',
    run: () => (picking.value = true),
    when: () => comparable(props.k, props.n, video.value) && grid.value !== null,
  },
  {
    id: 'place',
    keys: [shifted('KeyP')],
    label: 'place a tattoo',
    run: () => void router.push(offerTo(props)),
    when: () => offered(props.k, props.n) && detail.value !== null,
  },
  {
    id: 'make-video',
    keys: [shifted('KeyV')],
    get label() {
      return remadeFrom(props.n, video.value) === undefined ? 'make a video' : 'make another'
    },
    run: () => void router.push(making.value),
    when: () => detail.value !== null && videoOffered(props.k, bake.value, props.n, video.value),
  },
  {
    id: 'delete',
    keys: [shifted('Backspace')],
    label: props.n === undefined ? 'delete this render' : 'delete this video',
    run: () => (deleting.value = true),
    when: () => detail.value !== null && (offered(props.k, props.n) || removable(video.value)),
  },
  {
    id: 'back',
    keys: plain('Escape'),
    label: 'back',
    run: () => void router.push(hubCell.value),
  },
])

onMounted(async () => {
  try {
    const read = await renderDetail(place.value)
    // Read before the view is drawn: a video's image and actions come from its record.
    if (props.n !== undefined) video.value = await videoDetail(place.value, props.n)
    detail.value = read
    if (shown.value !== null) bake.value = await bakeDetail(place.value, shown.value)
  } catch (reason) {
    refusal.value = (reason as Error).message
  }
})
</script>

<template>
  <RefusalPage v-if="refusal" :refusal="refusal" />
  <section v-else-if="detail" class="large">
    <div class="large__media">
      <VideoPlayer
        v-if="n !== undefined && video?.state === 'made'"
        ref="player"
        :src="clipAt(place, n)"
        :poster="media"
        :label="`video ${n} of ${alt}`"
      />
      <img v-else :src="media" :alt="alt" />
    </div>
    <aside class="large__sheet" data-sheet>
      <span class="section-label">
        {{ detail.flow }} · v{{ detail.version }} · seed {{ detail.seed
        }}<template v-if="n !== undefined"> · video {{ n }}</template
        ><template v-if="index >= 0">
          · {{ index + 1 }} of {{ order.length }}</template
        >
      </span>
      <span class="large__head mono" data-heading>
        v{{ detail.version }}<template v-if="detail.kind">
          · {{ detail.kind }} of v{{ detail.came_from }}</template
        ><template v-if="detail.approved_at !== null">
          · approved {{ clock(detail.approved_at) }}</template
        ><template v-if="detail.damaged === null">
          · count {{ detail.count }}<template v-if="detail.seeds.length">
            · seeds {{ detail.seeds.join(', ') }}</template
          ></template
        ><template v-else> · damaged</template>
      </span>
      <p v-if="detail.damaged" class="large__refusal">
        <span class="refusal__mark" />{{ detail.damaged }}
      </p>
      <img class="large__photo" :src="photoUrl(place)" alt="the photograph" data-photo />
      <div class="large__actions">
        <div v-if="video?.state === 'queued'" class="large__group">
          <button class="btn btn-secondary" type="button" data-take-back @click="withdraw">Take back</button>
        </div>
        <div v-if="retryable(video)" class="large__group">
          <button class="btn btn-secondary" type="button" data-queue-again @click="again">Queue again</button>
        </div>
        <div v-if="offered(k, n)" class="large__group">
          <button
            class="btn btn-secondary"
            type="button"
            data-draft-from
            @click="drafting = true"
          >
            Draft from this<KeyHint command="draft-from" />
          </button>
        </div>
        <div v-if="comparable(k, n, video)" class="large__group">
          <button
            class="btn btn-secondary"
            type="button"
            data-compare
            @click="picking = true"
          >
            Compare with…<KeyHint command="compare" />
          </button>
        </div>
        <div v-if="offered(k, n)" class="large__group">
          <RouterLink class="btn btn-secondary" :to="offerTo(props)" data-place
            >Place a tattoo<KeyHint command="place"
          /></RouterLink>
        </div>
        <div v-if="videoOffered(k, bake, n, video)" class="large__group">
          <RouterLink class="btn btn-secondary" :to="making" data-make-video
            >{{ remadeFrom(n, video) === undefined ? 'Make a video' : 'Make another'
            }}<KeyHint command="make-video"
          /></RouterLink>
        </div>
        <div v-if="offered(k, n)" class="large__group">
          <button
            class="btn btn-secondary"
            type="button"
            data-delete
            @click="deleting = true"
          >
            Delete<KeyHint command="delete" />
          </button>
        </div>
        <div v-if="removable(video)" class="large__group">
          <button
            class="btn btn-secondary"
            type="button"
            data-discard-video
            @click="deleting = true"
          >
            Delete<KeyHint command="delete" />
          </button>
        </div>
        <div class="large__group">
          <RouterLink class="btn btn-secondary" :to="hubCell"
            >Back to Hub<KeyHint command="back" /></RouterLink
          >
        </div>
      </div>
      <p v-if="refused" class="large__refusal"><span class="refusal__mark" />{{ refused }}</p>
      <BakeChain
        v-if="detail.bakes.length || detail.videos.length"
        :bakes="detail.bakes"
        :videos="detail.videos"
        :k="k"
        :n="n"
        :params="params"
      />
      <dl v-if="video" class="large__fields" data-video-record>
        <dt class="mono">state</dt>
        <dd>{{ video.state }}<template v-if="video.reason"> · {{ video.reason }}</template></dd>
        <template v-if="video.motion !== null">
          <dt class="mono">motion</dt>
          <dd>{{ video.motion }}</dd>
        </template>
        <dt class="mono">prompt</dt>
        <dd>{{ video.prompt }}<template v-if="video.edited"> · edited</template></dd>
        <dt class="mono">seed</dt>
        <dd>{{ video.seed }}</dd>
        <dt class="mono">size</dt>
        <dd>{{ video.size[0] }}×{{ video.size[1] }}</dd>
        <dt class="mono">made from</dt>
        <dd>{{ video.edit === null ? 'the render' : `edit ${video.edit}` }}</dd>
        <dt class="mono">at</dt>
        <dd>{{ clock(Date.parse(video.at) / 1000) }}</dd>
      </dl>
      <template v-if="bake">
        <p v-if="bake.state === 'queued'" class="large__head mono" data-queued>
          queued · the image it was placed on, until the next session bakes it
        </p>
        <dl class="large__fields" data-bake-record>
          <dt class="mono">placed on</dt>
          <dd>{{ placedOn(bake) }}</dd>
          <dt class="mono">edit</dt>
          <dd>{{ bake.edit }}</dd>
          <dt class="mono">baked</dt>
          <dd>{{ bake.baked_at === null ? 'queued' : clock(bake.baked_at) }}</dd>
        </dl>
      </template>
      <dl class="large__fields">
        <template v-for="(tags, name) in detail.fields" :key="name">
          <dt class="mono">{{ name }}</dt>
          <dd>{{ tags.join(' · ') }}</dd>
        </template>
      </dl>
    </aside>
    <ComparePick
      v-if="picking && grid"
      :from="{ flow: detail.flow, version: detail.version, seed: detail.seed, video: filmed }"
      :grid="grid"
      :src="tileSrc"
      @pick="compare"
      @close="picking = false"
    />
    <DraftDialog
      v-if="drafting"
      :collection="collection"
      :images="[{ digest, flow, version: place.version, seed }]"
      :targets="detail.targets"
      @close="drafting = false"
    />
    <ConfirmDialog
      v-if="deleting && asked"
      marker="delete"
      :title="asked.title"
      :name="asked.name"
      :run="asked.run"
      @close="deleting = false"
    />
  </section>
</template>
