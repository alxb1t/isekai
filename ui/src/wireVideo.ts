/* Written by `tools/derive_wire.py` from `isekai/interface/ui/shapes_video.py`. */

export interface SessionVideo {
  collection: string
  run: string
  digest: string
  flow: string
  version: number
  seed: string
  video: number
  edit: number | null
  name: string
  motion: string | null
  state: 'waiting' | 'made' | 'failed'
  message: string | null
}
