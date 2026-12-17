import { createMemoryHistory, createRouter } from 'vue-router'
import { expect } from 'vitest'
import type { Ask } from './leave'
import { routes } from './routes'
import { spec } from './test/spec'
import type { Bake, VideoOffer } from './types'
import {
  asked,
  chosen,
  composed,
  leaveAsk,
  leaveGuard,
  opened,
  reseeded,
  shownPrompt,
  stepped,
  typed,
  videoOffered,
  videoTo,
} from './video'
import screen from './views/MakeVideo.vue?raw'
import large from './views/RenderLarge.vue?raw'

const offer: VideoOffer = {
  prompts: { breathing: 'She breathes.', 'camera only': 'She stays still.' },
  size: [416, 608],
  fps: 32,
  frames: 160,
  seed: '11',
}

const bake = (state: Bake['state']): Bake => ({ k: 1, placed_on: null, baked_at: null, edit: 'tattoo', state, reason: null })

const render = { collection: 'wedding', digest: 'a1b2c3d4e5f6', flow: 'summon-anime-wai', version: 'v2', seed: '41' }

spec('ui:make-video:offered-on-an-image-with-a-file', () => {
  expect(videoOffered(undefined, null)).toBe(true)
  expect(videoOffered('1', bake('baked'))).toBe(true)
  expect(videoOffered('1', bake('queued'))).toBe(false)
  expect(videoOffered('1', null)).toBe(false)

  // The button and `⇧V` read it, and go to the screen of the image shown.
  const router = createRouter({ history: createMemoryHistory(), routes })
  expect(router.resolve(videoTo(render)).path).toBe('/c/wedding/renders/a1b2c3d4e5f6/summon-anime-wai/v2/41/video')
  const of = router.resolve(videoTo({ ...render, k: '2' }))
  expect(of.path).toBe('/c/wedding/renders/a1b2c3d4e5f6/summon-anime-wai/v2/41/edit/2/video')
  expect(of.name).toBe('make-video-bake')
  expect(large).toContain("keys: [shifted('KeyV')],")
  expect(large).toContain('<div v-if="videoOffered(k, bake)" class="large__group">')
})

spec('ui:make-video:each-motion-keeps-its-edit', () => {
  const edited = typed(opened(offer), 'She sighs.')
  const other = chosen(edited, 'camera only')
  expect(shownPrompt(other)).toBe('She stays still.')
  expect(shownPrompt(chosen(other, 'breathing'))).toBe('She sighs.')

  // `j` and `k` walk the motions in the offer's order, held at both ends.
  expect(stepped(edited, -1).motion).toBe('breathing')
  expect(stepped(edited, 1).motion).toBe('camera only')
  expect(stepped(stepped(edited, 1), 1).motion).toBe('camera only')
  expect(shownPrompt(stepped(stepped(edited, 1), -1))).toBe('She sighs.')
})

spec('ui:make-video:the-composed-prompt-comes-back', () => {
  const edited = typed(opened(offer), 'She sighs.')
  const back = composed(edited)
  expect(shownPrompt(back)).toBe('She breathes.')
  expect(asked(back, null).edited).toBe(false)
  // Typing the composed text back is no edit either.
  expect(asked(typed(edited, 'She breathes.'), null).edited).toBe(false)
})

spec('ui:make-video:queue-sends-what-shows', () => {
  const edited = typed(chosen(opened(offer), 'camera only'), 'She waits.')
  expect(asked(edited, 2)).toEqual({ motion: 'camera only', prompt: 'She waits.', edited: true, seed: '11', edit: 2 })
  expect(asked(opened(offer), null)).toEqual({
    motion: 'breathing',
    prompt: 'She breathes.',
    edited: false,
    seed: '11',
    edit: null,
  })

  // *New seed* takes the fresh offer's seed alone: the prompts and the edit stay.
  const next = reseeded(edited, { ...offer, prompts: { breathing: 'other' }, seed: '12' })
  expect(asked(next, 2)).toEqual({ motion: 'camera only', prompt: 'She waits.', edited: true, seed: '12', edit: 2 })
  expect(shownPrompt(chosen(next, 'breathing'))).toBe('She breathes.')
})

spec('ui:make-video:leaving-with-an-edit-asks', async () => {
  let state = opened(offer)
  let shown: Ask | null = null
  const guard = leaveGuard(
    () => leaveAsk(state),
    (ask) => (shown = ask),
  )

  // With no edit held it is left at once, as is a screen with no offer yet.
  expect(guard.leaving()).toBe(true)
  expect(leaveAsk(null)).toBeNull()
  expect(shown).toBeNull()

  state = typed(state, 'She sighs.')
  const stayed = guard.leaving()
  expect(shown).toEqual({ title: 'Your prompt for breathing is edited', standing: 'nothing is queued', saved: null })
  guard.answer(false)
  await expect(stayed).resolves.toBe(false)
  expect(shown).toBeNull()

  state = typed(chosen(state, 'camera only'), 'She waits.')
  const first = guard.leaving()
  expect(leaveAsk(state)?.title).toBe('Your prompts for breathing, camera only are edited')
  // A second navigation while it asks drops the first and asks again.
  const second = guard.leaving()
  await expect(first).resolves.toBe(false)
  guard.answer(true)
  await expect(second).resolves.toBe(true)

  // The screen asks on every way off it, and no key of its own acts under the dialog.
  expect(screen).toContain('onBeforeRouteLeave(guard.leaving)')
  expect(screen).toContain('onBeforeRouteUpdate(guard.leaving)')
  expect(screen).toContain('heading="Leave the video?"')
  expect(screen).toContain('const free = () => asking.value === null')
})
