/* The words of the confirmation dialog: its title, and the name it shows under it. */

export interface Confirmation {
  title: string
  name: string | null
}

/** Return the question asked before a render is deleted, naming each bake and video that goes
    with it, or nothing where it has none.
    e.g. ([{k: 1}], [{k: 2}, {k: 1}]) -> name "edit 1 · video 1 · video 2" */
export function deletion(bakes: readonly { k: number }[], videos: readonly { k: number }[]): Confirmation {
  const named = (noun: string, rows: readonly { k: number }[]) =>
    rows
      .map((row) => row.k)
      .sort((a, b) => a - b)
      .map((k) => `${noun} ${k}`)
  const gone = [...named('edit', bakes), ...named('video', videos)]
  return { title: 'Delete this render?', name: gone.length ? gone.join(' · ') : null }
}

/** Return the question asked before video `k` is deleted.
    e.g. ("2", "breathing") -> name "video 2 · breathing" */
export function videoDeletion(k: string, motion: string | null): Confirmation {
  return { title: 'Delete this video?', name: motion === null ? `video ${k}` : `video ${k} · ${motion}` }
}

/** Return `run` with `told` called once it succeeds, so the word does not travel through the
    dialog that asked: one dismissed while `run` is pending is gone when `run` settles. A refusal
    tells nothing and is thrown on. */
export function reporting<T>(run: () => Promise<T>, told: () => void): () => Promise<T> {
  return async () => {
    const done = await run()
    told()
    return done
  }
}

/** Return the question asked before the tattoo `name` is removed.
    e.g. "bow" -> { title: "Remove this tattoo?", name: "bow" } */
export function removal(name: string): Confirmation {
  return { title: 'Remove this tattoo?', name }
}
