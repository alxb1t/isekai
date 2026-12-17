import { bakeThumbAt, clipAt, thumbAt } from './api'
import { stem } from './cells'
import { type Focus, type Move } from './grid'
import { type Command, type Key, plain } from './stores/keys'
import type { VideoOut } from './videoSessionApi'
import type { Billing, JobSession } from './wire'
import type { SessionVideo, VideoQuote, VideoRow } from './wireVideo'
import { noun } from './words'

/* The video dialog (design spec J10·14):a row per collection with videos queued, its
   videos by flow as tiles of their still, each captioned by its source and motion, less
   those taken out of this session; they stay queued for a later one. The video drawer
   draws the session the dialog started, from the video slot. */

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

/** Return whether `quote` rents nothing: every clip it makes is on disk, so it is priced 0. */
export const rentsNothing = (quote: VideoQuote | null): boolean => quote?.price.at_most === 0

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

/** A video as the drawer reads it: the slot's state, a waiting one read as running or queued again. */
export type DrawnState = 'waiting' | 'running' | 'made' | 'failed' | 'queued again'

/** One video in the drawer: its tile, its state, and the words the tile reads. */
export interface SessionTile extends VideoTile {
  state: DrawnState
  said: string
}

/** Return the words a tile reads: its state, and for a running chain the segment it is on.
    e.g. a running video on segment 2 of 2 -> "running 2/2"; a one-pass clip -> "running" */
export function tileSaid(state: DrawnState, one: SessionVideo): string {
  const chain = state === 'running' && one.segment !== undefined && (one.segments ?? 0) > 1
  return chain ? `${state} ${one.segment}/${one.segments}` : state
}

/** One collection's tiles in the drawer, in the order the session makes them. */
export interface SessionGrid {
  collection: string
  tiles: SessionTile[]
}

/* The pod is ready and the models are landed: the session is making its videos. */
const making = (session: JobSession, running: boolean): boolean =>
  running && session.steps.pod === 'ready' && session.steps.models === 'done'

/** Return `session`'s videos as a grid per collection.

    The first waiting video is running while the session makes its videos; once the job
    ended, each still waiting is queued again. */
export function sessionGrids(session: JobSession, running: boolean): SessionGrid[] {
  const videos = session.videos ?? []
  const next = making(session, running) ? videos.findIndex((one) => one.state === 'waiting') : -1
  const rows = new Map<string, SessionTile[]>()
  videos.forEach((one, at) => {
    const state: DrawnState =
      one.state !== 'waiting'
        ? one.state
        : at === next
          ? 'running'
          : running
            ? 'waiting'
            : 'queued again'
    const drawn = { ...tile(one), state, said: tileSaid(state, one) }
    rows.set(one.collection, [...(rows.get(one.collection) ?? []), drawn])
  })
  return [...rows].map(([collection, tiles]) => ({ collection, tiles }))
}

/** Return how many of `session`'s videos are made, and how many the child reported, made or not. */
export function videoCounts(session: JobSession): { made: number; reported: number } {
  const videos = session.videos ?? []
  return {
    made: videos.filter((one) => one.state === 'made').length,
    reported: videos.filter((one) => one.state !== 'waiting').length,
  }
}

/** One step of the drawer's list: its name, its state, and what it says in place of the state. */
export interface SessionStep {
  name: string
  state: string
  note?: string
}

/** Return the drawer's six steps of `session`, always, each with its state. */
export function videoSteps(session: JobSession, running: boolean): SessionStep[] {
  const { steps, of } = session
  const { reported } = videoCounts(session)
  const videos = of > 0 && reported === of ? 'done' : making(session, running) ? 'running' : ''
  return [
    { name: 'volume up', state: steps['volume up'] ?? '' },
    { name: 'pod boot', state: steps.pod ?? '' },
    { name: 'models', state: steps.models ?? '' },
    { name: 'videos', state: videos, note: `video ${reported} of ${of}` },
    { name: 'teardown', state: steps.teardown ?? '' },
    { name: 'volume down', state: steps['volume down'] ?? '' },
  ]
}

/** Return each failed video's words, the CLI's, named by its tile. */
export function failures(grids: SessionGrid[]): { key: string; text: string }[] {
  return grids.flatMap((one) =>
    one.tiles
      .filter((held) => held.state === 'failed')
      .map((held) => ({
        key: held.key,
        text: `${held.name} · ${held.motion}: ${held.video.message ?? 'failed'}`,
      })),
  )
}

/** Return what an ended session says: how it ended, when, and how many of how many were made.
    e.g. ("stopped", "…T14:02:00Z", 1, 2) -> "stopped 14:02 · 1 of 2 made" */
export function ending(state: string, ended: string | null, made: number, of: number): string {
  const at = ended
    ? ` ${new Date(ended).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' })}`
    : ''
  return `${state}${at} · ${made} of ${of} made`
}

/** Return whether a drawer may say nothing is billing: the teardown and the volume's close
    confirmed, no pod or volume recorded in either project, and not `elsewhere`, the other
    kind of session running, whose pod is no alert. */
export function nothingBilling(
  steps: Record<string, string>,
  billing: Billing | null,
  elsewhere = false,
): boolean {
  return (
    steps.teardown === 'done' &&
    steps['volume down'] === 'done' &&
    !elsewhere &&
    billing !== null &&
    [billing, billing.video].every((one) => !one.pod && one.volume === null)
  )
}

/** Return the tile at `at` of `grids` when it is a made video, else null. */
export function madeAt(grids: SessionGrid[], at: Focus): SessionTile | null {
  const found = grids[at.row]?.tiles[at.column]
  return found?.state === 'made' ? found : null
}

/** Return a made video's clip. */
export const clipOf = (one: SessionVideo): string => clipAt(one, String(one.video))

/** What the video drawer's keys act on. */
export interface DrawerActs {
  move: (to: Move) => void
  /* Whether `↵` opens a player now: a made tile is focused, and no control is. */
  playable: () => boolean
  play: () => void
  playing: () => boolean
  pause: () => void
  stopPlaying: () => void
  close: () => void
}

const MOVES = [
  ['left', plain('KeyH', 'ArrowLeft'), 'column-', 'previous video'],
  ['right', plain('KeyL', 'ArrowRight'), 'column+', 'next video'],
  ['down', plain('KeyJ', 'ArrowDown'), 'row+', 'next collection'],
  ['up', plain('KeyK', 'ArrowUp'), 'row-', 'previous collection'],
] as const

/** Return the video drawer's commands: `h` `l` over tiles, `j` `k` over collections, `↵` a
    made video's player, `space` its pause, and `Esc` closing the player before the drawer,
    which `toggle` closes too. */
export function videoDrawerKeys(acts: DrawerActs, toggle: Key): Command[] {
  const idle = () => !acts.playing()
  return [
    ...MOVES.map(([id, keys, to, label]) => ({
      id,
      keys: [...keys],
      label,
      run: () => acts.move(to),
      when: idle,
    })),
    {
      id: 'open',
      keys: plain('Enter'),
      label: 'play the video',
      run: acts.play,
      when: () => idle() && acts.playable(),
    },
    { id: 'pause', keys: plain('Space'), label: 'play or pause', run: acts.pause, when: acts.playing },
    {
      id: 'close-player',
      keys: plain('Escape'),
      label: 'close the player',
      run: acts.stopPlaying,
      when: acts.playing,
    },
    { id: 'close', keys: [...plain('Escape'), toggle], label: 'close', run: acts.close, inField: true },
  ]
}
