/* The endpoints, in one module.

   A URL here is a contract between this app and `isekai/interface/ui/app.py` in
   the same repository. Every path inside a collection names the collection, and a run by
   the twelve-character digest its identifier begins with. */

import type {
  Assigned,
  Bake,
  Baked,
  Billing,
  Budget,
  Committed,
  Comparison,
  DraftedImage,
  DraftRefused,
  FieldCandidates,
  HubInfo,
  ImageRef,
  InkView,
  InputDetail,
  JobKind,
  JobSlot,
  LibraryInfo,
  Outline,
  Pair,
  Point,
  Preview,
  Proposal,
  Quote,
  RenderDetail,
  RenderOffer,
  Renders,
  SessionRecord,
  RunningSession,
  Stage1,
  TagMatches,
  TakenOut,
  Tattoo,
  TattooList,
  VideoAsk,
  VideoDetail,
  VideoOffer,
  VideoQueued,
  Deleted,
} from './types'
import { tattoosPath } from './tattoos'

/** One run in one flow of one collection: what a review URL names. */
export interface Place {
  collection: string
  digest: string
  flow: string
}

/* One place where a `Refusal` stops being HTTP and becomes an error carrying the
   pipeline's own string. `app.py` answers every refusal the same way, so this
   unwraps it the same way for every verb. */
async function request<T>(
  url: string,
  init?: RequestInit,
  answers?: (body: object) => boolean,
): Promise<T> {
  const response = await fetch(url, init)
  if (!response.ok) {
    const body = (await response.json().catch(() => ({}))) as { refusal?: string }
    // A refusal that answers the request, as a revision's per-image one does.
    if (answers?.(body)) return body as T
    throw new Error(body.refusal ?? `${url} answered ${response.status}`)
  }
  return (await response.json()) as T
}

export function get<T>(url: string): Promise<T> {
  return request<T>(url)
}

export function send<T>(
  url: string,
  method: string,
  body: unknown,
  init: RequestInit = {},
  answers?: (body: object) => boolean,
): Promise<T> {
  return request<T>(
    url,
    { ...init, method, headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) },
    answers,
  )
}

export function tags(fragment: string, limit: number): Promise<TagMatches> {
  const query = new URLSearchParams({ q: fragment, limit: String(limit) })
  return get<TagMatches>(`/api/tags?${query}`)
}

export function library(): Promise<LibraryInfo> {
  return get<LibraryInfo>('/api/library')
}

export function hub(collection: string): Promise<HubInfo> {
  return get<HubInfo>(`/api/c/${encodeURIComponent(collection)}/hub`)
}

/* A tick or an untick, for each named source; an untick of a directory holding work is refused
   on its own, beside the cells that changed. */
export function assign(
  collection: string,
  sources: string[],
  flow: string,
  remove: boolean,
): Promise<Assigned> {
  return send(`/api/c/${encodeURIComponent(collection)}/assign`, 'POST', { sources, flow, remove })
}

export function prepare(collection: string): Promise<{ job: JobSlot }> {
  return send(`/api/c/${encodeURIComponent(collection)}/prepare`, 'POST', {})
}

export function stopJob(kind: JobKind): Promise<{ job: JobSlot }> {
  return send(`/api/jobs/${kind}/stop`, 'POST', {})
}

/* How many images a collection lacks, why Render is disabled or null, and why a count
   is refused or null; it prices nothing. */
export function renderOffer(collection: string): Promise<RenderOffer> {
  return get(`/api/c/${encodeURIComponent(collection)}/render`)
}

/* One session's quote over `collections`, or, with none named, every collection
   short of images or holding a bake. It rents nothing; only `startRender` does. */
export function quoteRender(collections?: string[], without: TakenOut[] = []): Promise<Quote> {
  return send('/api/render/quote', 'POST', collections ? { collections, without } : {})
}

/* Carries the limit, the images and the bakes the dialog showed, and what it took out: a
   quote grown since is refused. */
export function startRender(
  collections: string[],
  keepOpen: boolean,
  limitS: number,
  images: number,
  bakes: number,
  without: TakenOut[],
): Promise<{ job: JobSlot }> {
  return send('/api/render', 'POST', {
    collections,
    keep_open: keepOpen,
    limit_s: limitS,
    images,
    bakes,
    without,
  })
}

