import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { checkBilling as askBilling, runningSessions, stopJob } from '../api'
import type {
  Billing,
  Events,
  FileState,
  JobKind,
  JobSlot,
  JobSlots,
  RunningRender,
  RunningSession,
} from '../types'
import { videoCounts } from '../videoSession'
import type { ProjectBilling } from '../wire'

/* `band` is the window volume past its end or unanswered; the wire types its state `str`. */
/* Whether one project's pod may be billing or its window is past its end. */
function projectAlerts(found: ProjectBilling): boolean {
  return found.pod || found.volume?.state === 'band'
}

/* Whether either project, the image's or the video's, holds such an alert. */
export function alerting(found: Billing | null): boolean {
  return found !== null && [found, found.video].some(projectAlerts)
}

/* `mm:ss` of a span in seconds. e.g. 401 -> "06:41" */
export function clock(seconds: number): string {
  const whole = Math.max(0, Math.floor(seconds))
  const minutes = String(Math.floor(whole / 60)).padStart(2, '0')
  return `${minutes}:${String(whole % 60).padStart(2, '0')}`
}

/* An ended job's receipt: its state, or how many videos a session that was not
   stopped left unmade. e.g. "last: video · 1 failed" */
export function receipt(slot: JobSlot): string {
  const videos = slot.state === 'stopped' ? [] : (slot.session?.videos ?? [])
  const failed = videos.filter((one) => one.state === 'failed').length
  return `last: ${slot.kind} · ${failed ? `${failed} failed` : slot.state}`
}

/* Every collection a job renders, its own first. */
export function collectionsOf(slot: JobSlot): string[] {
  return slot.collections ?? [slot.collection]
}

/* The disk's running records, one render per id, in recorded traversal order.
   Records without that metadata retain the order first read. */
export function grouped(found: RunningSession[]): RunningRender[] {
  const renders = new Map<string, RunningRender>()
  for (const one of found) {
    const held = renders.get(one.id)
    if (held) {
      if (!held.collections.includes(one.collection)) held.collections.push(one.collection)
    } else
      renders.set(one.id, {
        collections: [...(one.collection_order ?? [one.collection])],
        id: one.id,
        started: one.started,
      })
  }
  return [...renders.values()]
}

/* What the stream names: the collection the screen shows and the import it has open. */
interface Target {
  collection: string | null
  staging: string | null
}

/* The kinds of event the stream sends. */
const KINDS = ['snapshot', 'job', 'billing', 'cell', 'file'] as const satisfies readonly (keyof Events)[]
type Kind = (typeof KINDS)[number]
const listed: [Exclude<keyof Events, Kind>] extends [never] ? true : never = true
type Handler<K extends Kind> = (data: Events[K]) => void

/* The job slots, billing and the open import's files, live, for every screen,
   from the page's one stream. Every connect brings a snapshot, so opening it
   again for another collection or import loses nothing. */
