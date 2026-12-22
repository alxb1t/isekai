import type { RenderDetail } from './wire'

/** Return the model's line of a render's detail: its label, else its id, else null.
    e.g. {model: "sinozick", model_label: "Sinozick"} -> "Sinozick"; {model: "sinozick", model_label: null} -> "sinozick" */
export function modelLine(detail: Pick<RenderDetail, 'model' | 'model_label'>): string | null {
  return detail.model_label ?? detail.model
}