/* Live disk records across the library, including renders started in a terminal. */
export function runningSessions(): Promise<{ sessions: RunningSession[] }> {
  return get('/api/sessions/running')
}

/* One render session's record; an id no record holds is refused. */
export function session(collection: string, id: string): Promise<SessionRecord> {
  return get(`/api/c/${encodeURIComponent(collection)}/sessions/${encodeURIComponent(id)}`)
}

/* Ask gpunit again; an alert clears only when its records say gone. */
export function checkBilling(): Promise<{ billing: Billing }> {
  return send('/api/billing/check', 'POST', {})
}

/* The whole table for one flow, once, the first time the reference is opened.
   Tens of kilobytes, so the filter is instant with no round trip per keystroke. */
export function fieldCandidates(flow: string): Promise<FieldCandidates> {
  return get<FieldCandidates>(`/api/fields?${new URLSearchParams({ flow })}`)
}

function at(place: Place): string {
  const [collection, digest, flow] = [place.collection, place.digest, place.flow].map(encodeURIComponent)
  return `/api/c/${collection}/review/${digest}/${flow}`
}

export function inputDetail(place: Place): Promise<InputDetail> {
  return get<InputDetail>(at(place))
}

/* The whole draft, every time. There is no Save control on the page and no
   partial update here: a debounced PUT of everything is what makes the receipt
   the page shows true.

   `saved` is the receipt this page last received, echoed back as a precondition:
   the server compares it to the draft's own mtime and answers 409 on a mismatch.
   It is the only monotonic fact on disk -- the draft carries no timestamp, no
   revision counter and no digest. Kept alive, so the flush a leaving page starts
   outlives the page. */
export function saveDraft(
  place: Place,
  fields: Record<string, string[]>,
  renders: Renders,
  model: string | null,
  saved: number | null,
): Promise<{ draft: string; saved: number; budget: Budget }> {
  const body = { fields, renders, ...(model === null ? {} : { model }), saved }
  return send(`${at(place)}/draft`, 'PUT', body, { keepalive: true })
}

/* `saved` is the precondition the draft's `PUT` states, so the page approves
   only the draft it last read: one another tab moved since answers 409. */
export function approve(
  place: Place,
  saved: number | null,
): Promise<{ approved: string | null; warnings: string[]; at: number | null }> {
  return send(`${at(place)}/approve`, 'POST', { saved })
}

/* Turns the approval back into its draft, as `approve --cancel` does, or deletes
   a copy; `back` names what the flow is left on, a draft or the approval beneath
   a copy, null where nothing is; `cancelled` is false for a flow at its draft.
   Anything made from it, or a render running for the collection, refuses. */
export function cancelApproval(
  place: Place,
): Promise<{ back: string | null; cancelled: boolean }> {
  return send(`${at(place)}/cancel`, 'POST', {})
}

/* Deletes the waiting draft, as `review --discard` does; an approval refuses.
   `saved` is the draft's precondition, so the page deletes only the draft it
   last read: one another tab moved since answers 409. */
export function discardDraft(place: Place, saved: number | null): Promise<{ discarded: string }> {
  return send(`${at(place)}/discard`, 'POST', { saved })
}

/* Drafts `flow` from every image, as `draft --flow` does: an image's own flow a
   revision, another from its approval. Each image's draft, written or an edited
   one already waiting, or none: a refusal answers each image, and is returned
   rather than thrown so the page can offer to deselect the refused. */
export function draft(
  collection: string,
  flow: string,
  images: ImageRef[],
): Promise<{ drafts: DraftedImage[] } | DraftRefused> {
  return send(
    `/api/c/${encodeURIComponent(collection)}/draft`,
    'POST',
    { flow, images },
    {},
    (body) => 'images' in body,
  )
}

export function photoUrl(place: Place): string {
  return `${at(place)}/photo`
}

export function sourceCopyUrl(place: Place, version: number): string {
  return `${at(place)}/source/${version}`
}

/* An import: a staging folder the chosen files are read into, then committed
   into a collection's `sources/` in one move, or cancelled. */
export function openStaging(): Promise<{ id: string }> {
  return send('/api/staging', 'POST', {})
}

export function cancelStaging(id: string): Promise<unknown> {
  return request(`/api/staging/${encodeURIComponent(id)}`, { method: 'DELETE' })
}

