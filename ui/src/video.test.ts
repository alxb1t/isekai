import { createMemoryHistory, createRouter } from 'vue-router'
import { expect } from 'vitest'
import { chainRows } from './bakes'
import type { Ask } from './leave'
import { routes } from './routes'
import { spec } from './test/spec'
import type { Bake, ListedVideo, VideoDetail, VideoOffer } from './types'
import {
  asked,
  backTo,
  chainStep,
  chosen,
  compareBack,
  composed,
  leaveAsk,
  leaveGuard,
  lengthened,
  motionGroups,
  opened,
  remadeFrom,
  removable,
  reseeded,
  retryable,
  shapeLine,
  shownPrompt,
  stepped,
  together,
  typed,
  videoCount,
  videoFrom,
  videoLabel,
  videoOffered,
  videoTo,
} from './video'
import modal from './components/CellModal.vue?raw'
import compare from './views/Compare.vue?raw'
import hub from './views/Hub.vue?raw'
import screen from './views/MakeVideo.vue?raw'
import large from './views/RenderLarge.vue?raw'

const offer: VideoOffer = {
  prompts: { breathing: 'She breathes.', 'camera only': 'She stays still.' },
  recipes: { breathing: 'loop-wan', 'camera only': 'loop-wan' },
  size: [416, 608],
  fps: 32,
  seconds: 5,
  least: 2,
  most: 10,
  loop_most: 5,
  seed: '11',
}

/* The offer with a one-way motion beside its loop motions: one that runs to the offer's most. */
const both: VideoOffer = {
  ...offer,
  prompts: { ...offer.prompts, 'walks away': 'She walks away.' },
  recipes: { ...offer.recipes, 'walks away': 'oneway-wan' },
}

const bake =(state: Bake['state']): Bake => ({ k: 1, placed_on: null, baked_at: null, edit: 'tattoo', state, reason: null })

const render = { collection: 'wedding', digest: 'a1b2c3d4e5f6', flow: 'summon-anime-wai', version: 'v2', seed: '41' }

const detail = (edit: number | null, state: VideoDetail['state'] = 'queued'): VideoDetail => ({
  state,
  motion: 'breathing',
  recipe: 'loop-wan',
  prompt: 'She breathes.',
  edited: false,
  seed: '11',
  seconds: 5,
  size: [416, 608],
  edit,
  at: '2026-12-16T09:12:00Z',
  reason: null,
})

const listed = (k: number, state: ListedVideo['state'], edit: number | null = null): ListedVideo => ({
  k,
  state,
  edit,
  motion: state === 'damaged' ? null : 'breathing',
  refusal: state === 'damaged' ? '42.video-1.json: is not valid JSON' : null,
})

spec('ui:make-video:offered-on-an-image-with-a-file', () => {
  expect(videoOffered(undefined, null)).toBe(true)
  expect(videoOffered('1', bake('baked'))).toBe(true)
  expect(videoOffered('1', bake('queued'))).toBe(false)
  expect(videoOffered('1', null)).toBe(false)
  // A video offers it once its record is read, queued or finished.
  expect(videoOffered(undefined, null, '1', detail(null))).toBe(true)
  expect(videoOffered(undefined, null, '1', null)).toBe(false)
  expect(videoOffered(undefined, null, '1', detail(null, 'made'))).toBe(true)

  // The button and `⇧V` read it, and go to the screen of the image shown.
  const router = createRouter({ history: createMemoryHistory(), routes })
  expect(router.resolve(videoTo(render)).path).toBe('/c/wedding/renders/a1b2c3d4e5f6/summon-anime-wai/v2/41/video')
  const of = router.resolve(videoTo({ ...render, k: '2' }))
  expect(of.path).toBe('/c/wedding/renders/a1b2c3d4e5f6/summon-anime-wai/v2/41/edit/2/video')
  expect(of.name).toBe('make-video-bake')
  // A video's view goes to the screen of the image the video is made from.
  const from = (edit: number | null) => router.resolve(videoTo(videoFrom(render, detail(edit)))).path
  expect(from(null)).toBe('/c/wedding/renders/a1b2c3d4e5f6/summon-anime-wai/v2/41/video')
  expect(from(2)).toBe('/c/wedding/renders/a1b2c3d4e5f6/summon-anime-wai/v2/41/edit/2/video')
  expect(videoFrom({ ...render, k: '2' }, null).k).toBe('2')
  expect(large).toContain("keys: [shifted('KeyV')],")
  expect(large).toContain('<div v-if="videoOffered(k, bake, n, video)" class="large__group">')
  expect(large).toContain('videoTo(videoFrom(props, video.value), remadeFrom(props.n, video.value))')
  expect(large).toContain('run: () => void router.push(making.value)')
  expect(large).toContain('<RouterLink class="btn btn-secondary" :to="making" data-make-video')
})