export const useLiveStore = defineStore('live', () => {
  /* Each kind's job, running or ended; a job event replaces its own kind's alone. */
  const jobs = ref<JobSlots>({ prepare: null, render: null, video: null })
  const billing = ref<Billing | null>(null)
  /* The first snapshot has arrived: until it does, nothing is known. */
  const loaded = ref(false)
  /* Now, in milliseconds, a second at a time: one clock for every running timer. */
  const now = ref(Date.now())
  /* The followed import's files, by upload id. */
  const files = ref<Record<string, FileState>>({})
  /* Disk liveness also sees renders started outside this surface. */
  const activeSessions = ref<RunningSession[]>([])
  /* Why the last read of them failed; while set, their last answer may be stale. */
  const sessionsRefusal = ref<string | null>(null)
  const slotRender = computed(() => {
    const held = jobs.value.render
    return held?.state === 'running' && held.session ? held : null
  })
  const activeRender = computed<RunningRender | null>(() => {
    const held = slotRender.value
    if (held?.session)
      return { collections: collectionsOf(held), id: held.session.id, started: held.session.started }
    return grouped(activeSessions.value)[0] ?? null
  })
  const renderRunning = computed(() => activeRender.value !== null)
  /* The time since `started`, a second at a time. */
  const since = (started: string) => clock((now.value - Date.parse(started)) / 1000)
  /* Each running session's clock for the app bar, null where none runs. */
  const clocks = computed(() => {
    const video = jobs.value.video
    return {
      render: activeRender.value ? since(activeRender.value.started) : null,
      video: video?.state === 'running' && video.session ? since(video.session.started) : null,
    }
  })
  /* Whether what `renderRunning` says is current: the slot's, or a read that answered. */
  const renderConfirmed = computed(() => slotRender.value !== null || sessionsRefusal.value === null)
  const target: Target = { collection: null, staging: null }
  const handlers: { [K in Kind]: Set<Handler<K>> } = {
    snapshot: new Set(),
    job: new Set(),
    billing: new Set(),
    cell: new Set(),
    file: new Set(),
  }
  let stream: EventSource | null = null
  setInterval(() => (now.value = Date.now()), 1000)
  let readingSessions = false
  async function refreshSessions(): Promise<void> {
    if (readingSessions) return
    readingSessions = true
    try {
      activeSessions.value = (await runningSessions()).sessions
      sessionsRefusal.value = null
    } catch (reason) {
      // A failed read is no evidence a render ended, so the last answer stays,
      // named as unconfirmed rather than shown as fact.
      sessionsRefusal.value = (reason as Error).message
    } finally {
      readingSessions = false
    }
  }
  setInterval(() => {
    if (stream) void refreshSessions()
  }, 2000)

  /* Each event of `kind`, on every stream this page opens; returns the way to stop. */
  function listen<K extends Kind>(kind: K, handler: Handler<K>): () => void {
    const found = handlers[kind]
    found.add(handler)
    return () => found.delete(handler)
  }

  function emit<K extends Kind>(kind: K, data: Events[K]): void {
    for (const handler of handlers[kind]) handler(data)
  }

  /* Name a collection, an import, or both; the stream opens again only when either changes. */
  function follow(next: Partial<Target>): void {
    const collection = next.collection !== undefined ? next.collection : target.collection
    const staging = next.staging !== undefined ? next.staging : target.staging
    if (stream && collection === target.collection && staging === target.staging) return
    if (staging !== target.staging) files.value = {}
    target.collection = collection
    target.staging = staging
    open()
    void refreshSessions()
  }

  function open(): void {
    stream?.close()
    const query = new URLSearchParams()
    if (target.collection !== null) query.set('collection', target.collection)
    if (target.staging !== null) query.set('staging', target.staging)
    const named = query.toString()
    const opened = new EventSource(named ? `/events?${named}` : '/events')
    stream = opened
    for (const kind of KINDS)
      opened.addEventListener(kind, (event) => {
        emit(kind, JSON.parse((event as MessageEvent<string>).data))
      })
  }

  /* This store's own handlers, registered first, so every other one reads what they keep. */
  listen('snapshot', (found) => {
    jobs.value = found.jobs
    billing.value = found.billing
    files.value = found.files ?? {}
    loaded.value = true
  })
  listen('job', (data) => hold(data))
  listen('billing', (data) => (billing.value = data))
  listen('file', (data) => {
    const { upload, ...state } = data
    files.value = { ...files.value, [upload]: state }
  })

  /* Put `slot` in its kind's slot, leaving the other kind's as it is. */
  function hold(slot: JobSlot): void {
    jobs.value = { ...jobs.value, [slot.kind]: slot }
  }

  /* Stop `kind`'s running job; a refusal is thrown for the screen to show. */
  async function stop(kind: JobKind): Promise<void> {
    await stopJob(kind)
  }

  /* Ask gpunit again what may be billing; a refusal is thrown for the screen to show. */
  async function checkBilling(): Promise<void> {
    billing.value = (await askBilling()).billing
  }

  /* Each stage's cells done against its total, and the time since the start.
     e.g. "tag 6 of 6 · caption 3 of 6 · sheet 0 of 6 · 00:35" */
  function prepareTotals(held: JobSlot | null): string {
    const progress = held?.progress
    if (!progress) return ''
    const elapsed = (now.value - Date.parse(progress.started)) / 1000
    const stages = progress.stages.map((one) => `${one.stage} ${one.done} of ${one.of}`)
    return [...stages, clock(elapsed)].join(' · ')
  }

  /* A running render's images against its total, and its clock against its limit.
     e.g. "image 1 of 2 · 06:41 of ≤10:30" */
  function renderTotals(held: JobSlot | null): string {
    const session = held?.session
    if (held?.kind !== 'render' || held.state !== 'running' || !session) return ''
    return `image ${session.images.length} of ${session.of} · ${since(session.started)} of ≤${clock(session.limit)}`
  }

  /* A running video session's videos reported against those asked, `models` while they
     land, and its clock against its limit.
     e.g. "video 0 of 2 · models · 05:40 of ≤28:30" */
  function videoTotals(held: JobSlot | null): string {
    const session = held?.session
    if (held?.kind !== 'video' || held.state !== 'running' || !session) return ''
    return [
      `video ${videoCounts(session).reported} of ${session.of}`,
      ...(session.steps.models === 'starting' ? ['models'] : []),
      `${since(session.started)} of ≤${clock(session.limit)}`,
    ].join(' · ')
  }

  return {
    jobs,
    billing,
    loaded,
    now,
    files,
    renderRunning,
    activeRender,
    activeSessions,
    sessionsRefusal,
    renderConfirmed,
    clocks,
    follow,
    listen,
    hold,
    stop,
    checkBilling,
    prepareTotals,
    renderTotals,
    videoTotals,
  }
})

/** One project's state on the billing page, from what is known of it and whether its
    session runs. A running render that is not `confirmed` never hides an alert. */
export function billingState(found: ProjectBilling | null, running: boolean, confirmed = true): string {
  if (!found) return 'pending'
  if (running && confirmed) return 'running'
  if (projectAlerts(found)) return 'alert'
  if (running) return 'running'
  return found.volume ? 'open' : 'quiet'
}