export function commitStaging(
  id: string,
  collection: string,
  asIs: string[],
  add: boolean,
): Promise<Committed> {
  return send(`/api/staging/${encodeURIComponent(id)}/commit`, 'POST', {
    collection,
    as_is: asIs,
    add,
  })
}

/* A staged file, full size, by the name it is staged as. */
export function stagedAt(id: string, name: string): string {
  return `/api/staging/${encodeURIComponent(id)}/files/${encodeURIComponent(name)}`
}

/* A staged file's preview, by the name it is staged as. */
export function stagedThumbAt(id: string, name: string): string {
  return `${stagedAt(id, name)}/thumb`
}

/* Take a read file out of its import's staging folder, before the commit. */
export function removeStaged(id: string, name: string): Promise<unknown> {
  return request(stagedAt(id, name), { method: 'DELETE' })
}

/* A source under a collection's `sources/`, by its file's name, with or without a run. */
export function sourceAt(collection: string, name: string): string {
  return `/api/c/${encodeURIComponent(collection)}/sources/${encodeURIComponent(name)}`
}

/* The source's thumbnail, upright. */
export function sourceThumbAt(collection: string, name: string): string {
  return `${sourceAt(collection, name)}/thumb`
}

/* One image of a source in a flow: `version` is the approval's number. */
export interface RenderPlace {
  collection: string
  digest: string
  flow: string
  version: number
  seed: string
}

/** Return the number an address's version spells. e.g. "v2" -> 2 */
export const versionOf = (version: string) => Number(version.replace(/^v/, ''))

export function renderAt(place: RenderPlace): string {
  const [collection, ...rest] = [place.collection, place.digest, place.flow, `v${place.version}`, place.seed]
  return `/api/c/${encodeURIComponent(collection)}/renders/${rest.map(encodeURIComponent).join('/')}`
}

export function thumbAt(place: RenderPlace): string {
  return `${renderAt(place)}/thumb`
}

export function imageAt(place: RenderPlace): string {
  return `${renderAt(place)}/image`
}

export function renderDetail(place: RenderPlace): Promise<RenderDetail> {
  return get<RenderDetail>(renderAt(place))
}

const bakeBase = (place: RenderPlace, k: number): string => `${renderAt(place)}/edit/${k}`

/* A bake's image, whole; a queued or damaged bake is refused. */
export function bakeAt(place: RenderPlace, k: number): string {
  return `${bakeBase(place, k)}/image`
}

export function bakeThumbAt(place: RenderPlace, k: number): string {
  return `${bakeBase(place, k)}/thumb`
}

/* A bake's record; a number the seed has no edit for, or a damaged record, is refused. */
export function bakeDetail(place: RenderPlace, k: number): Promise<Bake> {
  return get<Bake>(bakeBase(place, k))
}

/* Delete the render and its thumbnails; refused while a render runs for its collection. */
export function deleteRender(place: RenderPlace): Promise<{ deleted: boolean }> {
  return request(renderAt(place), { method: 'DELETE' })
}

/* What a video of the render, or of its baked edit `edit`, can be asked with; it writes nothing. */
export function videoOffer(place: RenderPlace, edit: number | null): Promise<VideoOffer> {
  return get(`${renderAt(place)}/videos/offer${edit === null ? '' : `?edit=${edit}`}`)
}

/* Queue the video `ask` words, as `isekai video` does; a refusal is the verb's own. */
export function queueVideo(place: RenderPlace, ask: VideoAsk): Promise<VideoQueued> {
  return send(`${renderAt(place)}/videos`, 'POST', ask)
}

const videoBase = (place: RenderPlace, n: string): string => `${renderAt(place)}/videos/${encodeURIComponent(n)}`

/* Made video `n`'s clip, served by byte range; a video with none to play is refused. */
export function clipAt(place: RenderPlace, n: string): string {
  return `${videoBase(place, n)}/clip`
}

/* Video `n`'s record; a number the seed has no video for, or a damaged record, is refused. */
export function videoDetail(place: RenderPlace, n: string): Promise<VideoDetail> {
  return get<VideoDetail>(videoBase(place, n))
}

/* Take queued video `n` back, as `isekai discard` does; a made or paid one is refused, as is a
   number that now holds another video than `shown`. */
export function takeBack(place: RenderPlace, n: string, shown: VideoDetail): Promise<Deleted> {
  return send<Deleted>(videoBase(place, n), 'DELETE', asShown(shown))
}

