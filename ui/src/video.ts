import type { RouteLocationRaw } from 'vue-router'
import { type ChainRow, offered } from './bakes'
import type { Ask } from './leave'
import type { Bake, ListedVideo, VideoAsk, VideoDetail, VideoOffer } from './types'
import type { Offered } from './viewkey'
import { noun } from './words'

/* The videos' screens as plain functions: what the make-a-video screen holds, what each control
   makes of it, what *Queue* sends and the question leaving it asks; where *Make a video* and
   *Make another* go, and back; how Compare plays its videos and where it goes back to; and the
   chain's views, its rows' words and the walk over them. */

/* What the screen holds: the offer, the motion chosen, each edited motion's prompt, the seed and the seconds. */
export interface Screen {
  offer: VideoOffer
  motion: string
  edits: Readonly<Record<string, string>>
  seed: string
  seconds: number
}

/* The recipe that closes a ring, whose motions run no longer than the offer's `loop_most`. */
const LOOP = 'loop-wan'

/** Return the most seconds the chosen motion may run: the offer's, and a loop's for a loop motion. */
export const mostSeconds = (held: Screen): number =>
  held.offer.recipes[held.motion] === LOOP ? held.offer.loop_most : held.offer.most

/* Return the screen with its seconds held within the offer's least and the chosen motion's most. */
const within = (held: Screen): Screen => ({
  ...held,
  seconds: Math.min(mostSeconds(held), Math.max(held.offer.least, held.seconds)),
})

/** Return the screen as it opens, with the offer's seed and seconds: on its first motion with no
    edit, or filled from a video, on that video's motion and seconds, its prompt held as an edit
    where the video's was edited or its motion is not offered, and then on the first motion of
    the video's recipe. */
export function opened(offer: VideoOffer, from?: VideoDetail): Screen {
  const motions = Object.keys(offer.prompts)
  const kept = motions.find((motion) => motion === from?.motion)
  const ofRecipe = motions.find((motion) => from !== undefined && offer.recipes[motion] === from.recipe)
  const held = within({
    offer,
    motion: kept ?? ofRecipe ?? motions[0] ?? '',
    edits: {},
    seed: offer.seed,
    seconds: from?.seconds ?? offer.seconds,
  })
  if (from === undefined || (kept !== undefined && !from.edited)) return held
  return typed(held, from.prompt)
}

/** Return the prompt the box shows: the motion's edit, else its composed one. */
export const shownPrompt = (held: Screen): string => held.edits[held.motion] ?? held.offer.prompts[held.motion] ?? ''

/** Return the screen on `motion`, its seconds clamped to what that motion may run. */
export const chosen = (held: Screen, motion: string): Screen => within({ ...held, motion })

/** Return the screen with its seconds `by` away, held between the offer's least and the motion's most. */
export const lengthened = (held: Screen, by: -1 | 1): Screen => within({ ...held, seconds: held.seconds + by })

/** Return the clip's shape line: its size, frame rate, frames and seconds.
    e.g. 416×608 at 32 fps and 10 s -> "416×608 · 32 fps · 320 frames · 10 s" */
export function shapeLine(held: Screen): string {
  const { size, fps } = held.offer
  return `${size[0]}×${size[1]} · ${fps} fps · ${fps * held.seconds} frames · ${held.seconds} s`
}

/* What the screen calls each recipe's group of motions. */
const GROUPS: Readonly<Record<string, string>> = { [LOOP]: 'loop', 'oneway-wan': 'one-way' }

/** Return the offer's motions in a labelled group for each recipe, in the offer's order.
    e.g. breathing and walks away -> loop [breathing], one-way [walks away] */
export function motionGroups(offer: VideoOffer): { label: string; motions: string[] }[] {
  const groups = new Map<string, string[]>()
  for (const motion of Object.keys(offer.prompts)) {
    const recipe = offer.recipes[motion] ?? ''
    groups.set(recipe, [...(groups.get(recipe) ?? []), motion])
  }
  return [...groups].map(([recipe, motions]) => ({ label: GROUPS[recipe] ?? recipe, motions }))
}

/** Return the screen `by` motions away in the offer's order, held at either end. */
export function stepped(held: Screen, by: -1 | 1): Screen {
  const motions = Object.keys(held.offer.prompts)
  return chosen(held, motions[motions.indexOf(held.motion) + by] ?? held.motion)
}

