import { get, send } from './api'
import type { JobSlot } from './types'
import type { VideoQuote, VideoRunOffer } from './wireVideo'

/* A video taken out of one session: its collection, render, seed and number. It stays
   queued for a later session. */
export interface VideoOut {
  collection: string
  run: string
  flow: string
  version: number
  seed: string
  video: number
}

/* How many videos a collection and every other queue, and why none is made, or null;
   it prices nothing. */
export function videoOffer(collection: string): Promise<VideoRunOffer> {
  return get(`/api/c/${encodeURIComponent(collection)}/video-offer`)
}

/* One video session's quote over `collections`, or, with none named, every collection
   with a video. It rents nothing; only `startVideos` does. */
export function quoteVideos(collections?: string[], without: VideoOut[] = []): Promise<VideoQuote> {
  return send('/api/videos/quote', 'POST', collections ? { collections, without } : {})
}

/* Carries the limit and the count of videos the dialog showed, and what it took out: a
   quote grown since is refused. */
export function startVideos(
  collections: string[],
  keepOpen: boolean,
  limitS: number,
  videos: number,
  without: VideoOut[],
): Promise<{ job: JobSlot }> {
  return send('/api/videos/session', 'POST', {
    collections,
    keep_open: keepOpen,
    limit_s: limitS,
    videos,
    without,
  })
}
