import { computed, ref } from 'vue'
import { inputDetail, saveDraft } from '../api'
import type { Place } from '../api'
import { committed, held, redone, reloaded, removed, undone } from '../edits'
import type { Edits } from '../edits'
import type { Budget, InputDetail, Renders } from '../types'

/* Long enough that a burst of typing is one write rather than ten, short enough
   that the receipt is true by the time the operator looks up from the row. */
const DEBOUNCE = 400

/** The whole draft one save sends, and the generation that asked for it. */
interface Draft {
  payload: Record<string, string[]>
  asking: Renders
  model: string | null
  asked: number
}

/** A save's draft while it waits behind an earlier save; null once sent. */
interface Queued {
  unsent: Draft | null
  /* The pick this save carries, kept after the draft is sent so a read can see it. */
  model: string | null
}

/**
 * The draft under correction: its fields, its autosave, its undo history.
 *
 * **The server is the source of truth and there is no Save control anywhere.**
 * Every edit mutates local state and schedules a debounced `PUT` of the whole
 * draft; the last-saved timestamp comes back from the server rather than from
 * the client clock, because the receipt has to be true. If a Save button ever
 * appears, the design has been broken.
 *
 * The history lives in `ui/src/edits.ts`.
 *
 * One instance serves one collection and one flow; `open` takes the run's digest.
 */