/** Return the screen with the motion's composed prompt back. */
export function composed(held: Screen): Screen {
  const { [held.motion]: _dropped, ...edits } = held.edits
  return { ...held, edits }
}

/** Return the screen with `text` in the box; the composed text is no edit. */
export function typed(held: Screen, text: string): Screen {
  if (text === held.offer.prompts[held.motion]) return composed(held)
  return { ...held, edits: { ...held.edits, [held.motion]: text } }
}

/** Return the screen with a fresh offer's seed, and nothing else of it. */
export const reseeded = (held: Screen, offer: VideoOffer): Screen => ({ ...held, seed: offer.seed })

/** Return what *Queue* sends, `edit` the bake's number or null for the render, with the seconds shown. */
export function asked(held: Screen, edit: number | null): VideoAsk {
  return {
    motion: held.motion,
    prompt: shownPrompt(held),
    edited: held.motion in held.edits,
    seed: held.seed,
    seconds: held.seconds,
    edit,
  }
}

/** Return the question leaving the screen asks, or null when no prompt is edited.
    e.g. one edit -> "Your prompt for breathing is edited" over "nothing is queued" */
export function leaveAsk(held: Screen | null): Ask | null {
  const motions = held ? Object.keys(held.offer.prompts).filter((motion) => motion in held.edits) : []
  if (motions.length === 0) return null
  const verb = motions.length === 1 ? 'is' : 'are'
  const title = `Your ${noun(motions.length, 'prompt')} for ${motions.join(', ')} ${verb} edited`
  return { title, standing: 'nothing is queued', saved: null }
}

/** Hold a navigation while `ask` has a question: `show` draws it, and `answer` lets it go or not. */
export function leaveGuard(ask: () => Ask | null, show: (ask: Ask | null) => void) {
  let decide: ((go: boolean) => void) | null = null
  const answer = (go: boolean): void => {
    show(null)
    decide?.(go)
    decide = null
  }
  const leaving = (): boolean | Promise<boolean> => {
    const now = ask()
    if (now === null) return true
    decide?.(false)
    show(now)
    return new Promise<boolean>((resolve) => {
      decide = resolve
    })
  }
  return { leaving, answer }
}

/** What Compare asks of a video side's element, which an `HTMLVideoElement` answers. */
export type Player = Pick<
  HTMLVideoElement,
  'readyState' | 'paused' | 'ended' | 'error' | 'currentTime' | 'play' | 'pause'
>

/* A `readyState` at which a `canplay` has fired. */
const CAN_PLAY = 3

/** Play `players`' clips together, none looping by itself unless it stands alone.

    `ready` starts them all once, when each can play, unless `still`; `ended` starts them all
    again once each has ended; `toggle` pauses them all where any plays, else plays each that
    has not ended, or all from the start where all have. A clip that failed to load is left out. */
export function together(sides: () => readonly Player[], still: boolean) {
  // why: a clip that failed never ends, so waiting for it would stop the other for good
  const players = () => sides().filter((one) => !one.error)
  let asked = still
  // why: a browser may refuse to play; the clip then stands, and `space` asks again
  const play = (all: readonly Player[]) => all.forEach((one) => void one.play().catch(() => {}))
  const restart = (all: readonly Player[]) => {
    all.forEach((one) => (one.currentTime = 0))
    play(all)
  }
  return {
    ready(): void {
      const all = players()
      if (asked || !all.every((one) => one.readyState >= CAN_PLAY)) return
      asked = true
      play(all)
    },
    ended(): void {
      const all = players()
      if (all.every((one) => one.ended)) restart(all)
    },
    toggle(): void {
      asked = true
      const all = players()
      if (all.some((one) => !one.paused)) all.forEach((one) => one.pause())
      else if (all.every((one) => one.ended)) restart(all)
      else play(all.filter((one) => !one.ended))
    },
  }
}

/** Return where Compare's *back* goes: the view of the video `n` it was started from, else the
    render's. */
export const compareBack = (place: Offered, n?: string): RouteLocationRaw => backTo(place, n)

/** Return whether the large view offers *Make a video*, or *Make another*: on a render, a baked
    bake and a video whose record is read. */
export function videoOffered(k: string | undefined, bake: Bake | null, n?: string, video?: VideoDetail | null): boolean {
  if (n !== undefined) return Boolean(video)
  return k === undefined || bake?.state === 'baked'
}

