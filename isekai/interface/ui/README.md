# `interface/ui/` — the app

The library, each collection's hub and Review, served on the loopback address by `isekai ui`. Its files and
who imports them are [`interface/README.md`](../README.md)'s table; this page says what the app does
with them.

```
Home ─ New collection ─▶ import sheet ─▶ <collection>/sources/
hub ─ tick ─▶ assign ─▶ Prepare ─▶ prepare: per photograph tag → caption → its sheets ─▶ /events ─▶ the cells
Review ─▶ /c/<collection>/review ─▶ the head ─▶ Review ─▶ approve
hub ─ Render ─▶ quote ─▶ confirm ─▶ volume up ─▶ render ─▶ volume down ─▶ /events ─▶ the drawer
render ─▶ <collection>/sessions/<id>.json ─▶ GET …/sessions/<id> ─▶ the render drawer
hub ─ ⇧V ─▶ quote ─▶ confirm ─▶ volume up in video/ ─▶ render --videos ─▶ volume down ─▶ /events ─▶ the video drawer
```

- **Import.** The sheet sends each chosen file in its own `PUT`, a bar each, answered once its bytes
  land. The import's reader in `uploads.py` then reads the files into the library's
  `.staging/` one at a time through `pipeline/importing.py`, cleaning each to its pixels and orientation and verifying it, and
  the page's stream, naming the import, reports each tile's step; a read tile shows its preview. Each upload
  keeps its own state under the upload id its `PUT` answers, so two files of one name are two tiles. Import
  seals the reader, so no upload lands once it commits the collection's `sources/` in one move. A staging
  folder left behind is swept when the server starts.
- **A tick** is `POST /api/c/{collection}/assign`, the same `assign` `isekai assign` runs: a flow's empty
  directory in the source's run. An untick of a directory holding work is refused, so a tick never deletes work.
- **Prepare** is one job in its own slot (`jobs.py`), beside the render's. It asks Ollama first, then
  runs `isekai prepare` over the cells as one child, each photograph tagged, captioned and sheeted before
  the next, with `--progress json`, each line of its prose appended to the collection's `log.txt` as `[prepare] …`. Stop, `POST
  /api/jobs/prepare/stop`, sends its child SIGINT; the server stopping interrupts every job.
- **Render** has the other slot, its prose logged as `[render] …` in every collection it renders. `POST
  /api/render/quote` takes the render verb's own quote over the named collections, or every one short of images or
  holding a bake: per collection and flow what renders, each source with its run, each bake with its photograph
  and version, less what `without` takes out, and one estimate, limit and price at most. The confirmation carries
  `images` and `bakes` beside the limit, and a quote taken again that differs is refused; a session of bakes alone
  runs. The offer of `GET …/render` carries `bakes` and `other_bakes`, which the Render bar counts beside images.
  Of the render's routes, only `POST /api/render` rents: `gpunit volume up --yes`, then `isekai render --limit … --session <id>
  --progress json <runs>… --without …`, then `volume down` unless the window is kept.
- **The video session** has the third slot, its prose logged as `[video] …`. `GET /api/c/{collection}/video-offer`
  counts the queued videos, here and elsewhere, and says why no session starts,
  keeping the counts beside a refusal. `POST /api/videos/quote` takes
  `render --videos`'s own quote, less what `without` takes out, and rents nothing; it is priced 0 when every clip
  is on disk, and disabled while a video session of any process holds a collection. `POST /api/videos/session` rents:
  it quotes again, refuses a longer limit or another count of videos, then runs `gpunit volume up` in `video/`,
  `isekai render --videos …` and `volume down` unless kept, opening no volume when every paid clip is on disk. Stop
  is `POST /api/jobs/video/stop`. The slot holds the videos as quoted, moved by the child's lines, a chain's `segment`
  line setting the running segment of the video it names; while it runs, a
  delete of a render with videos, an approval's cancel and a video's take-back, discard and queue-again in its
  collections are refused.
- **Delete** on a render's large view, `⇧⌫`, asks first; Yes is `DELETE …/renders/{digest}/{flow}/{version}/{seed}`, refused
  while this server's render slot runs or a session of any process holds the collection, then the Hub opens on the cell.
- **Sessions** are read from the records the render verb writes, `<collection>/sessions/<id>.json`:
  `GET …/sessions/<id>` serves one to the render drawer, and the render slot adds the volume steps and Stop.
  `GET /api/sessions/running` reads process-held liveness locks across the library, each before its record, so a
  damaged record no render holds is never read; local polling refreshes the drawer's record every two seconds, so
  terminal renders show on every screen too. A failed poll marks the last
  answer unconfirmed on every screen, and an unconfirmed render never hides the billing alert.
  The alert's way out is `/billing`, which distinguishes unknown billing, an open volume and confirmed absence.
- **The large view** shows an image, headed by its version, and walks the photograph's row; the hub's cells
  carry each image and what each newest approval lacks. The large view sets an image
  beside the approval's filled fields, the photograph's thumbnail above its actions, and the chain of its bakes and
  videos, as `GET …/{seed}` carries them; `j` `k` walk its rows that have a view. A bake has its own routes,
  `…/{seed}/edit/{k}` for its record and `/image` and `/thumb` under it; a queued bake's image and a damaged record
  are refused, naming the session or the file, and no route writes or deletes a bake. A thumbnail, a render's or a
  source's, is made once, into the library's `.cache/`.
- **A video** is asked for on its own screen and queued by `POST …/{seed}/videos`, which runs `isekai video`. A
  video's own view reads `…/{seed}/videos/{n}` for its record. *Take back* is `DELETE` of it, which runs
  `isekai discard`; a made or paid one is refused, naming what to run, and so is a number that now holds another
  video than the view showed.
- **A finished video**: its clip is `GET …/videos/{n}/clip`, whole or by byte range, refused unless the video is made
  and its clip is there. `POST …/videos/{n}/discard` deletes a made, failed or missing one by `isekai discard`, and
  `POST …/videos/{n}/again` queues a failed one by `isekai video --again`; both are refused for a number that now
  holds another video than the view showed.
- **Billing** (`billing.py`) is read from gpunit's records, the image project's in `.gpunit/` and the video
  project's in `video/.gpunit/`, each apart: a pod alert, the window's quiet item, or the band. A project's gpunit is
  asked at start, every half minute while its session runs or its alert is open, and on Check again. A video alert
  holds the video session and leaves Render offered.
- **`/events`** (`events.py`) streams a snapshot of the three job slots, billing, the collection's hub and the import's
  files on every connect, then a `cell` event per progress line, the cell's stage read again from disk. A page
  holds one stream, naming its collection and its open import, and it opens again when either changes. A collection or
  an import it cannot read is left out of the snapshot, so the stream still opens.

The columns are the flows `config/ui.json` offers. The render's confirmation and the video dialog's are the acts that
spend money, each as the CLI's own verb
([D4](../../../docs/decisions.md#d4--the-ui-runs-stages-only-as-the-clis-children)).
