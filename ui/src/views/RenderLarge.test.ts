import { expect } from 'vitest'
import { spec } from '../test/spec'
import { latest } from '../composables/useDeletion'
import { modelLine } from '../models'

spec('ui:model-pick:the-side-panels-line-is-the-label-the-id-or-none', () => {
  expect(modelLine({ model: 'sinozick', model_label: 'Sinozick' })).toBe('Sinozick')
  expect(modelLine({ model: 'sinozick', model_label: null })).toBe('sinozick')
  expect(modelLine({ model: null, model_label: null })).toBeNull()
})

spec('ui:delete-render:the-hub-opens-without-the-deleted-render', async () => {
  // The post-deletion Hub read is pending, the operator leaves, then the read ends: no push.
  const pending = latest()
  const pushed: string[] = []
  let finish: () => void = () => undefined
  const reload = new Promise<void>((resolve) => (finish = resolve))
  const opening = (async () => {
    const still = pending.begin()
    await reload
    if (still()) pushed.push('hub')
  })()
  pending.drop()
  finish()
  await opening
  expect(pushed).toEqual([])

  // A read that ends while the view stays pushes once.
  const kept = latest()
  const still = kept.begin()
  await Promise.resolve()
  expect(still()).toBe(true)
})