const STATES = ['queued', 'made', 'failed', 'missing'] as const

spec('ui:delete-video:offered-on-a-finished-video', () => {
  expect(STATES.map((state) => removable(detail(null, state)))).toEqual([false, true, true, true])
  // A view with no video's record read has none to delete.
  expect(removable(null)).toBe(false)

  // The button and `⇧⌫` read it.
  expect(large).toContain('<div v-if="removable(video)" class="large__group">')
  expect(large).toContain('data-discard-video')
  expect(large).toContain('(offered(props.k, props.n) || removable(video.value))')
})

spec('ui:videos:queue-again-is-offered-on-a-failed-video', () => {
  expect(STATES.map((state) => retryable(detail(null, state)))).toEqual([false, false, true, false])
  expect(retryable(null)).toBe(false)

  expect(large).toContain('<div v-if="retryable(video)" class="large__group">')
  expect(large).toContain('data-queue-again')
})

spec('ui:videos:j-and-k-walk-the-views', () => {
  const router = createRouter({ history: createMemoryHistory(), routes })
  const base = '/c/wedding/renders/a1b2c3d4e5f6/summon-anime-wai/v2/41'
  // The render, its queued video 1 and damaged video 3, a baked bake 1 with a made video 2, and a queued bake 2.
  const rows = chainRows(
    [bake('baked'), { ...bake('queued'), k: 2 }],
    [listed(1, 'queued'), listed(2, 'made', 1), listed(3, 'damaged')],
  )
  const to = (at: { k?: string; n?: string }, by: -1 | 1): string | null => {
    const next = chainStep({ ...render, ...at }, rows, by)
    return next === null ? null : router.resolve(next).path
  }

  expect(to({}, 1)).toBe(`${base}/video/1`)
  // The damaged video has no view, so the walk steps over it both ways.
  expect(to({ n: '1' }, 1)).toBe(`${base}/edit/1`)
  expect(to({ k: '1' }, -1)).toBe(`${base}/video/1`)
  expect(to({ k: '1' }, 1)).toBe(`${base}/video/2`)
  expect(to({ n: '2' }, -1)).toBe(`${base}/edit/1`)
  // The queued bake has none either, so the walk ends at the made video.
  expect(to({ n: '2' }, 1)).toBeNull()
  expect(to({ n: '1' }, -1)).toBe(base)
  expect(to({}, -1)).toBeNull()
  // An address whose row has no view steps from where the row stands; one with no row holds.
  expect(to({ k: '2' }, -1)).toBe(`${base}/video/2`)
  expect(to({ n: '3' }, -1)).toBe(`${base}/video/1`)
  expect(to({ n: '9' }, 1)).toBeNull()

  expect(large).toContain("keys: plain('KeyJ', 'ArrowDown'),")
  expect(large).toContain("keys: plain('KeyK', 'ArrowUp'),")
  expect(large).toContain('if (to !== null) void router.replace(to)')
})

