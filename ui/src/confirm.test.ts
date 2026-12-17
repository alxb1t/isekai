import { expect } from 'vitest'
import { deletion, removal, reporting, videoDeletion } from './confirm'
import { spec } from './test/spec'
import large from './views/RenderLarge.vue?raw'

spec('ui:delete-render:the-dialog-names-bakes-and-videos', () => {
  // The bakes by number, then the videos by number, whatever order they are listed in.
  expect(deletion([{ k: 1 }], [{ k: 2 }, { k: 1 }])).toEqual({
    title: 'Delete this render?',
    name: 'edit 1 · video 1 · video 2',
  })
  expect(deletion([{ k: 3 }, { k: 1 }], []).name).toBe('edit 1 · edit 3')
  expect(deletion([], []).name).toBeNull()
  // The large view asks it of the render's own lists.
  expect(large).toContain('deletion(detail.value.bakes, detail.value.videos)')
})

spec('ui:delete-video:the-dialog-names-the-video', () => {
  expect(videoDeletion('2', 'breathing')).toEqual({ title: 'Delete this video?', name: 'video 2 · breathing' })
  expect(videoDeletion('2', null).name).toBe('video 2')
  // `⇧⌫` opens it on a video's view, asked of the video's number and motion.
  expect(large).toContain("keys: [shifted('Backspace')],")
  expect(large).toContain('videoDeletion(n, shown.motion)')
})

spec('ui:picker:remove-asks-in-a-dialog', async () => {
  expect(removal('bow')).toEqual({ title: 'Remove this tattoo?', name: 'bow' })
  // The name is the tattoo's own, so two removals differ.
  expect(removal('arm').name).toBe('arm')
  // The removal reports itself done when its request succeeds, with no dialog to carry the word:
  // one dismissed while the request ran must not leave the removed tattoo on the picker.
  const told: string[] = []
  let finish: () => void = () => undefined
  const slow = new Promise<void>((resolve) => {
    finish = resolve
  })
  const pending = reporting(() => slow, () => told.push('bow'))()
  expect(told).toEqual([])
  finish()
  await pending
  expect(told).toEqual(['bow'])
  // A refusal reports nothing, and is still thrown for the dialog to show.
  const refused = reporting(() => Promise.reject(new Error('no such tattoo')), () => told.push('arm'))
  await expect(refused()).rejects.toThrow('no such tattoo')
  expect(told).toEqual(['bow'])
})
