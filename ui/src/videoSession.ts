import { bakeThumbAt, thumbAt } from './api'
import { stem } from './cells'
import type { VideoOut } from './videoSessionApi'
import type { SessionVideo, VideoQuote, VideoRow } from './wireVideo'
import { noun } from './words'

/* The video dialog (design spec J10·10): a row per collection with videos queued, its
   videos by flow as tiles of their still, each captioned by its source and motion, less
   those taken out of this session; they stay queued for a later one. */

/** Why the button is off once every video of every row is taken out. */
export const NOTHING_LEFT = 'No video left to make.'

/** One video drawn as a tile: its still, and its caption's two lines. */
export interface VideoTile {
  key: string
  video: SessionVideo
  src: string
  name: string
  motion: string
}

/** Return a video's key across the dialog. e.g. "c|r|f|1|7|2" */
export const videoKey = (one: SessionVideo | VideoOut): string =>
  [one.collection, one.run, one.flow, one.version, one.seed, one.video].join('|')

/** Return what takes `one` out of the session, by its collection, render and number. */
export function outOf(one: SessionVideo): VideoOut {
  const { collection, run, flow, version, seed, video } = one
  return { collection, run, flow, version, seed, video }
}

/** Return `one` as a tile: its render's or its bake's still, its source and motion. */
export function tile(one: SessionVideo): VideoTile {
  return {
    key: videoKey(one),
    video: one,
    src: one.edit === null ? thumbAt(one) : bakeThumbAt(one, one.edit),
    name: stem(one.name),
    motion: one.motion ?? 'its own prompt',
  }
}

/** Return `row`'s videos by flow, less each key in `out` and each flow with none left. */
export function drawnVideos(
  row: VideoRow,
  out: ReadonlySet<string>,
): { flow: string; tiles: VideoTile[] }[] {
  const flows = new Map<string, VideoTile[]>()
  for (const one of row.videos) {
    if (out.has(videoKey(one))) continue
    flows.set(one.flow, [...(flows.get(one.flow) ?? []), tile(one)])
  }
  return [...flows].map(([flow, tiles]) => ({ flow, tiles }))
}

/** Return whether `row` has a video and each is taken out, its key in `out`. */
export function allRemoved(row: VideoRow, out: ReadonlySet<string>): boolean {
  return row.videos.length > 0 && row.videos.every((one) => out.has(videoKey(one)))
}

/** Return why the button is off: `NOTHING_LEFT` once each of `rows` is all removed, else
    `disabled`. */
export function videoReason(
  rows: VideoRow[],
  out: ReadonlySet<string>,
  disabled: string | null,
): string | null {
  return rows.length > 0 && rows.every((row) => allRemoved(row, out)) ? NOTHING_LEFT : disabled
}

/** Return how many videos `quote` makes, across its rows. */
export const videoTotal = (quote: VideoQuote | null): number =>
  quote?.collections.reduce((sum, row) => sum + row.videos.length, 0) ?? 0

/** Return the dialog's title. e.g. 2 -> "Make 2 videos" */
export const makeTitle = (count: number): string => `Make ${count} ${noun(count, 'video')}`

/** What the dialog's ⌘↵ sends: what it shows, and what it took out of the rows it makes. */
export interface Confirmation {
  collections: string[]
  keepOpen: boolean
  limitS: number
  videos: number
  without: VideoOut[]
}

/** Return the confirmation of `quote` over the ticked rows of `rows` not all removed. */
export function confirmation(
  rows: VideoRow[],
  ticked: ReadonlySet<string>,
  out: ReadonlyMap<string, VideoOut>,
  quote: VideoQuote,
  keepOpen: boolean,
): Confirmation {
  const keys = new Set(out.keys())
  const collections = rows
    .filter((row) => ticked.has(row.collection) && !allRemoved(row, keys))
    .map((row) => row.collection)
  return {
    collections,
    keepOpen,
    limitS: quote.estimate.limit_s,
    videos: videoTotal(quote),
    without: [...out.values()].filter((one) => collections.includes(one.collection)),
  }
}
