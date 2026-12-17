import type { Bake, ListedVideo } from './types'
import { noun } from './words'

/** One row of a render's chain, a bake or a video, `depth` levels under the render's first level. */
export type ChainRow = (Bake & { kind: 'bake'; depth: number }) | (ListedVideo & { kind: 'video'; depth: number })

/** Return the rows of a render's chain: its own videos, then each bake by number with its videos.

    A bake's depth is the number of bakes its `placed_on` chain passes through: a `placed_on`
    naming no row is depth 0, as is a damaged row, which has none. A video is one level under its
    bake; one whose edit is not listed stands with the render's own.
    e.g. video 1 of the render, bake 1, video 2 of bake 1 -> depths 0, 0, 1 */
export function chainRows(bakes: readonly Bake[], videos: readonly ListedVideo[] = []): ChainRow[] {
  const held = new Map(bakes.map((one) => [one.k, one]))
  const depth = (one: Bake): number => {
    let count = 0
    const seen = new Set([one.k])
    for (let at = one.placed_on; at !== null && held.has(at) && !seen.has(at); ) {
      count += 1
      seen.add(at)
      at = held.get(at)?.placed_on ?? null
    }
    return count
  }
  const made = [...videos].sort((a, b) => a.k - b.k)
  const under = (edit: number | null, level: number): ChainRow[] =>
    made
      .filter((one) => (one.edit !== null && held.has(one.edit) ? one.edit : null) === edit)
      .map((one) => ({ ...one, kind: 'video', depth: level }))
  const baked = [...bakes]
    .sort((a, b) => a.k - b.k)
    .flatMap((one): ChainRow[] => {
      const level = depth(one)
      return [{ ...one, kind: 'bake', depth: level }, ...under(one.k, level + 1)]
    })
  return [...under(null, 0), ...baked]
}

/** Return whether the large view offers *Draft from this*, *Compare with…*, *Place a tattoo* and *Delete*: on a
    render's address, the bake's number `k` and the video's `n` absent.

    e.g. (undefined, undefined) -> true, ("1", undefined) -> false */
export const offered = (k: string | undefined, n: string | undefined): boolean => k === undefined && n === undefined

/** Return the Render dialog's title for the images and bakes the quote holds.

    e.g. (2, 0) -> "Render 2 images", (2, 1) -> "Render 2 images · 1 bake", (0, 1) -> "Bake 1" */
export function dialogTitle(images: number, bakes: number): string {
  if (images === 0 && bakes > 0) return `Bake ${bakes}`
  const title = `Render ${images} ${noun(images, 'image')}`
  return bakes > 0 ? `${title} · ${bakes} ${noun(bakes, 'bake')}` : title
}
