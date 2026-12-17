import { expect } from 'vitest'
import { chainRows, dialogTitle, offered } from './bakes'
import { spec } from './test/spec'
import type { Bake, ListedVideo, VideoDetail } from './types'
import { comparable } from './video'
import large from './views/RenderLarge.vue?raw'

const bake = (k: number, placed_on: number | null, state: Bake['state'] = 'baked'): Bake => ({
  k,
  state,
  placed_on,
  baked_at: state === 'baked' ? 1_700_000_000 : null,
  edit: state === 'damaged' ? null : 'tattoo',
  reason: state === 'damaged' ? 'edit 3 is damaged' : null,
})

spec('ui:bakes:the-chain-lists-the-bakes-in-order', () => {
  const rows = chainRows([bake(3, 2, 'queued'), bake(1, null), bake(2, 1)])
  expect(rows.map((row) => [row.k, row.state, row.depth])).toEqual([
    [1, 'baked', 0],
    [2, 'baked', 1],
    [3, 'queued', 2],
  ])

  // Bakes placed on one image are siblings at one depth.
  expect(chainRows([bake(1, null), bake(2, 1), bake(3, 1)]).map((row) => row.depth)).toEqual([0, 1, 1])

  // A `placed_on` naming no row is depth 0, and a damaged row ends its chain.
  expect(chainRows([bake(4, 9)]).map((row) => row.depth)).toEqual([0])
  const damaged = chainRows([bake(1, null), bake(2, null, 'damaged'), bake(3, 2)])
  expect(damaged.map((row) => row.depth)).toEqual([0, 0, 1])

  // A chain that loops on itself ends rather than hangs.
  expect(chainRows([bake(1, 2), bake(2, 1)]).map((row) => row.depth)).toEqual([1, 1])
  expect(chainRows([])).toEqual([])
})

spec('ui:render:the-dialog-is-titled-for-what-it-does', () => {
  expect(dialogTitle(2, 0)).toBe('Render 2 images')
  expect(dialogTitle(2, 1)).toBe('Render 2 images · 1 bake')
  expect(dialogTitle(0, 1)).toBe('Bake 1')
  expect(dialogTitle(1, 2)).toBe('Render 1 image · 2 bakes')
  expect(dialogTitle(0, 0)).toBe('Render 0 images')
})

const video = (k: number, edit: number | null): ListedVideo => ({
  k,
  state: 'queued',
  edit,
  motion: 'breathing',
  refusal: null,
})

spec('ui:videos:the-chain-nests-each-video', () => {
  const rows = chainRows([bake(1, null)], [video(1, null), video(2, 1)])
  expect(rows.map((row) => [row.kind, row.k, row.depth])).toEqual([
    ['video', 1, 0],
    ['bake', 1, 0],
    ['video', 2, 1],
  ])

  // The render's videos come first, then each bake by number with its videos under it; a video
  // whose edit is not listed stands with the render's own.
  const deep = chainRows([bake(2, 1), bake(1, null)], [video(4, 1), video(3, 2), video(2, 7), video(1, 1)])
  expect(deep.map((row) => [row.kind, row.k, row.depth])).toEqual([
    ['video', 2, 0],
    ['bake', 1, 0],
    ['video', 1, 1],
    ['video', 4, 1],
    ['bake', 2, 1],
    ['video', 3, 2],
  ])
})

spec('ui:bakes:a-bakes-view-offers-no-writes', () => {
  expect(offered(undefined, undefined)).toBe(true)
  expect(offered('1', undefined)).toBe(false)
})

spec('ui:videos:a-videos-view-offers-no-writes', () => {
  expect(offered(undefined, '1')).toBe(false)
  // Each write's button and command asks with the video's number: none asks of the bake's alone.
  expect(large).not.toMatch(/offered\((props\.)?k\)/)
  const condition = (marker: string) => {
    const before = large.slice(0, large.indexOf(marker))
    return before.slice(before.lastIndexOf('class="large__group"') - 40)
  }
  for (const marker of ['data-draft-from', 'data-place', 'data-delete']) {
    expect(condition(marker), marker).toContain('v-if="offered(k, n)"')
  }
  // Delete's condition also takes a finished video, whose own delete it is there.
  expect(large.match(/when: \(\) => offered\(props\.k, props\.n\)/g)).toHaveLength(2)

  // Compare writes nothing, so a made video's view offers it too, and no other video's.
  const of = (state: VideoDetail['state']) => comparable(undefined, '1', { state } as VideoDetail)
  expect((['queued', 'made', 'failed', 'missing'] as const).map(of)).toEqual([false, true, false, false])
  expect(comparable(undefined, '1', null)).toBe(false)
  expect(comparable(undefined, undefined, null)).toBe(true)
  expect(comparable('1', undefined, null)).toBe(false)
  expect(condition('data-compare')).toContain('v-if="comparable(k, n, video)"')
  expect(large).toContain('when: () => comparable(props.k, props.n, video.value) && grid.value !== null')
})
