import { defineStore, storeToRefs } from 'pinia'
import { computed, ref, watch, type Ref } from 'vue'
import { planOf } from '../bars'
import { hub as readHub, renderOffer } from '../api'
import type { HubCell, HubInfo, JobSlot, RenderOffer } from '../types'
import { videoOffer as readVideoOffer } from '../videoSessionApi'
import type { VideoRunOffer } from '../wireVideo'
import { useLiveStore } from './live'

const NO_OFFER: RenderOffer = {
  disabled: null,
  images: 0,
  others: 0,
  bakes: 0,
  other_bakes: 0,
  refused: null,
}

const NO_VIDEOS: VideoRunOffer = { disabled: null, queued: 0, others: 0 }

/* A cell's key in the maps of refusals and running stages. */
export function at(name: string, flow: string): string {
  return `${name}|${flow}`
}

/* The open collection, one copy for every screen of it: its hub, the stages running
   in its cells and their refusals, and its Render and video offers and dialogs, which
   have no URL of their own (design spec §1 rule 8). */
export const useCollectionStore = defineStore('collection', () => {
  const live = useLiveStore()
  const { jobs, billing, renderRunning, activeRender } = storeToRefs(live)
  const name = ref<string | null>(null)
  const hub = ref<HubInfo | null>(null)
  /* The stage running in a cell, by `source|flow`, from the job's reports. */
  const running = ref<Record<string, string>>({})
  /* Each cell's refusal from a tick or from the job, by `source|flow`. */
  const refusals = ref<Record<string, string>>({})
  const offer = ref<RenderOffer>({ ...NO_OFFER })
  const dialog = ref(false)
  const videoOffer = ref<VideoRunOffer>({ ...NO_VIDEOS })
  const videoDialog = ref(false)
  /* The hub's focus, by its spot's name, written on every move: the Back button and a
     tab switch come back to it. */
  const focus = ref<{ hub: string | null }>({ hub: null })
  /* A render session running for this collection, among those it renders. */
  const rendering = computed(
    () =>
      renderRunning.value &&
      name.value !== null &&
      (activeRender.value?.collections.includes(name.value) ?? false),
  )
  /* The plan of the session this surface runs, for any collection, or null. */
  const plan = computed(() => planOf(jobs.value.render))
  /* A Prepare running for this collection, not another's. */
  const preparing = computed(
    () => jobs.value.prepare?.state === 'running' && jobs.value.prepare.collection === name.value,
  )
  /* The newest offer requests; an answer to an older one is dropped. */
  let asked = 0
  let videosAsked = 0

  /* Hold `collection`, or none off a collection's screens; another collection starts from nothing. */
  function open(collection: string | null): void {
    if (name.value === collection) return
    name.value = collection
    hub.value = null
    running.value = {}
    refusals.value = {}
    offer.value = { ...NO_OFFER }
    dialog.value = false
    videoOffer.value = { ...NO_VIDEOS }
    videoDialog.value = false
    focus.value = { hub: null }
    asked += 1
    videosAsked += 1
  }

  /* Read the held collection with `read` into `into`, unless another collection is held by then. */
  async function reload<T>(read: (collection: string) => Promise<T>, into: Ref<T | null>): Promise<T> {
    const collection = name.value ?? ''
    const found = await read(collection)
    if (name.value === collection) into.value = found
    return found
  }

  /** Read the hub again; a refusal is thrown to the caller, who decides where it shows. */
  const reloadHub = () => reload(readHub, hub)

  /* Read the offer again. One that cannot be read is refused, so its reason shows. */
  async function check(): Promise<void> {
    const mine = ++asked
    const collection = name.value ?? ''
    let found: RenderOffer
    try {
      found = await renderOffer(collection)
    } catch (reason) {
      const message = (reason as Error).message
      found = { ...offer.value, disabled: message, refused: message }
    }
    if (mine === asked) offer.value = found
  }

  function openDialog(): void {
    const { images, others, bakes, other_bakes } = offer.value
    if (images + others + bakes + other_bakes > 0 && offer.value.disabled === null) {
      dialog.value = true
    }
  }

  function closeDialog(): void {
    dialog.value = false
    void check()
  }

  /* Read the video offer again. One that cannot be read is refused, so its reason shows. */
  async function checkVideos(): Promise<void> {
    const mine = ++videosAsked
    let found: VideoRunOffer
    try {
      found = await readVideoOffer(name.value ?? '')
    } catch (reason) {
      found = { ...videoOffer.value, disabled: (reason as Error).message }
    }
    if (mine === videosAsked) videoOffer.value = found
  }

  /* Open the video dialog over the videos queued here or in another collection. */
  function openVideoDialog(): void {
    const { queued, others, disabled } = videoOffer.value
    if (queued + others > 0 && disabled === null) videoDialog.value = true
  }

  function closeVideoDialog(): void {
    videoDialog.value = false
    void checkVideos()
  }

  /* Put `found` on its source's cell. */
  function apply(source: string, flow: string, found: HubCell): void {
    const held = hub.value?.sources.find((one) => one.name === source)
    if (held) held.cells = { ...held.cells, [flow]: found }
  }

  live.listen('snapshot', (data) => {
    const found = data.hub
    if (found && found.collection === name.value) hub.value = found
  })
  live.listen('cell', (event) => {
    const here = at(event.source, event.flow)
    apply(event.source, event.flow, event.cell)
    if (event.state === 'start' && event.stage) running.value[here] = event.stage
    else delete running.value[here]
    if (event.state === 'refused' && event.message) refusals.value[here] = event.message
    else if (event.state === 'done') delete refusals.value[here]
  })

  /* Whether a slot's job started or ended, while a collection is open; null otherwise. */
  function moved(slot: JobSlot | null, before: JobSlot | null): 'started' | 'ended' | null {
    const was = before?.state === 'running'
    if (was === (slot?.state === 'running') || name.value === null) return null
    return was ? 'ended' : 'started'
  }
  /* A job that ends changes the cells and the images. */
  function ended(): void {
    void reloadHub().catch(() => undefined)
  }
  /* A Prepare's end changes the offer and clears the cells its reports marked running. */
  watch(() => jobs.value.prepare, (slot, before) => {
    if (moved(slot, before) !== 'ended') return
    running.value = {}
    void check()
    ended()
  })
  /* A render that starts or ends changes the offer: it holds Render back. */
  watch(() => jobs.value.render, (slot, before) => {
    const move = moved(slot, before)
    if (move === null) return
    void check()
    if (move === 'ended') ended()
  })
  /* A video session that starts or ends changes the video offer: it holds the dialog back,
     and a made video is queued no more. */
  watch(() => jobs.value.video, (slot, before) => {
    if (moved(slot, before) !== null) void checkVideos()
  })
  /* A landed image is short no more, so the bar's waiting count is read again. */
  watch(
    () => plan.value?.done,
    (done, before) => {
      if (done !== undefined && before !== undefined && name.value !== null) void check()
    },
  )
  watch(
    () => billing.value?.pod,
    () => {
      if (name.value !== null) void check()
    },
  )
  /* The video project's pod or volume band holds the video offer back. */
  watch(
    () => `${billing.value?.video.pod} ${billing.value?.video.volume?.state}`,
    () => {
      if (name.value !== null) void checkVideos()
    },
  )

  return {
    name,
    hub,
    running,
    refusals,
    offer,
    dialog,
    videoOffer,
    videoDialog,
    focus,
    rendering,
    plan,
    preparing,
    open,
    reloadHub,
    check,
    openDialog,
    closeDialog,
    checkVideos,
    openVideoDialog,
    closeVideoDialog,
    apply,
  }
})
