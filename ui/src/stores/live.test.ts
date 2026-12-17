import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, expect, vi } from 'vitest'
import { spec } from '../test/spec'
import type { JobSlot, RunningSession } from '../types'
import { billingState, receipt, useLiveStore } from './live'

/* A stream that records where it was opened and whether it was closed, and
   sends what a test hands it to the store's listeners. */
class FakeSource {
  static opened: FakeSource[] = []
  closed = false
  listeners = new Map<string, (event: { data: string }) => void>()
  constructor(readonly url: string) {
    FakeSource.opened.push(this)
  }
  addEventListener(kind: string, listener: (event: { data: string }) => void): void {
    this.listeners.set(kind, listener)
  }
  close(): void {
    this.closed = true
  }
  send(kind: string, data: unknown): void {
    this.listeners.get(kind)?.({ data: JSON.stringify(data) })
  }
}

beforeEach(() => {
  setActivePinia(createPinia())
  FakeSource.opened = []
  vi.stubGlobal('EventSource', FakeSource)
  vi.useFakeTimers()
})

afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

spec('ui:events:one-stream-follows-the-batch-and-the-import', () => {
  const live = useLiveStore()

  live.follow({ collection: 'a' })
  live.follow({ collection: 'a' })
  live.follow({ staging: 's1' })

  expect(FakeSource.opened.map((one) => one.url)).toEqual([
    '/events?collection=a',
    '/events?collection=a&staging=s1',
  ])
  expect(FakeSource.opened.map((one) => one.closed)).toEqual([true, false])
})

spec('ui:events:a-job-event-fills-its-kinds-slot', () => {
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: true, json: async () => ({ sessions: [] }) })))
  const live = useLiveStore()
  live.follow({ collection: 'b' })
  const [stream] = FakeSource.opened
  const slot = { collection: 'b', state: 'running', flow: null, stage: null, message: null }
  const prepare = { ...slot, kind: 'prepare' }
  const session = { id: 's', started: '', ended: null, limit: 1, of: 1, steps: {}, images: [] }
  const render = { ...slot, kind: 'render', session }

  stream.send('snapshot', {
    jobs: { prepare, render: null, video: null },
    billing: { pod: false, volume: null, video: { pod: false, volume: null } },
  })
  stream.send('job', render)

  expect(live.jobs).toEqual({ prepare, render, video: null })
})

/* A render job of one image, running since `started`. */
const rendering = (started: string): JobSlot => ({
  kind: 'render',
  state: 'running',
  collection: 'a',
  flow: null,
  stage: null,
  message: null,
  session: { id: 'r', started, ended: null, limit: 630, of: 1, steps: {}, images: [] },
})

/* A video job since 14:00 with a video in each of `states`, its models step `models`. */
const filming = (
  states: ('waiting' | 'made' | 'failed')[],
  models = 'done',
  state: 'running' | 'done' | 'failed' | 'stopped' = 'running',
): JobSlot => ({
  kind: 'video',
  state,
  collection: 'a',
  flow: null,
  stage: null,
  message: null,
  session: {
    id: 'v',
    started: '2026-12-17T14:00:00Z',
    ended: null,
    limit: 1710,
    of: states.length,
    steps: { models },
    images: [],
    videos: states.map((one, at) => ({
      collection: 'a',
      run: 'r1',
      digest: 'd1',
      flow: 'f',
      version: 1,
      seed: '7',
      video: at + 1,
      edit: null,
      name: 'ada.jpg',
      motion: null,
      state: one,
      message: null,
    })),
  },
})

spec('ui:video-shell:each-running-session-has-a-clock', () => {
  vi.setSystemTime('2026-12-17T14:12:05Z')
  const live = useLiveStore()
  expect(live.clocks).toEqual({ render: null, video: null })

  live.hold(rendering('2026-12-17T14:05:24Z'))
  live.hold(filming(['waiting']))
  expect(live.clocks).toEqual({ render: '06:41', video: '12:05' })

  // An ended session bills no more, so it has no clock.
  live.hold(filming(['made'], 'done', 'done'))
  expect(live.clocks).toEqual({ render: '06:41', video: null })
})