/** Return whether the large view offers *Compare with…*: on a render's view and a made video's. */
export const comparable = (k: string | undefined, n: string | undefined, video: VideoDetail | null): boolean =>
  offered(k, n) || video?.state === 'made'

/** Return whether a video's view offers *Delete*: on a made, failed or missing one, a queued
    one being *Take back*'s. */
export const removable = (video: VideoDetail | null): boolean => video !== null && video.state !== 'queued'

/** Return whether a video's view offers *Queue again*: on a failed one. */
export const retryable = (video: VideoDetail | null): boolean => video?.state === 'failed'

/** Return the number *Make another* fills the screen from: a finished video's own, else none.
    e.g. "2" of a made video -> "2", "2" of a queued one -> undefined */
export const remadeFrom = (n: string | undefined, video: VideoDetail | null): string | undefined =>
  removable(video) ? n : undefined

/** Return the image *Make a video* takes: the view's own, or the one a video is made from.
    e.g. the view of a video of edit 2 -> the render's place with `k` "2" */
export function videoFrom(place: Offered & { k?: string }, video: VideoDetail | null): Offered & { k?: string } {
  if (video === null) return place
  return { ...place, k: video.edit === null ? undefined : String(video.edit) }
}

/** Return the large view of a chain's row, the render's own for null, or null where a row has none:
    a bake's opens once baked, a video's unless it is damaged. */
export function viewTo(place: Offered, row: ChainRow | null): RouteLocationRaw | null {
  const { collection, digest, flow, version, seed } = place
  const params = { collection, digest, flow, version, seed }
  if (row === null) return { name: 'render', params }
  if (row.kind === 'bake') return row.state === 'baked' ? { name: 'bake', params: { ...params, k: String(row.k) } } : null
  return row.state !== 'damaged' ? { name: 'video', params: { ...params, n: String(row.k) } } : null
}

/** Return the view `by` rows with a view away from the one shown, or null at either end.

    `k` names the bake shown and `n` the video, neither for the render.
    e.g. on the render, 1, with video 1 queued -> that video's view */
export function chainStep(
  place: Offered & { k?: string; n?: string },
  rows: readonly ChainRow[],
  by: -1 | 1,
): RouteLocationRaw | null {
  const all = [null, ...rows]
  const [kind, number] = place.n === undefined ? ['bake', place.k] : ['video', place.n]
  const at = number === undefined ? 0 : all.findIndex((row) => row?.kind === kind && String(row.k) === number)
  if (at < 0) return null
  for (let next = at + by; next >= 0 && next < all.length; next += by) {
    const to = viewTo(place, all[next] ?? null)
    if (to !== null) return to
  }
  return null
}

/** Return the words of a render's badge for its `count` of videos, null for none.
    e.g. 0 -> null, 2 -> "2 videos" */
export const videoCount = (count: number | undefined): string | null =>
  count ? `${count} ${noun(count, 'video')}` : null

/** Return a video row's words, a missing motion left out.
    e.g. "video 1 · breathing · queued", "video 2 · damaged · 42.video-2.json: …" */
export function videoLabel(video: ListedVideo): string {
  const last = video.state === 'damaged' ? video.refusal : null
  return [`video ${video.k}`, video.motion, video.state, last].filter((part) => part !== null).join(' · ')
}

/** Return the make-a-video screen of a render, or of its bake `k`, filled from video `from`. */
export function videoTo(place: Offered & { k?: string }, from?: string): RouteLocationRaw {
  const { collection, digest, flow, version, seed, k } = place
  const params = { collection, digest, flow, version, seed }
  const query = from === undefined ? {} : { from }
  return k === undefined
    ? { name: 'make-video', params, query }
    : { name: 'make-video-bake', params: { ...params, k }, query }
}

/** Return the view of the video `from`, else of the image `place` names, its render or bake `k`. */
export function backTo(place: Offered & { k?: string }, from?: string): RouteLocationRaw {
  const { collection, digest, flow, version, seed, k } = place
  const params = { collection, digest, flow, version, seed }
  if (from !== undefined) return { name: 'video', params: { ...params, n: from } }
  return k === undefined ? { name: 'render', params } : { name: 'bake', params: { ...params, k } }
}