/* What a video's view showed of it, which each of its writes sends back. */
const asShown = ({ prompt, seed, edit }: VideoDetail) => ({ prompt, seed, edit })

/* Delete finished video `n`, as `isekai discard` does; a queued one is refused, as is a number
   that now holds another video than `shown`. */
export function discardVideo(place: RenderPlace, n: string, shown: VideoDetail): Promise<Deleted> {
  return send<Deleted>(`${videoBase(place, n)}/discard`, 'POST', asShown(shown))
}

/* Queue failed video `n` again, as `isekai video --again` does; a refusal is the verb's own. */
export function queueVideoAgain(place: RenderPlace, n: string, shown: VideoDetail): Promise<VideoQueued> {
  return send<VideoQueued>(`${videoBase(place, n)}/again`, 'POST', asShown(shown))
}

/** Return `place`, or its video `n`, beside `other` of its source, an image or a video, or its photograph. */
export function comparison(
  place: RenderPlace,
  other: { flow: string; version: number; seed: string; video?: number } | null,
  n?: string,
): Promise<Comparison> {
  const pair = other ? [other.flow, `v${other.version}`, other.seed].map(encodeURIComponent).join('/') : 'photo'
  const videos = new URLSearchParams()
  if (n !== undefined) videos.set('n', n)
  if (other?.video !== undefined) videos.set('other_n', String(other.video))
  const query = videos.toString()
  return get<Comparison>(`${renderAt(place)}/compare/${pair}${query && `?${query}`}`)
}

/* The tattoo library, which belongs to no collection: the uploads and the cuts of the
   photograph `digest`, each with its stage-1 state on it, and the limits the server holds
   an outline and the stages to. */
export function tattoos(digest: string): Promise<TattooList> {
  return get<TattooList>(tattoosPath(digest))
}

const asked = (digest: string): string => `?${new URLSearchParams({ digest })}`

/* A tattoo's pairs with one photograph, and the flag; no pairs for one never placed. */
export function stageOne(digest: string, name: string): Promise<Stage1> {
  return get(`/api/tattoos/${encodeURIComponent(name)}/stage1/${encodeURIComponent(digest)}`)
}

/* Replace a tattoo's pairs with a photograph, and the flag, with `stage`, whole. */
export function saveStageOne(digest: string, name: string, stage: Stage1): Promise<Stage1> {
  return send(
    `/api/tattoos/${encodeURIComponent(name)}/stage1/${encodeURIComponent(digest)}`,
    'PUT',
    stage,
  )
}

/* One kept tattoo of the photograph `digest`, with its outline and tone. */
export function tattooNamed(digest: string, name: string): Promise<Tattoo & { outline: Outline }> {
  return get(`/api/tattoos/${encodeURIComponent(name)}${asked(digest)}`)
}

/* Remove one tattoo, an upload or a cut of the photograph `digest`; it is gone for good. */
export function removeTattoo(digest: string, name: string): Promise<unknown> {
  return request(`/api/tattoos/${encodeURIComponent(name)}${asked(digest)}`, { method: 'DELETE' })
}

/* Put a file into an import's staging as the import does; answers its upload id, and
   the server reports its reading on the page's stream. */
export function stageFile(id: string, file: File): Promise<{ upload: string }> {
  return request(`/api/staging/${encodeURIComponent(id)}/files/${encodeURIComponent(file.name)}`, {
    method: 'PUT',
    body: file,
  })
}

/* Keep a staged file as a tattoo under `name`; a refusal leaves the staging open. */
export function keepTattoo(staging: string, file: string, name: string): Promise<Tattoo> {
  return send('/api/tattoos', 'POST', { staging, file, name })
}

/* Keep a cut of a run's photograph under `name`: a tattoo with no image. */
export function cutTattoo(place: Place, name: string): Promise<Tattoo> {
  return send(`/api/c/${encodeURIComponent(place.collection)}/tattoos`, 'POST', {
    name,
    digest: place.digest,
    flow: place.flow,
  })
}

/* Replace a tattoo's outline and tone with `outline`, whole. */
export function saveOutline(digest: string, name: string, outline: Outline): Promise<Outline> {
  return send(`/api/tattoos/${encodeURIComponent(name)}/outline${asked(digest)}`, 'PUT', outline)
}

/* An uploaded tattoo's image, whole. */
export function designAt(digest: string, name: string): string {
  return `/api/tattoos/${encodeURIComponent(name)}/design${asked(digest)}`
}