spec('ui:video-shell:the-strip-reads-the-video-job', () => {
  vi.setSystemTime('2026-12-17T14:05:40Z')
  const live = useLiveStore()
  expect(live.videoTotals(filming(['waiting', 'waiting'], 'starting'))).toBe(
    'video 0 of 2 · models · 05:40 of ≤28:30',
  )

  vi.advanceTimersByTime(510_000)
  expect(live.videoTotals(filming(['made', 'made']))).toBe('video 2 of 2 · 14:10 of ≤28:30')
  // A video left unmade is reported too.
  expect(live.videoTotals(filming(['failed', 'waiting']))).toBe('video 1 of 2 · 14:10 of ≤28:30')
  // Another kind's job, and an ended one, read no video totals.
  expect(live.videoTotals(rendering('2026-12-17T14:00:00Z'))).toBe('')
  expect(live.videoTotals(filming(['made'], 'done', 'done'))).toBe('')

  // Idle, the job's outcome, and of a session not stopped how many videos failed.
  expect(receipt(filming(['made', 'made'], 'done', 'done'))).toBe('last: video · done')
  expect(receipt(filming(['made', 'waiting'], 'done', 'stopped'))).toBe('last: video · stopped')
  expect(receipt(filming(['failed', 'waiting'], 'done', 'stopped'))).toBe('last: video · stopped')
  expect(receipt(filming(['made', 'failed'], 'done', 'failed'))).toBe('last: video · 1 failed')
  expect(receipt(filming(['waiting'], 'failed', 'failed'))).toBe('last: video · failed')
  expect(receipt({ ...rendering(''), state: 'done' })).toBe('last: render · done')
})

spec('ui:sessions:a-terminal-render-stays-live', async () => {
  const terminal = {
    schema: { name: 'session', version: 1 },
    collection: 'b',
    id: '20261024T091200Z',
    started: '2026-10-24T09:12:00Z',
    ended: null,
    limit: 1200,
    asked: {},
    steps: {},
    images: [],
    outcome: 'running',
    message: null,
  }
  let records: RunningSession[] = [terminal]
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: true, json: async () => ({ sessions: records }) })))
  const live = useLiveStore()
  live.follow({ collection: null })
  await vi.advanceTimersByTimeAsync(0)
  expect(live.jobs).toEqual({ prepare: null, render: null, video: null })
  expect(live.renderRunning).toBe(true)
  expect(live.activeRender).toEqual({
    collections: ['b'],
    id: terminal.id,
    started: terminal.started,
  })
  // One render's records in two collections are one render.
  records = [terminal, { ...terminal, collection: 'c' }]
  await vi.advanceTimersByTimeAsync(2000)
  expect(live.activeRender?.collections).toEqual(['b', 'c'])
  // Terminal traversal differs from the library's name order; each record
  // carries the complete order, including its own collection's position.
  records = [
    { ...terminal, collection: 'a', collection_order: ['z', 'a'] },
    { ...terminal, collection: 'z', collection_order: ['z', 'a'] },
  ]
  await vi.advanceTimersByTimeAsync(2000)
  expect(live.activeRender?.collections).toEqual(['z', 'a'])
  records = [terminal]
  // A failing read says so, and its last answer never masks a billing alert.
  const answer = { ok: false, status: 409, json: async () => ({ refusal: 'x.json: damaged' }) }
  vi.stubGlobal('fetch', vi.fn(async () => answer))
  await vi.advanceTimersByTimeAsync(2000)
  expect(live.sessionsRefusal).toBe('x.json: damaged')
  const pod = { pod: true, volume: null, video: { pod: false, volume: null } }
  expect(billingState(pod, live.renderRunning, live.renderConfirmed)).toBe('alert')
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: true, json: async () => ({ sessions: records }) })))
  records = []
  await vi.advanceTimersByTimeAsync(2000)
  expect(live.sessionsRefusal).toBeNull()
  expect(live.renderRunning).toBe(false)
  expect(live.activeRender).toBeNull()
})
