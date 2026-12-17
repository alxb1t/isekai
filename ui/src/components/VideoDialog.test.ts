import { expect } from 'vitest'
import { spec } from '../test/spec'
import {
  allRemoved,
  confirmation,
  drawnVideos,
  makeTitle,
  NOTHING_LEFT,
  outOf,
  rentsNothing,
  tile,
  videoKey,
  videoReason,
} from '../videoSession'
import type { SessionVideo, VideoQuote, VideoRow } from '../wireVideo'

const video = (collection: string, k: number, flow = 'f', edit: number | null = null): SessionVideo => ({
  collection,
  run: 'r1',
  digest: 'd1',
  flow,
  version: 1,
  seed: '7',
  video: k,
  edit,
  name: 'ada.jpg',
  motion: k === 1 ? 'breathing' : null,
  state: 'waiting',
  message: null,
})

const row = (collection: string, videos: SessionVideo[]): VideoRow => ({
  collection,
  videos,
  refused: null,
})

const quoteOf = (rows: VideoRow[]): VideoQuote => ({
  collections: rows,
  estimate: {
    seconds: 1680,
    limit_s: 2520,
    boot_s: 480,
    models_s: 360,
    teardown_s: 120,
    ceiling_s: 7200,
  },
  price: { about: 0.52, at_most: 0.78, keep_open: 0.03 },
  disabled: null,
})

spec('ui:video-quote:the-dialog-confirms-what-it-shows', () => {
  const rows = [row('a', [video('a', 1), video('a', 2)]), row('b', [video('b', 1)]), row('c', [video('c', 1)])]
  // Video 2 of `a` is taken out, `c` unticked with its video out too, and the volume kept.
  const out = new Map([video('a', 2), video('c', 1)].map((one) => [videoKey(one), outOf(one)]))
  const shown = quoteOf([row('a', [video('a', 1)]), row('b', [video('b', 1)])])

  const sent = confirmation(rows, new Set(['a', 'b']), out, shown, true)

  expect(sent).toEqual({
    collections: ['a', 'b'],
    keepOpen: true,
    limitS: 2520,
    videos: 2,
    without: [{ collection: 'a', run: 'r1', flow: 'f', version: 1, seed: '7', video: 2 }],
  })
  expect(makeTitle(sent.videos)).toBe('Make 2 videos')
  expect(makeTitle(1)).toBe('Make 1 video')
})

spec('ui:video-quote:the-dialog-confirms-what-it-shows', () => {
  // A tile is its render's still, or its bake's, captioned by its source and its motion.
  const made = tile(video('my c', 1))
  expect([made.name, made.motion]).toEqual(['ada', 'breathing'])
  expect(made.src).toBe('/api/c/my%20c/renders/d1/f/v1/7/thumb')
  const baked = tile(video('my c', 2, 'f', 3))
  expect(baked.src).toBe('/api/c/my%20c/renders/d1/f/v1/7/edit/3/thumb')
  expect(baked.motion).toBe('its own prompt')
})

spec('ui:video-quote:the-quote-is-the-verbs', () => {
  // A quote priced at nothing rents nothing: every clip is on disk.
  const rows = [row('a', [video('a', 1)])]
  expect(rentsNothing(quoteOf(rows))).toBe(false)
  const free = { ...quoteOf(rows), price: { about: 0, at_most: 0, keep_open: 0 } }
  expect(rentsNothing(free)).toBe(true)
  expect(rentsNothing(null)).toBe(false)
})

spec('ui:video-quote:an-emptied-row-reads-all-removed', () => {
  const rows = [row('a', [video('a', 1), video('a', 2, 'g')]), row('b', [video('b', 1)])]
  const key = (one: SessionVideo) => videoKey(one)
  const partly = new Set([key(video('a', 1))])
  const emptied = new Set([key(video('a', 1)), key(video('a', 2, 'g'))])

  expect(drawnVideos(rows[0], new Set()).map((one) => one.flow)).toEqual(['f', 'g'])
  expect(drawnVideos(rows[0], partly).map((one) => one.flow)).toEqual(['g'])
  expect(allRemoved(rows[0], partly)).toBe(false)
  expect(allRemoved(rows[0], emptied)).toBe(true)
  expect(drawnVideos(rows[0], emptied)).toEqual([])
  // An emptied row is sent nowhere, so it cannot be ticked into a session.
  const sent = confirmation(rows, new Set(['a', 'b']), new Map(), quoteOf(rows), false)
  expect(sent.collections).toEqual(['a', 'b'])
  const out = new Map([...rows[0].videos].map((one) => [videoKey(one), outOf(one)]))
  expect(confirmation(rows, new Set(['a', 'b']), out, quoteOf(rows), false).collections).toEqual(['b'])
  // Every row emptied leaves nothing to make.
  expect(videoReason(rows, emptied, null)).toBeNull()
  const every = new Set([...emptied, key(video('b', 1))])
  expect(videoReason(rows, every, null)).toBe(NOTHING_LEFT)
  expect(videoReason(rows, partly, 'refused')).toBe('refused')
})