/* The ink on `outline`'s crop, made now and kept nowhere, on the run's photograph named by
   `place`. The box comes in `X-Ink-Box` as `x,y,w,h` and the automatic white grey in
   `X-Ink-White`. */
export function inkView(
  collection: string,
  name: string,
  outline: Outline,
  place: Place,
  signal?: AbortSignal,
): Promise<InkView> {
  const url = `/api/c/${encodeURIComponent(collection)}/tattoos/${encodeURIComponent(name)}/ink`
  const body = {
    points: outline.points,
    white: outline.white,
    neutral: outline.neutral,
    depth: outline.depth,
    digest: place.digest,
    flow: place.flow,
  }
  return readInk(url, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body), signal })
}

async function readInk(url: string, init: RequestInit): Promise<InkView> {
  return readBox(url, init, 'X-Ink-Box')
}

/* Read an answer that is a JPEG, its crop in `boxHeader` as `x,y,w,h`, and the grey in
   `X-Ink-White`. */
async function readBox(url: string, init: RequestInit, boxHeader: string): Promise<InkView> {
  const response = await fetch(url, init)
  if (!response.ok) {
    const body = (await response.json().catch(() => ({}))) as { refusal?: string }
    throw new Error(body.refusal ?? `${url} answered ${response.status}`)
  }
  const [x, y, width, height] = (response.headers.get(boxHeader) ?? '').split(',').map(Number)
  const white = Number(response.headers.get('X-Ink-White'))
  if ([x, y, width, height, white].some((one) => one === undefined || Number.isNaN(one)))
    throw new Error(`${url} answered no ink box or white point`)
  return { image: await response.blob(), box: { x, y, width, height }, white }
}

/* What a placement preview is asked with: the target (`photo` for stage 1, `render` for the
   others), the render it is placed on, the baked edit of it or none, and the stage's pairs,
   limb and exclusions. */
export interface PreviewAsk {
  target: 'photo' | 'render'
  place: Place
  version: string
  seed: string
  edit: number | null
  pairs: Pair[]
  limb: Point[] | null
  exclusions: Point[][]
}

/* The warped ink of `name` for a stage's pairs, as a JPEG on white over a crop of the target,
   made now and kept nowhere. The crop comes in `X-Preview-Box` as `x,y,w,h`. */
export function placementPreview(
  collection: string,
  name: string,
  ask: PreviewAsk,
  signal?: AbortSignal,
): Promise<Preview> {
  const url = `/api/c/${encodeURIComponent(collection)}/tattoos/${encodeURIComponent(name)}/preview`
  const body = {
    target: ask.target,
    digest: ask.place.digest,
    flow: ask.place.flow,
    version: ask.version,
    seed: ask.seed,
    edit: ask.edit,
    pairs: ask.pairs,
    limb: ask.limb,
    exclusions: ask.exclusions,
  }
  return readBox(
    url,
    { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body), signal },
    'X-Preview-Box',
  )
}

/* The pairs proposed between a run's photograph and its render `version` and `seed`, for a
   tattoo whose points on the photograph are `points`; made now and kept nowhere. A refusal
   names its fix. */
export function proposePairs(
  place: Place,
  version: string,
  seed: string,
  points: Point[],
  signal?: AbortSignal,
): Promise<Proposal> {
  return send(
    `/api/c/${encodeURIComponent(place.collection)}/place/propose`,
    'POST',
    { digest: place.digest, flow: place.flow, version, seed, points },
    { signal },
  )
}

/* Queue the edit request of `name` placed by `ask`'s pairs, limb and exclusions on the render,
   or the baked edit `ask.edit` of it: the server writes the composite and the placement, never
   the image, and answers the edit's number. A refusal names its fix. */
export function bakeTattoo(
  collection: string,
  name: string,
  ask: Omit<PreviewAsk, 'target'>,
): Promise<Baked> {
  return send(
    `/api/c/${encodeURIComponent(collection)}/tattoos/${encodeURIComponent(name)}/bake`,
    'POST',
    {
      digest: ask.place.digest,
      flow: ask.place.flow,
      version: ask.version,
      seed: ask.seed,
      edit: ask.edit,
      pairs: ask.pairs,
      limb: ask.limb,
      exclusions: ask.exclusions,
    },
  )
}
