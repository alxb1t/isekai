import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, expect, vi } from 'vitest'
import { useDrawerStore } from '../stores/drawer'
import { type Key, type Press, useKeyStore } from '../stores/keys'
import { useLiveStore } from '../stores/live'
import { spec } from '../test/spec'
import {
  type DrawerActs,
  ending,
  failures,
  madeAt,
  nothingBilling,
  sessionGrids,
  clipOf,
  videoCounts,
  videoDrawerKeys,
  videoSteps,
} from '../videoSession'
import type { Job, JobSession } from '../wire'
import type { SessionVideo } from '../wireVideo'
import drawer from './VideoDrawer.vue?raw'

beforeEach(() => {
  setActivePinia(createPinia())
})

const DRAWER: Key = { code: 'Semicolon', ctrl: true }

const video = (k: number, state: SessionVideo['state'] = 'waiting', collection = 'a'): SessionVideo => ({
  collection,
  run: 'r1',
  digest: 'd1',
  flow: 'f',
  version: 1,
  seed: '7',
  video: k,
  edit: null,
  name: 'ada.jpg',
  motion: 'breathing',
  state,
  message: state === 'failed' ? 'the clip did not land' : null,
})

/* A video session of `videos` with its steps so far. */
const session = (videos: SessionVideo[], steps: Record<string, string> = {}): JobSession => ({
  id: 's1',
  started: '2026-12-17T14:00:00Z',
  limit: 1710,
  of: videos.length,
  ended: null,
  steps: { 'volume up': '', pod: '', models: '', teardown: '', 'volume down': '', ...steps },
  images: [],
  videos,
})

/* Each tile's state, by collection. */
const states = (held: JobSession, running: boolean) =>
  sessionGrids(held, running).map((one) => one.tiles.map((tile) => tile.state))

/* A keydown as the listener reads it: no modifier, outside any field, unless given. */
function press(code: string, given: Partial<Press> = {}): Press {
  const event = {
    code,
    shiftKey: false,
    metaKey: false,
    ctrlKey: false,
    altKey: false,
    defaultPrevented: false,
    target: null,
    preventDefault: () => {
      event.defaultPrevented = true
    },
    ...given,
  }
  return event
}

spec('ui:video-drawer:the-steps-and-tiles-follow-the-job', () => {
  const ready = { 'volume up': 'done', pod: 'ready', models: 'done' }
  const held = session([video(1, 'made'), video(2)], ready)

  const steps = Object.fromEntries(videoSteps(held, true).map((one) => [one.name, one]))
  expect(Object.keys(steps)).toEqual([
    'volume up',
    'pod boot',
    'models',
    'videos',
    'teardown',
    'volume down',
  ])
  expect(steps.videos).toEqual({ name: 'videos', state: 'running', note: 'video 1 of 2' })
  expect(states(held, true)).toEqual([['made', 'running']])
  expect(videoCounts(held)).toEqual({ made: 1, reported: 1 })

  // While the models land, no video runs and the videos step waits.
  const landing = session([video(1), video(2)], { pod: 'ready', models: 'starting' })
  expect(states(landing, true)).toEqual([['waiting', 'waiting']])
  expect(videoSteps(landing, true)[3].state).toBe('')

  // A grid per collection, in the order the session makes them.
  const two = session([video(1, 'made'), video(1, 'waiting', 'b'), video(2)], ready)
  expect(sessionGrids(two, true).map((one) => one.collection)).toEqual(['a', 'b'])
  expect(states(two, true)).toEqual([['made', 'waiting'], ['running']])
})

spec('ui:video-drawer:a-chains-tile-names-its-segment', () => {
  const ready = { 'volume up': 'done', pod: 'ready', models: 'done' }
  const said = (videos: SessionVideo[], running = true) =>
    sessionGrids(session(videos, ready), running).flatMap((one) => one.tiles.map((tile) => tile.said))

  // The running video reports its second of two segments: its tile reads it.
  expect(said([{ ...video(1), segments: 2, segment: 2 }])).toEqual(['running 2/2'])
  // A video of one pass has no segment line, and a chain not yet reporting names none.
  expect(said([{ ...video(1), segments: 1 }])).toEqual(['running'])
  expect(said([{ ...video(1), segments: 2 }])).toEqual(['running'])
  // Only the running tile names a segment, and a made one reads its state.
  expect(said([{ ...video(1, 'made'), segments: 2 }, { ...video(2), segments: 2, segment: 1 }])).toEqual([
    'made',
    'running 1/2',
  ])
  expect(said([video(1), { ...video(2), segments: 2, segment: 1 }])).toEqual(['running', 'waiting'])

  // The drawer draws the words, not the state.
  expect(drawer).toContain('data-tile-state>{{ video.said }}')
})

