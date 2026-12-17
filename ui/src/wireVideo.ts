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
  segments?: number
  segment?: number
}

export interface VideoRow {
  collection: string
  videos: SessionVideo[]
  refused: string | null
}

export interface VideoEstimate {
  seconds: number
  limit_s: number
  boot_s: number
  models_s: number
  teardown_s: number
  ceiling_s: number
}

export interface VideoPrice {
  about: number
  at_most: number
  keep_open: number
}

export interface VideoQuote {
  collections: VideoRow[]
  estimate: VideoEstimate
  price: VideoPrice
  disabled: string | null
}

export interface VideoRunOffer {
  disabled: string | null
  queued: number
  others: number
}
