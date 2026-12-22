import { expect } from 'vitest'
import { createSSRApp, h } from 'vue'
import { renderToString } from 'vue/server-renderer'
import { spec } from '../test/spec'
import RendersBlock from './RendersBlock.vue'

const gothic = [
  { id: 'moriimee', label: 'MoriiMee Gothic Niji' },
  { id: 'sinozick', label: 'Sinozick' },
]
const wai = [{ id: 'wai-v17', label: 'WAI-illustrious v17' }]

/* ④ drawn as Review draws it, to the string a browser would first receive. */
function drawn(models: typeof gothic, model: string | null, readonly = false): Promise<string> {
  const props = { renders: { count: 1, seeds: [] }, readonly, models, model }
  return renderToString(createSSRApp({ render: () => h(RendersBlock, props) }))
}

/* The label of each option of the select and whether it is the selected one, in order. */
function options(html: string): [string, boolean][] {
  return [...html.matchAll(/<option([^>]*)>\s*([^<]*?)\s*<\/option>/g)].map((one) => [
    one[2],
    one[1].includes('selected'),
  ])
}

spec('ui:model-pick:the-select-lists-the-models-by-label', async () => {
  const none = await drawn(gothic, null)
  expect(none).toContain('data-model')
  expect(options(none)).toEqual([
    ['MoriiMee Gothic Niji', true],
    ['Sinozick', false],
  ])
  expect(options(await drawn(gothic, 'sinozick'))).toEqual([
    ['MoriiMee Gothic Niji', false],
    ['Sinozick', true],
  ])
})

spec('ui:model-pick:one-model-an-approval-or-an-unoffered-model-is-text', async () => {
  const one = await drawn(wai, null)
  expect(one).not.toContain('<select')
  expect(one).toContain('WAI-illustrious v17')

  const approved = await drawn(gothic, 'sinozick', true)
  expect(approved).not.toContain('<select')
  expect(approved).toContain('Sinozick')
  expect(approved).not.toContain('MoriiMee')

  const unnamed = await drawn(gothic, null, true)
  expect(unnamed).toContain('MoriiMee Gothic Niji')

  const lost = await drawn(gothic, 'old-model')
  expect(lost).not.toContain('<select')
  expect(lost).toContain('old-model')
})