export function useSheet(scope: Omit<Place, 'digest'>) {
  const detail = ref<InputDetail | null>(null)
  const fields = ref<Record<string, string[]>>({})
  /* ④: saved with the fields in the one `PUT`, and outside the undo stack. */
  const renders = ref<Renders>({ count: 1, seeds: [] })
  /* ④'s model: what the input holds, null where it holds none, else the pick. */
  const model = ref<string | null>(null)
  const models = computed(() => detail.value?.models ?? [])
  /* The operator's pick, the only model a save sends: an id the flow no longer
     offers is shown but never sent back, since the server refuses it. */
  let picked: string | null = null
  const budget = ref<Budget | null>(null)
  const saved = ref<number | null>(null)
  /* A save is in flight. The receipt is the only thing on the page that talks
     about saving, so it is also the only place an in-flight save can show. */
  const saving = ref(false)
  const refusal = ref<string | null>(null)
  const loading = ref(true)

  let edits: Edits = held({})
  /* One token per save, never reset: a second save can start before the first
     has answered, and an input switch can land between them. `saving` is true
     exactly while a token is held, whichever order the answers come in. Each
     holds its input, its answer, and the `saved` it leaves the draft at -- the
     receipt's, or the precondition it stated if it failed -- so `flush` can
     wait for its own input's and the next save of that input can state it. */
  const inFlight = new Map<
    number,
    { id: string; queued: Queued; landed: Promise<boolean>; leaves: Promise<number | null> }
  >()
  let token = 0
  /* Saves started and not yet sent, each waiting for an earlier save of its input. */
  let waiting = 0
  /* A slow earlier answer must never overwrite a newer one. A save can answer
     while a later one of its input waits behind it, so its budget and refusal
     are stale. The pattern is `useVocabulary`'s, applied to the write side.

     **It governs `budget` and `refusal` and nothing else.** Those describe the
     request that produced them, so an older one's answer is stale. `saved` is
     not that kind of value: it is a monotonic fact about the file on disk, so a
     late receipt carries a time the disk has already reached and the *larger*
     value wins rather than the later receipt. Discarding it was how a recoverable
     409 became a permanent one -- the client went on echoing a precondition the
     server had already moved past, and every autosave after it was refused with
     a banner blaming another tab that did not exist. */
  let generation = 0
  /* An edit not yet on disk. Set by every edit, cleared when a save starts and
     restored if it fails and no later save of its input holds the draft, so a
     flush with nothing to send sends nothing. */
  let dirty = false
  let timer: ReturnType<typeof setTimeout> | undefined
  let current = ''

  const readonly = computed(() => detail.value?.readonly ?? true)

  /* **Only the newest read of a sheet lands.** Two reads of one input can be in
     flight -- the navigation's and a refresh's -- and the older one answering
     after the sheet became editable would replace the operator's edits with the
     fields it read before them, for the next autosave to write. An older read is
     dropped whether it answers or fails, and `loading` stays up for the newest. */
  let reads = 0

  async function open(id: string): Promise<void> {
    current = id
    const mine = (reads += 1)
    dirty = false
    loading.value = true
    edits = held(edits.fields)
    let body: InputDetail
    try {
      body = await inputDetail({ ...scope, digest: id })
    } catch (reason) {
      if (mine !== reads) return
      // A read that fails has to land somewhere, and the approve bar is where
      // every other refusal lands. Without this the page sits on the skeleton
      // for ever and says nothing at all, which is the one outcome the surface
      // is not allowed to have.
      refusal.value = (reason as Error).message
      loading.value = false
      return
    }
    if (mine !== reads) return
    generation += 1
    detail.value = body
    edits = reloaded(edits, body.fields)
    fields.value = edits.fields
    renders.value = { count: body.renders.count, seeds: [...body.renders.seeds] }
    /* A save of this input that carries a pick and has not answered is newer
       than the read: the read may have been answered before it landed, so the
       pick stands, and later saves keep sending it. */
    const inFlightPick = [...inFlight.values()]
      .filter((save) => save.id === id && save.queued.model !== null)
      .at(-1)?.queued.model
    picked = inFlightPick ?? null
    model.value = picked ?? body.model
    budget.value = body.budget
    saved.value = body.saved
    refusal.value = null
    loading.value = false
  }

  /* Returns the write it started, so `approve()` can wait for it. A `flush()`
     nobody awaits races the approve `POST`, and the loser of that race is the
     operator's last correction -- either the artifact is built from the previous
     draft and the correction is unlinked with it, or the `PUT` lands after the
     approve and is refused for having no draft.

     **And it answers whether the draft reached disk**, because since the
     precondition landed a `PUT` can be *refused* rather than merely fail: an
     approved input and a stale `saved` both answer 409. A caller that waits
     without reading the answer waits for nothing. `false` is also what a
     read-only sheet answers -- nothing was written, so nothing may be built
     from it. A sheet with no edit pending sends nothing.

     **It takes a pending edit at once, then waits for every save of this input
     still in flight**, answering with the newest: an approval pressed inside a
     save's round trip must state the draft that save wrote. The edit is taken
     before the caller can switch input or the page go; `send` orders it. */
  async function flush(): Promise<boolean> {
    if (timer !== undefined) clearTimeout(timer)
    timer = undefined
    if (detail.value === null || detail.value.readonly) return false
    const id = current
    if (dirty) send()
    const answers = await Promise.all(landed(id))
    return answers.at(-1) ?? true
  }

  /* The page is going: flush, and answer whether an edit is still waiting for
     an earlier save. Its precondition is that save's receipt, which a page
     that has gone never reads, so the page asks before it goes instead of
     sending it stale to be refused as another tab's. */
  function leave(): boolean {
    void flush()
    return waiting > 0
  }

  /* The answers of every save of input `id` still in flight, in the order they started. */
  function landed(id: string): Promise<boolean>[] {
    return [...inFlight.values()].filter((save) => save.id === id).map((save) => save.landed)
  }

  /* Start one save of the whole draft as it stands now, held in `inFlight`
     until it answers. **Saves of one input are sent in order**: a save is sent
     at once when none of its input is in flight, else after the last one
     answers, stating the `saved` that one leaves -- two sent side by side would
     state the same precondition and the second be refused as another tab's.

     **A save finding the newest of its input still unsent replaces that save's
     draft** and starts nothing: the queued save carries the whole draft, so a
     second one waiting behind it would send the same fields again. */
  function send(): void {
    dirty = false
    const id = current
    const draft: Draft = {
      payload: { ...fields.value },
      asking: { count: renders.value.count, seeds: [...renders.value.seeds] },
      model: picked,
      asked: (generation += 1),
    }
    const last = [...inFlight.values()].filter((save) => save.id === id).at(-1)
    if (last?.queued.unsent) {
      last.queued.unsent = draft
      last.queued.model = draft.model
      return
    }
    const mine = (token += 1)
    const queued: Queued = { unsent: draft, model: draft.model }
    if (last !== undefined) waiting += 1
    const outcome = write(id, queued, mine, last?.leaves ?? saved.value)
    inFlight.set(mine, { id, queued, landed: outcome.then((it) => it.ok), leaves: outcome.then((it) => it.saved) })
    saving.value = true
  }

  /* A save of input `id` started after save `mine`: it holds the draft `mine` was to leave on disk. */
  function superseded(id: string, mine: number): boolean {
    return [...inFlight.entries()].some(([started, save]) => started > mine && save.id === id)
  }

  async function write(
    id: string,
    queued: Queued,
    mine: number,
    after: Promise<number | null> | number | null,
  ): Promise<{ ok: boolean; saved: number | null }> {
    // Awaited only behind an earlier save, so a save with none in flight is sent at once.
    let precondition: number | null
    if (after instanceof Promise) {
      precondition = await after
      waiting -= 1
    } else precondition = after
    // Read after the wait: a later edit may have replaced the draft while this save queued.
    const draft = queued.unsent
    queued.unsent = null
    try {
      if (draft === null) throw new Error('a save was sent with no draft')
      const receipt = await saveDraft(
        { ...scope, digest: id },
        draft.payload,
        draft.asking,
        draft.model,
        precondition,
      )
      if (current === id) {
        // The server's clock, never the browser's: a receipt the client wrote
        // for itself is a claim about a save rather than a record of one. Taken
        // whatever the generation, and only ever forwards -- see above.
        saved.value = Math.max(saved.value ?? 0, receipt.saved)
        if (draft.asked === generation) {
          budget.value = receipt.budget
          refusal.value = null
        }
      }
      return { ok: true, saved: receipt.saved }
    } catch (reason) {
      if (current === id && !superseded(id, mine)) dirty = true
      if (current === id && draft?.asked === generation) refusal.value = (reason as Error).message
      return { ok: false, saved: precondition }
    } finally {
      inFlight.delete(mine)
      saving.value = inFlight.size > 0
    }
  }

  function schedule(): void {
    if (timer !== undefined) clearTimeout(timer)
    timer = setTimeout(() => void flush(), DEBOUNCE)
  }

  /* Take `next` as the sheet's state: an edit that changed nothing marks nothing and sends nothing. */
  function take(next: Edits): void {
    if (next === edits) return
    edits = next
    fields.value = next.fields
    dirty = true
    schedule()
  }

  function commit(field: string, tag: string, replacing: number | null): void {
    take(committed(edits, field, tag, replacing))
  }

  function remove(field: string, index: number): void {
    take(removed(edits, field, index))
  }

  /* Replace ④'s count and seeds, saved like any edit. */
  function setRenders(next: Renders): void {
    renders.value = { count: next.count, seeds: [...next.seeds] }
    dirty = true
    schedule()
  }

  /* Pick ④'s model, saved like the count and outside the undo history. */
  function setModel(id: string): void {
    model.value = id
    picked = id
    dirty = true
    schedule()
  }

  function undo(): void {
    take(undone(edits))
  }

  function redo(): void {
    take(redone(edits))
  }

  return {
    detail,
    fields,
    renders,
    model,
    models,
    budget,
    saved,
    saving,
    refusal,
    loading,
    readonly,
    open,
    commit,
    remove,
    setRenders,
    setModel,
    undo,
    redo,
    flush,
    leave,
  }
}