spec('ui:videos:the-chain-nests-each-video', () => {
  expect(videoLabel(listed(1, 'queued'))).toBe('video 1 · breathing · queued')
  expect(videoLabel(listed(2, 'made'))).toBe('video 2 · breathing · made')
  // A video with no motion leaves it out, and a damaged one says why.
  expect(videoLabel({ ...listed(3, 'failed'), motion: null })).toBe('video 3 · failed')
  expect(videoLabel(listed(1, 'damaged'))).toBe('video 1 · damaged · 42.video-1.json: is not valid JSON')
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

spec('ui:make-video:the-motions-are-grouped', () => {
  expect(motionGroups(both)).toEqual([
    { label: 'loop', motions: ['breathing', 'camera only'] },
    { label: 'one-way', motions: ['walks away'] },
  ])
  // A recipe with no motion has no group.
  expect(motionGroups(offer).map((group) => group.label)).toEqual(['loop'])

  // `j` and `k` cross from one group into the other.
  const last = chosen(opened(both), 'camera only')
  expect(stepped(last, 1).motion).toBe('walks away')
  expect(stepped(stepped(last, 1), -1).motion).toBe('camera only')

  // The screen draws each group under its label.
  expect(screen).toContain('v-for="group in motionGroups(held.offer)"')
  expect(screen).toContain('{{ group.label }}')
  expect(screen).toContain('v-for="motion in group.motions"')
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
  expect(asked(edited, 2)).toEqual({
    motion: 'camera only',
    prompt: 'She waits.',
    edited: true,
    seed: '11',
    seconds: 5,
    edit: 2,
  })
  expect(asked(lengthened(opened(offer), -1), null)).toEqual({
    motion: 'breathing',
    prompt: 'She breathes.',
    edited: false,
    seed: '11',
    seconds: 4,
    edit: null,
  })

  // *Queue* then opens the view of the video its answer numbers.
  expect(screen).toContain('n: String(made.k)')
  expect(screen).toContain("router.push({ name: 'video', params })")

  // *New seed* takes the fresh offer's seed alone: the prompts and the edit stay.
  const next = reseeded(edited, { ...offer, prompts: { breathing: 'other' }, seed: '12' })
  expect(asked(next, 2)).toEqual({
    motion: 'camera only',
    prompt: 'She waits.',
    edited: true,
    seed: '12',
    seconds: 5,
    edit: 2,
  })
  expect(shownPrompt(chosen(next, 'breathing'))).toBe('She breathes.')
})

spec('ui:make-video:the-seconds-step-within-the-bounds', () => {
  const one = chosen(opened(both), 'walks away')
  let held = one
  for (let second = one.seconds; second < both.most; second++) {
    expect(held.seconds).toBe(second)
    held = lengthened(held, 1)
  }
  expect(held.seconds).toBe(both.most)
  expect(lengthened(held, 1).seconds).toBe(both.most)

  for (let second = both.most; second > both.least; second--) {
    expect(held.seconds).toBe(second)
    held = lengthened(held, -1)
  }
  expect(held.seconds).toBe(both.least)
  expect(lengthened(held, -1).seconds).toBe(both.least)

  // The keys are `-` and `=`, and the screen holds no bound of its own.
  expect(screen).toContain("keys: plain('Minus')")
  expect(screen).toContain("keys: plain('Equal')")
  expect(screen).toContain('mostSeconds(held)')
})

spec('ui:make-video:a-loop-motion-caps-the-seconds', () => {
  let held = chosen(opened(both), 'walks away')
  for (let second = held.seconds; second < both.most; second++) held = lengthened(held, 1)
  expect(held.seconds).toBe(10)

  const loop = chosen(held, 'breathing')
  expect(loop.seconds).toBe(both.loop_most)
  expect(lengthened(loop, 1).seconds).toBe(both.loop_most)
  expect(asked(loop, null).seconds).toBe(both.loop_most)

  // Choosing a one-way motion again lifts the cap, and stepping reaches the most.
  expect(lengthened(chosen(loop, 'walks away'), 1).seconds).toBe(both.loop_most + 1)
})

spec('ui:make-video:the-shape-line-follows-the-seconds', () => {
  expect(shapeLine(opened(offer))).toBe('416×608 · 32 fps · 160 frames · 5 s')
  let held = chosen(opened(both), 'walks away')
  for (let second = held.seconds; second < both.most; second++) held = lengthened(held, 1)
  expect(shapeLine(held)).toBe('416×608 · 32 fps · 320 frames · 10 s')
  expect(screen).toContain('{{ shapeLine(held) }}')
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

spec('ui:make-video:make-another-is-filled-from-the-video', () => {
  const made = { ...detail(null, 'made'), motion: 'camera only', prompt: 'She waits.', edited: true, seed: '7' }
  const held = opened({ ...offer, seed: '12' }, made)
  expect(asked(held, null)).toEqual({
    motion: 'camera only',
    prompt: 'She waits.',
    edited: true,
    seed: '12',
    seconds: 5,
    edit: null,
  })
  // The prefilled edit is an edit, so leaving asks.
  expect(leaveAsk(held)?.title).toBe('Your prompt for camera only is edited')
  // A motion the recipe no longer offers, or none, opens on the first, holding the prompt as its edit.
  for (const motion of ['a wink', null]) {
    const gone = opened(offer, { ...made, motion, edited: false })
    expect(asked(gone, null)).toMatchObject({ motion: 'breathing', prompt: 'She waits.', edited: true })
  }

  // The video's length opens the screen, within what its motion may run.
  const long = { ...made, motion: 'walks away', recipe: 'oneway-wan', seconds: 10 }
  expect(opened(both, long).seconds).toBe(10)
  expect(opened(both, { ...long, motion: 'a wink' })).toMatchObject({ motion: 'walks away', seconds: 10 })
  // A one-way video whose motion is not offered opens on a one-way motion, not the first loop motion.
  const away = opened(both, { ...long, motion: 'a wink', edited: false })
  expect(asked(away, null)).toMatchObject({ motion: 'walks away', prompt: 'She waits.', edited: true, seconds: 10 })
  // A recipe the offer holds no motion of falls back to the first motion.
  expect(opened(offer, { ...long, motion: null }).motion).toBe('breathing')

  // The button and `⇧V` pass a finished video's number, and none from a queued one or an image's view.
  expect(STATES.map((state) => remadeFrom('2', detail(null, state)))).toEqual([undefined, '2', '2', '2'])
  expect(remadeFrom(undefined, null)).toBeUndefined()
  expect(remadeFrom('2', null)).toBeUndefined()
  const router = createRouter({ history: createMemoryHistory(), routes })
  const base = '/c/wedding/renders/a1b2c3d4e5f6/summon-anime-wai/v2/41'
  expect(router.resolve(videoTo(render, '2')).fullPath).toBe(`${base}/video?from=2`)
  expect(router.resolve(videoTo({ ...render, k: '1' }, '2')).fullPath).toBe(`${base}/edit/1/video?from=2`)
  expect(router.resolve(videoTo(render)).fullPath).toBe(`${base}/video`)
  expect(large).toContain("remadeFrom(n, video) === undefined ? 'Make a video' : 'Make another'")
  // The key list names the command as the button does.
  expect(large).toContain("=== undefined ? 'make a video' : 'make another'")
  expect(screen).toContain("typeof route.query.from === 'string' ? route.query.from : undefined")
  expect(screen).toContain('await videoDetail(place.value, from)')
})

spec('ui:make-video:an-unedited-video-shows-the-composed-prompt', () => {
  // The video's words are older than the motion's: the composed ones show all the same.
  const made = { ...detail(null, 'made'), motion: 'camera only', prompt: 'She stood still.' }
  const held = opened(offer, made)
  expect(asked(held, null)).toMatchObject({ motion: 'camera only', prompt: 'She stays still.', edited: false })
  expect(leaveAsk(held)).toBeNull()
})

spec('ui:make-video:make-another-goes-back-to-the-video', () => {
  const router = createRouter({ history: createMemoryHistory(), routes })
  const base = '/c/wedding/renders/a1b2c3d4e5f6/summon-anime-wai/v2/41'
  const back = (k?: string, from?: string) => router.resolve(backTo({ ...render, k }, from)).fullPath
  expect(back(undefined, '2')).toBe(`${base}/video/2`)
  expect(back('1', '2')).toBe(`${base}/video/2`)
  // A screen opened by *Make a video* goes back to its image.
  expect(back()).toBe(base)
  expect(back('1')).toBe(`${base}/edit/1`)

  // `Esc` and *Back* both go there.
  expect(screen).toContain('const source = computed(() => backTo(props, from))')
  expect(screen).toContain('run: () => void router.push(source.value)')
  expect(screen).toContain('<RouterLink class="btn btn-secondary" :to="source">')
})

/* A stand-in for a video's element: `readyState` is set as it loads, and `finish` ends its clip. */
function standIn(readyState = 4) {
  let at = 0
  const one = {
    readyState,
    paused: true,
    ended: false,
    error: null as MediaError | null,
    get currentTime() {
      return at
    },
    set currentTime(to: number) {
      at = to
      one.ended = false
    },
    play: () => {
      one.paused = false
      return Promise.resolve()
    },
    pause: () => void (one.paused = true),
    finish: () => {
      at = 5
      one.ended = true
      one.paused = true
    },
  }
  return one
}

spec('ui:compare:two-videos-start-and-loop-together', () => {
  const both = [standIn(), standIn(0)]
  const paused = () => both.map((one) => one.paused)
  const pair = together(() => both, false)
  pair.ready()
  expect(paused()).toEqual([true, true])
  both[1].readyState = 4
  pair.ready()
  expect(paused()).toEqual([false, false])

  // One that ends waits for the other, then both start again.
  both[0].finish()
  pair.ended()
  expect(paused()).toEqual([true, false])
  both[1].finish()
  pair.ended()
  expect(both.map((one) => one.currentTime)).toEqual([0, 0])
  expect(paused()).toEqual([false, false])

  // A later `canplay`, as a rewind raises, starts nothing that was paused.
  pair.toggle()
  pair.ready()
  expect(paused()).toEqual([true, true])

  // Under *reduce motion* they stand paused until asked.
  const still = [standIn(), standIn()]
  const held = together(() => still, true)
  held.ready()
  expect(still.map((one) => one.paused)).toEqual([true, true])
  held.toggle()
  expect(still.map((one) => one.paused)).toEqual([false, false])

  // A clip that fails after the other can play leaves it to start by itself.
  const late = [standIn(), standIn(0)]
  const lone = together(() => late, false)
  lone.ready()
  late[1].error = {} as MediaError
  lone.ready()
  expect(late.map((one) => one.paused)).toEqual([false, true])
  expect(compare).toContain('@error="playing.ready()"')

  // Compare drives its videos by these, and one beside an image loops.
  expect(compare).toContain("together(() => [...(held.value?.querySelectorAll('video') ?? [])], reduced)")
  expect(compare).toContain(':loop="videos === 1"')
  expect(compare).toContain('@canplay="playing.ready()"')
  expect(compare).toContain('@ended="playing.ended()"')
})

spec('ui:compare:space-pauses-both', () => {
  const both = [standIn(), standIn()]
  const paused = () => both.map((one) => one.paused)
  const pair = together(() => both, false)
  pair.ready()

  pair.toggle()
  expect(paused()).toEqual([true, true])
  pair.toggle()
  expect(paused()).toEqual([false, false])

  // One ended stays ended while the other has not, so the two stay together.
  both[0].finish()
  pair.toggle()
  expect(paused()).toEqual([true, true])
  pair.toggle()
  expect(paused()).toEqual([true, false])
  expect(both[0].ended).toBe(true)

  // Both ended: both from the start.
  both[1].finish()
  pair.toggle()
  expect(both.map((one) => one.currentTime)).toEqual([0, 0])
  expect(paused()).toEqual([false, false])

  // A side whose clip never loads is left out, so the other still plays again after its end.
  const lone = [standIn(), { ...standIn(0), error: {} as MediaError }]
  const half = together(() => lone, false)
  half.toggle()
  lone[0].finish()
  half.toggle()
  expect(lone[0].paused).toBe(false)

  // Compare's `space` is one command, left to a focused button or link.
  expect(compare).toContain("keys: plain('Space')")
  expect(compare).toContain('!isControl(')
})

spec('ui:compare:back-opens-the-view-it-started-from', () => {
  const router = createRouter({ history: createMemoryHistory(), routes })
  const base = '/c/wedding/renders/a1b2c3d4e5f6/summon-anime-wai/v2/41'
  expect(router.resolve(compareBack(render, '2')).fullPath).toBe(`${base}/video/2`)
  expect(router.resolve(compareBack(render)).fullPath).toBe(base)
  expect(compare).toContain('run: () => void router.push(compareBack(large.value, n))')
})

spec('ui:videos:the-badge-reads-the-count', () => {
  expect([0, 1, 2].map(videoCount)).toEqual([null, '1 video', '2 videos'])
  // The Hub's tile and the cell modal's draw it.
  expect(hub).toContain('{{ videoCount(one.videos) }}')
  expect(modal).toContain('{{ videoCount(tile.videos) }}')
})
