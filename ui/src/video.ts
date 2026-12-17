import type { RouteLocationRaw } from 'vue-router'
import type { Ask } from './leave'
import type { Bake, VideoAsk, VideoOffer } from './types'
import type { Offered } from './viewkey'

/* The make-a-video screen as plain functions: what it holds, what each control makes of it,
   what *Queue* sends, the question leaving it asks, and where *Make a video* goes. */

/* What the screen holds: the offer, the motion chosen, each edited motion's prompt and the seed. */
export interface Screen {
  offer: VideoOffer
  motion: string
  edits: Readonly<Record<string, string>>
  seed: string
}

/** Return the screen as it opens: the offer's first motion and its seed, with no edit. */
export function opened(offer: VideoOffer): Screen {
  return { offer, motion: Object.keys(offer.prompts)[0] ?? '', edits: {}, seed: offer.seed }
}

/** Return the prompt the box shows: the motion's edit, else its composed one. */
export const shownPrompt = (held: Screen): string => held.edits[held.motion] ?? held.offer.prompts[held.motion] ?? ''

export const chosen = (held: Screen, motion: string): Screen => ({ ...held, motion })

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

/** Return what *Queue* sends, `edit` the bake's number or null for the render. */
export function asked(held: Screen, edit: number | null): VideoAsk {
  return {
    motion: held.motion,
    prompt: shownPrompt(held),
    edited: held.motion in held.edits,
    seed: held.seed,
    edit,
  }
}

/** Return the question leaving the screen asks, or null when no prompt is edited.
    e.g. one edit -> "Your prompt for breathing is edited" over "nothing is queued" */
export function leaveAsk(held: Screen | null): Ask | null {
  const motions = held ? Object.keys(held.offer.prompts).filter((motion) => motion in held.edits) : []
  if (motions.length === 0) return null
  const title =
    motions.length === 1
      ? `Your prompt for ${motions[0]} is edited`
      : `Your prompts for ${motions.join(', ')} are edited`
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

/** Return whether the large view offers *Make a video*: on a render, and on a baked bake. */
export const videoOffered = (k: string | undefined, bake: Bake | null): boolean =>
  k === undefined || bake?.state === 'baked'

/** Return the make-a-video screen of a render, or of its bake `k`. */
export function videoTo(place: Offered & { k?: string }): RouteLocationRaw {
  const { collection, digest, flow, version, seed, k } = place
  const params = { collection, digest, flow, version, seed }
  return k === undefined ? { name: 'make-video', params } : { name: 'make-video-bake', params: { ...params, k } }
}