spec('ui:video-drawer:a-failed-video-shows-the-cli-words', () => {
  const held = session([video(1, 'failed'), video(2, 'made')], { pod: 'ready', models: 'done' })
  const grids = sessionGrids(held, true)

  expect(grids[0].tiles.map((one) => one.state)).toEqual(['failed', 'made'])
  expect(failures(grids)).toEqual([
    { key: grids[0].tiles[0].key, text: 'ada · breathing: the clip did not land' },
  ])
  expect(videoSteps(held, true)[3]).toMatchObject({ state: 'done', note: 'video 2 of 2' })
})

spec('ui:video-drawer:a-stop-queues-the-rest-again', () => {
  const held = {
    ...session([video(1, 'made'), video(2)], { pod: 'ready', models: 'done' }),
    ended: '2026-12-17T14:12:00Z',
  }

  expect(states(held, false)).toEqual([['made', 'queued again']])
  const { made } = videoCounts(held)
  expect(ending('stopped', held.ended, made, held.of)).toMatch(/^stopped \d\d:\d\d · 1 of 2 made$/)
})

spec('ui:video-drawer:nothing-is-billing-needs-known-absence', () => {
  const done = { teardown: 'done' }
  const closed = { ...done, 'volume down': 'done' }
  const clear = { pod: false, volume: null }
  const gone = { ...clear, video: clear }
  const open = { pod: false, volume: { state: 'open', ends: null } }
  const pod = { pod: true, volume: null }

  // Kept: the volume still bills, so nothing is said.
  expect(nothingBilling({ ...done, 'volume down': 'kept' }, gone)).toBe(false)
  expect(nothingBilling(closed, gone)).toBe(true)
  // Unknown, or a pod or a volume of either project still recorded, says nothing either.
  expect(nothingBilling(closed, null)).toBe(false)
  expect(nothingBilling(closed, { ...pod, video: clear })).toBe(false)
  expect(nothingBilling(closed, { ...open, video: clear })).toBe(false)
  expect(nothingBilling(closed, { ...clear, video: pod })).toBe(false)
  expect(nothingBilling(closed, { ...clear, video: open })).toBe(false)
  expect(nothingBilling({ teardown: '', 'volume down': 'done' }, gone)).toBe(false)
  // The other kind of session runs: its pod is no alert, so it is not known absent.
  expect(nothingBilling(closed, gone, true)).toBe(false)
})

spec('ui:video-drawer:a-made-video-plays', () => {
  const grids = sessionGrids(session([video(1, 'made'), video(2, 'failed')]), false)
  const state = { focus: { row: 0, column: 0 }, playing: null as string | null, open: true }
  const acts: DrawerActs = {
    move: (to) => (state.focus = { row: 0, column: to === 'column+' ? 1 : 0 }),
    playable: () => madeAt(grids, state.focus) !== null,
    play: () => {
      const found = madeAt(grids, state.focus)
      state.playing = found && clipOf(found.video)
    },
    playing: () => state.playing !== null,
    pause: () => undefined,
    stopPlaying: () => (state.playing = null),
    close: () => (state.open = false),
  }
  const keys = useKeyStore()
  keys.declare('overlay', videoDrawerKeys(acts, DRAWER))

  keys.press(press('Enter'))
  expect(state.playing).toBe('/api/c/a/renders/d1/f/v1/7/videos/1/clip')
  // The player holds the keys: `l` moves nothing under it, and Esc closes it alone.
  keys.press(press('KeyL'))
  expect(state.focus.column).toBe(0)
  keys.press(press('Escape'))
  expect(state.playing).toBeNull()
  expect(state.open).toBe(true)

  // A failed video has no player.
  keys.press(press('KeyL'))
  expect(keys.press(press('Enter'))).toBe(false)
  expect(state.playing).toBeNull()

  keys.press(press('Escape'))
  expect(state.open).toBe(false)
})

spec('ui:video-drawer:both-sessions-switch', () => {
  vi.stubGlobal('fetch', () => new Promise(() => undefined))
  try {
    const live = useLiveStore()
    const drawer = useDrawerStore()
    const keys = useKeyStore()
    const job = (kind: Job['kind'], held: JobSession): Job => ({
      kind,
      state: 'running',
      collection: 'a',
      flow: null,
      stage: null,
      message: null,
      session: held,
    })
    keys.declare('overlay', drawer.switches)
    live.hold(job('render', { ...session([]), id: 'r', videos: undefined }))
    drawer.openOn(['a'], 'r')

    // With the render alone, ⇧V switches nothing.
    expect(keys.press(press('KeyV', { shiftKey: true }))).toBe(false)
    expect(drawer.kind).toBe('render')

    live.hold(job('video', session([video(1)])))
    keys.press(press('KeyV', { shiftKey: true }))
    expect(drawer.kind).toBe('video')
    keys.press(press('KeyG', { shiftKey: true }))
    expect(drawer.kind).toBe('render')
    expect(drawer.open).toBe(true)
  } finally {
    vi.unstubAllGlobals()
  }
})
