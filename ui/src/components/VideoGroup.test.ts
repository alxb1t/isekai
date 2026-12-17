import { createPinia, type Pinia, setActivePinia } from 'pinia'
import { beforeEach, expect } from 'vitest'
import { createSSRApp, h } from 'vue'
import { renderToString } from 'vue/server-renderer'
import { holdsVideos } from '../composables/useHubVideo'
import { useCollectionStore } from '../stores/collection'
import { useLiveStore } from '../stores/live'
import { spec } from '../test/spec'
import type { Job } from '../wire'
import RenderBar from './RenderBar.vue'
import VideoGroup from './VideoGroup.vue'

let pinia: Pinia
beforeEach(() => {
  pinia = createPinia()
  setActivePinia(pinia)
})

/* The hub's bar with `images` ready to render and its video group, as the Hub draws it. */
function bar(images: number): Promise<string> {
  const props = {
    images,
    others: 0,
    bakes: 0,
    otherBakes: 0,
    disabled: null,
    refused: null,
    rendering: false,
    videos: true,
  }
  const slots = { default: ({ accent }: { accent: boolean }) => h(VideoGroup, { accent }) }
  return renderToString(createSSRApp({ render: () => h(RenderBar, props, slots) }).use(pinia))
}

/* The opening tag of the button `mark` names in `html`, or an empty string. */
const button = (html: string, mark: string): string =>
  html
    .split('<button')
    .map((one) => one.slice(0, one.indexOf('>')))
    .find((one) => one.includes(mark)) ?? ''

/* A running video job, one of its two videos made. */
const filming: Job = {
  kind: 'video',
  state: 'running',
  collection: 'a',
  flow: null,
  stage: null,
  message: null,
  session: {
    id: 'v',
    started: '2026-12-17T14:00:00Z',
    ended: null,
    limit: 1710,
    of: 2,
    steps: { models: 'done' },
    images: [],
    videos: (['made', 'waiting'] as const).map((state, at) => ({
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
      state,
      message: null,
    })),
  },
}

spec('ui:video-shell:the-bar-holds-a-video-group', async () => {
  const store = useCollectionStore()
  store.videoOffer = { disabled: null, queued: 2, others: 0 }

  const alone = await bar(0)
  expect(alone).toContain('2 videos queued')
  expect(button(alone, 'data-make-videos')).toContain('btn-primary')

  const beside = await bar(2)
  expect(button(beside, 'data-make-videos')).toContain('btn-secondary')
  expect(button(beside, 'data-make-videos')).not.toContain('btn-primary')
  // The video group follows the render's.
  expect(beside.indexOf('2 images ready to render')).toBeGreaterThan(-1)
  expect(beside.indexOf('2 images ready to render')).toBeLessThan(beside.indexOf('2 videos queued'))

  // Videos of other collections alone are named as theirs, and a hold disables the button.
  store.videoOffer = { disabled: 'No RunPod key', queued: 0, others: 1 }
  const elsewhere = await bar(0)
  expect(elsewhere).toContain('1 video queued in other collections')
  expect(elsewhere).toContain('No RunPod key')
  expect(button(elsewhere, 'data-make-videos')).toContain('disabled')

  // A running session: its totals in place of the button, and one Session button.
  useLiveStore().hold(filming)
  const running = await bar(2)
  expect(running).toContain('video 1 of 2')
  expect(running).not.toContain('data-make-videos')
  expect(running.match(/data-session-open/g)).toHaveLength(1)

  // The bar holds the group for videos queued anywhere, or a running session.
  const none = { disabled: null, queued: 0, others: 0 }
  expect(holdsVideos(none, null)).toBe(false)
  expect(holdsVideos({ ...none, queued: 1 }, null)).toBe(true)
  expect(holdsVideos({ ...none, others: 1 }, null)).toBe(true)
  expect(holdsVideos(none, filming)).toBe(true)
  expect(holdsVideos(none, { ...filming, state: 'done' })).toBe(false)
})
