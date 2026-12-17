import { createPinia, type Pinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, expect, vi } from 'vitest'
import { type Component, createSSRApp } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'
import { renderToString } from 'vue/server-renderer'
import App from '../App.vue'
import { routes } from '../routes'
import { billingState, useLiveStore } from '../stores/live'
import { spec } from '../test/spec'
import type { Billing as State, Job, ProjectBilling } from '../wire'
import Billing from './Billing.vue'

let pinia: Pinia
beforeEach(() => {
  pinia = createPinia()
  setActivePinia(pinia)
  // The shell opens the page's stream and reads the running renders.
  vi.stubGlobal(
    'EventSource',
    class {
      addEventListener(): void {}
      close(): void {}
    },
  )
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: true, json: async () => ({ sessions: [] }) })))
  vi.useFakeTimers()
})

afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

const clear: ProjectBilling = { pod: false, volume: null }
const pod: ProjectBilling = { pod: true, volume: null }
const open: ProjectBilling = { pod: false, volume: { state: 'open', ends: '2026-12-17T18:00:00Z' } }
const past: ProjectBilling = { pod: false, volume: { state: 'band', ends: '2026-12-17T09:00:00Z' } }

/* `component` at `/billing`, as the server would first draw it. */
async function page(component: Component): Promise<string> {
  const router = createRouter({ history: createMemoryHistory(), routes })
  await router.push('/billing')
  return renderToString(createSSRApp(component).use(pinia).use(router))
}

/* The page and the shell over the billing state `found`. */
async function shown(found: State): Promise<{ billing: string; shell: string }> {
  useLiveStore().billing = found
  return { billing: await page(Billing), shell: await page(App) }
}

/* The alert band of `shell`, or an empty string where none stands. */
const band = (shell: string): string => /<div class="band" role="alert"[^]*?<\/div>/.exec(shell)?.[0] ?? ''

/* The job strip of `shell`. */
const strip = (shell: string): string => shell.slice(shell.indexOf('<footer'))

const down = 'uv run --directory video --env-file ../.env gpunit down'
const volumeDown = 'uv run --directory video --env-file ../.env gpunit volume down'

/* A running job of `kind`. */
const running = (kind: 'render' | 'video'): Job => ({
  kind,
  state: 'running',
  collection: 'a',
  flow: null,
  stage: null,
  message: null,
  session: {
    id: kind,
    started: '2026-12-17T14:00:00Z',
    ended: null,
    limit: 1710,
    of: 1,
    steps: {},
    images: [],
  },
})

spec('ui:billing:clearance-requires-known-absence', async () => {
  expect(billingState(null, false)).toBe('pending')
  expect(billingState({ pod: false, volume: { state: 'open', ends: null } }, false)).toBe('open')
  expect(billingState({ pod: false, volume: null }, false)).toBe('quiet')
  expect(billingState({ pod: true, volume: null }, false)).toBe('alert')

  expect(await page(Billing)).toContain('Checking billing…')
  expect((await shown({ ...clear, video: clear })).billing).toContain('Nothing is billing.')
  // One project's open volume is enough that the page cannot say so.
  const { billing } = await shown({ ...clear, video: open })
  expect(billing).toContain('The video volume is open and billing.')
  expect(billing).not.toContain('Nothing is billing.')
})

spec('ui:billing:the-shell-names-the-video-project', async () => {
  const quiet = await shown({ ...clear, video: open })
  expect(strip(quiet.shell)).toContain('video volume open · until')
  expect(band(quiet.shell)).toBe('')

  const alerted = await shown({ ...clear, video: pod })
  expect(band(alerted.shell)).toContain('A video pod may still be billing.')
  expect(band(alerted.shell)).not.toContain('A pod may still be billing.')
  expect(alerted.billing).toContain(down)
  expect(alerted.billing).not.toContain('uv run --env-file .env gpunit down')

  const banded = await shown({ ...clear, video: past })
  expect(band(banded.shell)).toContain('Volume gpunit-isekai-video is still open past its window')
  expect(strip(banded.shell)).not.toContain('volume open')
  expect(banded.billing).toContain(volumeDown)

  // Each project's alert has a sentence of its own.
  const both = await shown({ ...past, video: pod })
  expect(band(both.shell)).toContain('Volume gpunit-isekai is still open past its window')
  expect(band(both.shell)).toContain('A video pod may still be billing.')
})

spec('ui:billing:a-running-session-hides-no-other-alert', async () => {
  const live = useLiveStore()
  live.hold(running('render'))
  const rendering = (await shown({ ...pod, video: pod })).billing
  expect(rendering).toContain('A render session is running.')
  expect(rendering).toContain(down)
  // Its own project's state is the running session's own.
  expect(rendering).not.toContain('uv run --env-file .env gpunit down')

  live.hold({ ...running('render'), state: 'done' })
  live.hold(running('video'))
  const filming = (await shown({ ...pod, video: pod })).billing
  expect(filming).toContain('A video session is running.')
  expect(filming).toContain('uv run --env-file .env gpunit down')
  expect(filming).not.toContain(down)
})
