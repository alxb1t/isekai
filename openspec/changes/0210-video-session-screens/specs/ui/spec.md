## ADDED Requirements

### Requirement: The app runs a video session as the CLI's child

The system SHALL run a confirmed video session in a video slot of its own, beside the Prepare and the render: it SHALL
open the video project's volume with gpunit in `video/`, run `isekai render --videos --limit … --session …
--progress json` over the chosen collections with a `--without` per video taken out, and close the volume unless kept,
opening none when every video is already on disk. Stop SHALL interrupt the child, a stopping server SHALL wait for it
as for a render and name the video volume's `volume down` when its window is not closed, and each line the child
reports SHALL move its video. While it runs, a delete of a render with videos, an approval's cancel and a
video's take-back, discard and queue-again in its collections SHALL be refused.

The app runs stages only as the CLI's children, so a session from a page does what the terminal does. A video pod and
a render pod are separate, so neither job waits for the other, and a clip already paid for costs no volume.

#### Scenario: the volume opens around the session
- **Key:** `ui:video-job:the-volume-opens-around-the-session`
- **Layers:** unit
- **WHEN** a video session with one video taken out runs to its end
- **THEN** the video volume is opened, the child runs `render --videos` with that `--without`, and the volume is closed
- **AND** with the volume kept it is not closed

#### Scenario: free work opens no volume
- **Key:** `ui:video-job:free-work-opens-no-volume`
- **Layers:** unit
- **WHEN** a video session holds only videos whose clips are already on disk
- **THEN** the child runs and gpunit is asked for no volume

#### Scenario: a line moves its video
- **Key:** `ui:video-job:a-line-moves-its-video`
- **Layers:** unit
- **WHEN** the child reports one video made and the next left unmade
- **THEN** the slot's first video reads made
- **AND** its second reads failed, with the child's message

#### Scenario: a running job holds its collections
- **Key:** `ui:video-job:a-running-job-holds-its-collections`
- **Layers:** unit
- **WHEN** a delete of a render with a video is asked in a collection of a video job whose volume is still coming up
- **THEN** it is refused, a video session named

#### Scenario: a video session runs beside a render
- **Key:** `ui:video-job:a-video-session-runs-beside-a-render`
- **Layers:** unit
- **WHEN** a video session is confirmed while a render runs
- **THEN** each runs in its own slot
- **AND** a second video session is refused

#### Scenario: Stop ends the session and closes the volume
- **Key:** `ui:video-job:stop-closes-the-volume`
- **Layers:** unit
- **WHEN** Stop is asked of a running video session
- **THEN** its child is interrupted and the video volume is closed

#### Scenario: a stopping server names the video volume
- **Key:** `ui:video-job:a-stopping-server-names-the-video-volume`
- **Layers:** unit
- **WHEN** the server stops mid video session and the video volume does not close
- **THEN** the terminal names the video project's `volume down` command

### Requirement: A video session is quoted and confirmed in a dialog

The system SHALL open, on `⇧V` on a hub with videos queued, a dialog over the Hub, holding no URL, of every collection
with queued videos in the Library's order, each ticked, with a tile per video captioned by its source's name and
motion; `×` or `⌫` SHALL take a video out of this session alone, and each untick or take-out SHALL quote again. The
quote SHALL be free and made by the verb's own checks, estimate, limit and price, and the button SHALL be disabled,
its reason beside it, while a video session runs, no key stands, a video is refused, the limit would pass the ceiling,
nothing is ticked or a video session of any process holds a named collection. Its `Mod+↵` SHALL confirm, refused when
the limit grew or the count of videos changed. A session whose every clip is on disk SHALL be quoted at no cost, and
the dialog SHALL say nothing is rented. A refusal of the whole quote SHALL keep the hub's counts of queued videos, as
its reason.

The price is agreed where it is read. One function prices the dialog and the session, so they cannot disagree, and a
video taken out stays queued for a later session.

#### Scenario: the quote is the verb's
- **Key:** `ui:video-quote:the-quote-is-the-verbs`
- **Layers:** unit
- **WHEN** videos queued in two collections are quoted
- **THEN** each is listed with its source and motion
- **AND** the limit and the price are those `render --videos` prints over the same roots

#### Scenario: a video taken out is not quoted
- **Key:** `ui:video-quote:a-video-taken-out-is-not-quoted`
- **Layers:** unit
- **WHEN** a quote names one queued video in `without`
- **THEN** it is left out of the videos and the estimate
- **AND** its record stays `queued`

#### Scenario: a refused video disables the button
- **Key:** `ui:video-quote:a-refused-video-disables`
- **Layers:** unit
- **WHEN** a queued video's source is gone
- **THEN** the quote is disabled with the CLI's refusal
- **AND** taking that video out lifts it

#### Scenario: a changed quote is refused
- **Key:** `ui:video-quote:a-changed-quote-is-refused`
- **Layers:** unit
- **WHEN** a confirmation names a shorter limit or another count than a fresh quote
- **THEN** it is refused and no job starts

#### Scenario: the dialog opens over queued videos
- **Key:** `ui:video-quote:the-dialog-opens-over-queued-videos`
- **Layers:** unit
- **WHEN** `⇧V` is pressed on a hub with no video queued in any collection, then with one queued
- **THEN** the first press opens nothing and the second opens the dialog

#### Scenario: the dialog confirms what it shows
- **Key:** `ui:video-quote:the-dialog-confirms-what-it-shows`
- **Layers:** unit
- **WHEN** `Mod+↵` is pressed in the dialog after a video is taken out and the volume kept
- **THEN** the confirmation carries the shown limit and count, the ticks, that video and the volume choice

#### Scenario: an emptied row reads all removed
- **Key:** `ui:video-quote:an-emptied-row-reads-all-removed`
- **Layers:** unit
- **WHEN** every video of a collection's row is taken out
- **THEN** the row reads `all removed` and cannot be ticked

### Requirement: A video session opens in the drawer

The system SHALL draw the video slot's session in the session drawer: its time against its limit, the videos made of
those asked, the steps volume up, pod boot, models, videos, teardown and volume down, and a grid per collection with a
tile per video in the order made, waiting, running, made or failed with the CLI's words. `h` `l` SHALL move among
tiles, `j` `k` among collections and `↵` open a made video's player, and confirming a session SHALL open it. It SHALL
offer Stop while it runs; ended, it SHALL say when and how many of how many, after a stop mark the rest queued again,
and say `Nothing is billing.` only when teardown and volume down are confirmed and no pod or volume is recorded. When a
render and a video session both run, `⇧G` and `⇧V` SHALL switch between them.

The slot holds what is still to come, which no record does, and it keeps the ended session until another video session
starts or the server stops.

#### Scenario: the steps and tiles follow the job
- **Key:** `ui:video-drawer:the-steps-and-tiles-follow-the-job`
- **Layers:** unit
- **WHEN** the pod is ready, the models are landed and one of two videos is made
- **THEN** the videos step runs, the first tile reads made and the second running

#### Scenario: a failed video shows the CLI's words
- **Key:** `ui:video-drawer:a-failed-video-shows-the-cli-words`
- **Layers:** unit
- **WHEN** a video is reported unmade with a message
- **THEN** its tile reads failed and the message stands under the grids

#### Scenario: a stop queues the rest again
- **Key:** `ui:video-drawer:a-stop-queues-the-rest-again`
- **Layers:** unit
- **WHEN** a session is stopped with one of two videos made
- **THEN** the other reads `queued again`
- **AND** the foot says it stopped with 1 of 2 made

#### Scenario: nothing billing needs known absence
- **Key:** `ui:video-drawer:nothing-is-billing-needs-known-absence`
- **Layers:** unit
- **WHEN** a session ends done, first with its volume kept, then with it closed and nothing recorded
- **THEN** `Nothing is billing.` is said only the second time

#### Scenario: a made video plays
- **Key:** `ui:video-drawer:a-made-video-plays`
- **Layers:** unit
- **WHEN** `↵` is pressed on a made tile, then `Esc`
- **THEN** the video's player opens over the drawer and then closes, the drawer staying

#### Scenario: both sessions switch
- **Key:** `ui:video-drawer:both-sessions-switch`
- **Layers:** unit
- **WHEN** a render and a video session run and `⇧V`, then `⇧G`, are pressed in the drawer
- **THEN** it shows the video session, then the render

#### Scenario: the drawer opens on the session shown last
- **Key:** `ui:video-drawer:the-drawer-opens-on-the-last-shown`
- **Layers:** unit
- **WHEN** `⌃;` opens the drawer after it showed one kind of session, and before it showed any
- **THEN** it opens on that kind, and else on the session started last

### Requirement: The shell shows both sessions

The system SHALL, while a video session runs, give the app bar a video clock beside the render's, opening the drawer on
it, have the job strip read the video job's number of videos, its time against its limit and `models` while they land,
and hold on the hub's bar a video group after the render's: the queued videos with *Make videos*, or the running
session's totals. *Make videos* SHALL take the accent only when the bar's *Render* does not.

A running session bills by the minute wherever the operator is, so every screen says so, and one screen keeps one
accent.

```
● render 06:41   ● video 12:05                          app bar
job · video   video 2 of 2 · 14:10 of ≤28:30            job strip
2 images ready to render   Render ⇧G │ 2 videos queued  Make videos ⇧V     hub bar
```

#### Scenario: each running session has a clock
- **Key:** `ui:video-shell:each-running-session-has-a-clock`
- **Layers:** unit
- **WHEN** a render and a video session run
- **THEN** the app bar holds a clock for each

#### Scenario: the job strip reads the video job
- **Key:** `ui:video-shell:the-strip-reads-the-video-job`
- **Layers:** unit
- **WHEN** a video session lands its models, makes its second video and ends
- **THEN** the strip reads `video 0 of 2 · models`, then `video 2 of 2`, each with its time against the limit
- **AND** idle it reads the video job's outcome

#### Scenario: the hub's bar holds a video group
- **Key:** `ui:video-shell:the-bar-holds-a-video-group`
- **Layers:** unit
- **WHEN** videos are queued with no image short, then with images ready to render
- **THEN** *Make videos* carries the accent the first time and not the second

## MODIFIED Requirements

### Requirement: The page is told of a job as it runs

The system SHALL serve an event stream that, on every connection, sends a snapshot of the three job slots, the Prepare,
the render and the video, and, when a collection is named, that collection's hub, and then sends each change as the
job's stages report it. A running Prepare snapshot SHALL carry its accepted total, completed count and start time. A
hub opened while the slot holds its collection's failed Prepare SHALL show that job's message until Discard on that
collection's hub dismisses it in that page. A page SHALL hold one event stream, naming the collection its screen shows
and the import it has open, and SHALL open it again when either changes. When the surface stops, its streams SHALL end
before the server's graceful wait expires, without cancellation errors; a terminal interrupt SHALL exit quietly after
cleanup.

A reload or a second tab gets the whole truth at once; a job's progress reaches the page as the verbs report it. A
job outlives its page, so a failure that happened while no page was open is still told. Every connect brings a
snapshot of the slots and the hub, so a stream opened again loses no job and no cell's stage; a cell's running mark
and its refusal arrive only as they happen, so a stream opened after them lacks them until that cell next changes.
One connection a page leaves the browser's others free.

#### Scenario: a connection starts with a snapshot
- **Key:** `ui:events:a-connection-starts-with-a-snapshot`
- **Layers:** unit
- **WHEN** the stream is opened for a collection
- **THEN** its first event carries the three job slots and that collection's hub

#### Scenario: a stage's report reaches the stream
- **Key:** `ui:events:a-stages-report-reaches-the-stream`
- **Layers:** unit
- **WHEN** a running stage reports an item done
- **THEN** the stream sends that cell's new stage

#### Scenario: a stream sends only its collection's cells
- **Key:** `ui:events:a-stream-sends-only-its-collections-cells`
- **Layers:** unit
- **WHEN** a stream is open for a collection and a cell of another collection changes
- **THEN** the stream does not send that cell
- **AND** it sends the job and the cells of its own collection that follow

#### Scenario: a reconnect keeps Prepare progress
- **Key:** `ui:events:a-reconnect-keeps-prepare-progress`
- **Layers:** unit
- **WHEN** a connection is opened while Prepare has completed part of its work
- **THEN** its snapshot carries the same fixed total, completed count and start time as the running job

#### Scenario: stopping ends open streams quietly
- **Key:** `ui:events:stopping-ends-open-streams-quietly`
- **Layers:** unit
- **WHEN** the surface receives a terminal interrupt with event streams open
- **THEN** the streams end within the graceful wait and the surface exits with status 130 without cancellation errors
- **AND** a running job is interrupted and its cleanup and recovery messages remain visible

#### Scenario: a hub opened after a failure shows it
- **Key:** `ui:events:a-hub-opened-after-a-failure-shows-it`
- **Layers:** unit
- **WHEN** a hub opens while the slot holds its collection's failed Prepare
- **THEN** the Prepare bar shows the job's message
- **AND** once Discard dismisses it, a hub opened again in that page does not

#### Scenario: one stream follows the batch and the import
- **Key:** `ui:events:one-stream-follows-the-batch-and-the-import`
- **Layers:** unit
- **WHEN** a page opens a collection, then an import inside it
- **THEN** it holds one stream, opened again naming the collection and then the import too
- **AND** the stream it closed is the only other one it opened

#### Scenario: a job event fills its kind's slot
- **Key:** `ui:events:a-job-event-fills-its-kinds-slot`
- **Layers:** unit
- **WHEN** a render's event arrives while a Prepare runs
- **THEN** the page holds both jobs, each in its own slot

### Requirement: Billing state is read from gpunit's own records

The system SHALL show a pod as possibly billing when gpunit holds a pod record or a pending create while no session of
its project runs, in the image project and in the video project, `video/.gpunit/`, each apart. It SHALL ask gpunit for
a project's status only on start, every half minute while a session runs or an alert is open, and on Check again, and
SHALL clear an alert only when gpunit confirms the pod or volume gone. It SHALL offer the alert's way out on its own
page, `/billing`, which the alert band opens, naming each project's commands. It SHALL show an open volume as a quiet
item until the end gpunit recorded for its window, and as the alert band after it. A video pod alert or a video volume
past its window SHALL hold the video session's button and never Render, and a render's alert SHALL never hold video.
`/billing` SHALL judge each project apart, a running session hiding its own project's state alone. The page SHALL show
unknown billing while its first snapshot is pending and an open volume while one is recorded; it SHALL say nothing is
billing only when every pod and volume is known absent.

gpunit already records what it created; reading those records adds no state to disagree with them. Idle, the surface
reaches nothing. Each project has a pod and a volume of its own, so each alert holds only the work that would add to
it.

#### Scenario: a pod record without a session is an alert
- **Key:** `ui:billing:a-pod-record-is-an-alert`
- **Layers:** unit
- **WHEN** gpunit holds a pod record and no session runs
- **THEN** the pod alert is shown
- **AND** Render is disabled

#### Scenario: a video pod record holds video alone
- **Key:** `ui:billing:a-video-pod-holds-video-alone`
- **Layers:** unit
- **WHEN** the video project holds a pod record and no video session runs
- **THEN** the video pod alert is shown and the video session's button disabled
- **AND** Render stays offered

#### Scenario: a running session hides no other alert
- **Key:** `ui:billing:a-running-session-hides-no-other-alert`
- **Layers:** unit
- **WHEN** a render runs while the video project holds a pod record
- **THEN** `/billing` offers the video pod's way out

#### Scenario: a video volume is quiet, then the band
- **Key:** `ui:billing:a-video-volume-is-quiet-then-banded`
- **Layers:** unit
- **WHEN** the video project's window record ends in the future, then in the past
- **THEN** it is the quiet item, then the alert band

#### Scenario: the shell names the video volume and pod
- **Key:** `ui:billing:the-shell-names-the-video-project`
- **Layers:** unit
- **WHEN** the video project alerts or holds an open volume
- **THEN** the band or the quiet item names the video pod or volume
- **AND** `/billing` names the commands that run in `video/`

#### Scenario: an alert clears only on gpunit's word
- **Key:** `ui:billing:an-alert-clears-on-evidence`
- **Layers:** unit
- **WHEN** Check again is asked for and gpunit still reports the pod
- **THEN** the alert stays

#### Scenario: gpunit is asked while a session runs or an alert is open
- **Key:** `ui:billing:gpunit-is-asked-while-a-session-or-an-alert-is-open`
- **Layers:** unit
- **WHEN** the surface starts, and then a session runs, and then an alert is open, and then neither
- **THEN** gpunit is asked once on start, and again at each interval while a session runs or an alert is open
- **AND** it is asked no more once neither holds, or once the surface stops

#### Scenario: an ask that raises does not stop the asking
- **Key:** `ui:billing:an-ask-that-raises-does-not-stop-the-asking`
- **Layers:** unit
- **WHEN** an ask of gpunit raises, on start or at an interval while a session runs or an alert is open
- **THEN** gpunit is asked again at the next interval while a session runs or an alert is open
- **AND** Check again, asked for, still raises to its caller

#### Scenario: a volume past its window takes the band
- **Key:** `ui:billing:a-volume-past-its-window-takes-the-band`
- **Layers:** unit
- **WHEN** gpunit's window record ends in the past and the volume is still recorded
- **THEN** the alert band is shown in place of the quiet item

#### Scenario: billing clearance requires known absence
- **Key:** `ui:billing:clearance-requires-known-absence`
- **Layers:** unit
- **WHEN** billing is unknown, a volume is open, or both resources are known absent
- **THEN** the page respectively shows pending state, the open volume, or nothing billing

### Requirement: The running render opens in a drawer every screen offers

The system SHALL show the running render in a session drawer: a modal dialog as wide as its widest grid, at least half
the window and 480 px, at most the window less 100 px, a wider grid scrolling inside it, on the right, over a dark
backdrop, holding no URL. `⌃;` SHALL open and close the session drawer on every screen, from a field too, on the kind of
session it showed last, else the one started last, and the running render's link SHALL open it on the render;
confirming a render SHALL open it, and a render started from the terminal SHALL open nothing. Its bar and the Render
bar SHALL show one progress, the images done over the images asked, from one function, the drawer keeping the time
against the limit as text. It SHALL read the running render's record, live while it runs, with the volume steps and
Stop the job adds; after it ends it SHALL show that session's outcome, its images and its time until the app reloads or
another render starts; with neither it SHALL say no render runs. Its images SHALL be a grid per collection the session
renders, stacked in its recorded collection order, retaining scan order for older records without it, each headed by
its name: a column for each photograph the session was asked to render, a row for each flow, the photographs' row at
the foot, a cell holding that flow's images of that photograph and a waiting tile for each still to come, drawn at a
thumbnail's size and moved through by `h j k l` and the arrows, `j` `↓` on a grid's last row moving into the first row
of the grid below and `k` `↑` back, keeping the column, held at a shorter row's end. `↵` SHALL open the focused row in
the viewer over the drawer, which SHALL follow its list when it changes while open; `⇧H` SHALL close the drawer and
open the focused image's collection's hub, as *View in Hub* does. A click on the backdrop, `⌃;` and `Esc` SHALL close
it, `Esc` closing the viewer first.
A key's move to the first row SHALL scroll the drawer to its top, to the last row to its foot, and to any other row
only as far as the row needs, a grid's first row also bringing its collection's name into view.

```
any screen ──⌃; or ●──▶ the drawer, half the window ──↵──▶ the viewer over it
                         esc / ⌃; / the backdrop ◀──esc── closes one layer
```

A running render bills by the minute wherever the operator is, so it is the app's, not a collection's: it is glanced at,
not gone to. A session is the record the render wrote, so the drawer and the terminal agree; once it ends its images are
on the hub.
The session's head sits above the first row, Stop below the last, and each collection's name above its own first
row, so a move there shows them.

#### Scenario: the drawer holds the render
- **Key:** `ui:sessions:the-drawer-holds-the-render`
- **Layers:** e2e
- **WHEN** a render is confirmed, `↵` is pressed on its image, then `Esc` twice, then `⌃;`
- **THEN** the drawer shows the render over the hub, the viewer its image, then the drawer again, then the page alone
- **AND** `⌃;` opens the drawer again on the finished session's outcome

#### Scenario: the drawer keeps the last session
- **Key:** `ui:sessions:the-drawer-keeps-the-last-session`
- **Layers:** unit
- **WHEN** a running render ends, then another starts
- **THEN** the drawer shows the first's outcome until the second starts, then the second

#### Scenario: the viewer closes for a replacement session
- **Key:** `ui:sessions:the-viewer-closes-for-a-replacement-session`
- **Layers:** unit
- **WHEN** another terminal render starts while the finished session's photograph viewer is open
- **THEN** the viewer closes while the drawer waits for the replacement record
- **AND** the drawer shows the replacement session without an error

#### Scenario: a session's page reads its record
- **Key:** `ui:sessions:a-session-reads-its-record`
- **Layers:** unit
- **WHEN** a session is asked for by its id
- **THEN** its record's images, steps and outcome are served
- **AND** an id no record holds is refused, naming the id

#### Scenario: a terminal render stays live
- **Key:** `ui:sessions:a-terminal-render-stays-live`
- **Layers:** unit
- **WHEN** a terminal render runs across collections in reverse name order without an app job slot
- **THEN** its records read running and the global running-session read carries their id and complete traversal order
- **AND** after its process releases ownership without an outcome the record reads ended without an outcome

#### Scenario: the selected record keeps the newest response
- **Key:** `ui:sessions:the-selected-record-keeps-the-newest-response`
- **Layers:** unit
- **WHEN** an older record read answers after a newer read of the same session
- **THEN** the selected record keeps the newer outcome and images

#### Scenario: the viewer follows image identity
- **Key:** `ui:sessions:the-viewer-follows-image-identity`
- **Layers:** unit
- **WHEN** an open viewer's list shrinks, reorders, grows or becomes empty
- **THEN** it keeps the selected image by identity while present, otherwise a valid neighbour
- **AND** an empty list closes the viewer

#### Scenario: the session grid holds each flow over the originals
- **Key:** `ui:sessions:the-grid-holds-each-flow-over-the-originals`
- **Layers:** unit
- **WHEN** a record plans two images of one photograph in summon and one of another in conjure
- **THEN** the grid has a column per photograph, a row per flow over the photographs' row, and three waiting tiles
- **AND** a record without a plan places its landed images and no waiting tiles

#### Scenario: the session grid moves by photograph and by row
- **Key:** `ui:sessions:the-grid-moves-by-photograph-and-row`
- **Layers:** unit
- **WHEN** `l` and then `j` are pressed on the grid's first render
- **THEN** `l` moves to the next photograph's column and `j` to the row below, held at the photographs' row

#### Scenario: the grids stack by collection
- **Key:** `ui:sessions:the-grids-stack-by-collection`
- **Layers:** unit
- **WHEN** `j` is pressed on the first grid's last row, then `k`
- **THEN** the focus moves into the second grid's first row, in the same column, then back

#### Scenario: one progress for the Render bar and the drawer
- **Key:** `ui:sessions:one-progress-for-the-bar-and-the-drawer`
- **Layers:** unit
- **WHEN** a session has rendered three of four images
- **THEN** the Render bar and the drawer's bar are each three quarters full
- **AND** with no plan the bar slides, sized by nothing

#### Scenario: the drawer fits its widest grid
- **Key:** `ui:sessions:the-drawer-fits-its-widest-grid`
- **Layers:** e2e
- **WHEN** the drawer holds a session whose grid is wider than half the window
- **THEN** the drawer is as wide as that grid, short of the window by 100 px at most

#### Scenario: a key's move to an edge row shows the drawer's head
- **Key:** `ui:sessions:an-edge-row-shows-the-head`
- **Layers:** e2e
- **WHEN** in a window holding the head and the first row, not the foot, `j` moves to the last row, then `k` back
- **THEN** the timer is out of view on the last row
- **AND** View in Hub is in view there
- **AND** the timer is in view again on the first

### Requirement: Each command has one key, declared once, and none fires while typing

The system SHALL declare each keyboard command once, with its key and its label, on the screen or overlay that offers
it, and SHALL draw every key hint and the key list from those declarations, the list opening on `⌃/` on every screen
and on the app bar's `?` button; no screen SHALL carry a key bar. It SHALL match a key by the physical key, whatever
the keyboard layout, and SHALL treat Mod as `⌘` on macOS and `Ctrl` elsewhere. An open overlay SHALL take every key
before the screen beneath it, and the screen before the keys offered everywhere. While focus is in a text field, no
command SHALL fire but `Esc`, `Mod+↵`, `Mod+Z`, `⇧Mod+Z`, `Mod+K`, `⌃/` and `⌃;`, Review's `⌃P`, and on macOS Review's
`⌃H` and `⌃L`, which move between its panes, and `⌃J` and `⌃K`, which move between its fields as `↓` and `↑` do, and
in ④'s seed slots `j` `k` `↓` `↑`, which move between the slots; the field SHALL keep its own editing keys. On a grid,
a move between rows SHALL keep the column it is in, held at a shorter row's end. On the hub, in the session drawer and
where a video plays, a focused button or link SHALL keep `↵` and `Space`. An `Esc` that ends an input method's
composition SHALL be the input method's, closing nothing. `Esc` SHALL close an open suggestion list first, then leave
the field, then close the top overlay, then go back on the screen, and SHALL never close a billing alert. On macOS
Review's panes SHALL move by `⌃H` and `⌃L` alone, from a field or not, and `h` `l` and `←` `→` SHALL move within a
pane; elsewhere `h` `l` and `←` `→` SHALL move between the panes. A plain letter SHALL move the focus, and a command
SHALL take `⇧` and a letter, but for `⌫` on a chosen file, which removes it before anything is committed, and `⌫` on a
video dialog's tile, which takes the video out of that session alone, and `⇧⌫` on a large view, which asks before it
deletes the render or the video shown. No key SHALL spend money but the `Mod+↵` of the Render dialog and of the video
dialog, each confirming the price it quotes.

A key typed into a field is text, never a command; a list drawn from the declarations cannot disagree with the keys.
Option is the window manager's on Linux and types characters on macOS, and a layout moves letters but not keys.
On Linux `Ctrl+J` is the browser's and `Ctrl+K` is `Mod+K`, so the field moves are macOS's alone. A shifted letter is
not pressed in passing, so it guards what writes.

```
keydown ─▶ in a text field? ─ yes ─▶ Esc · Mod+↵ · Mod+Z · ⇧Mod+Z · Mod+K · ⌃/ · ⌃;, Review's ⌃P,
               │                     on macOS Review's ⌃H ⌃L ⌃J ⌃K, else the field's own
               │ no
               ▼
           top overlay ─▶ screen ─▶ everywhere        the first that declares the key runs
```

#### Scenario: a key is matched by the physical key
- **Key:** `ui:keys:a-key-is-matched-by-the-physical-key`
- **Layers:** unit
- **WHEN** `⇧H` is pressed on a Cyrillic layout
- **THEN** the command declared for `⇧H` runs

#### Scenario: Mod is Command or Control
- **Key:** `ui:keys:mod-is-command-or-control`
- **Layers:** unit
- **WHEN** a command declared for `Mod+K` is offered
- **THEN** `⌘K` and `Ctrl+K` each run it

#### Scenario: no command fires in a text field
- **Key:** `ui:keys:no-command-fires-in-a-text-field`
- **Layers:** unit
- **WHEN** a declared letter is pressed with focus in a text field
- **THEN** no command runs
- **AND** `Esc`, `Mod+↵`, `Mod+Z` and `Mod+K` still do

#### Scenario: a command waits until the field is left
- **Key:** `ui:keys:a-command-waits-until-the-field-is-left`
- **Layers:** e2e
- **WHEN** `⇧H` is typed into a tag field, then `Esc` and `⇧H` are pressed
- **THEN** the field holds the typed text and Review stays open
- **AND** the second `⇧H` opens the hub

#### Scenario: a focused control keeps Enter and Space
- **Key:** `ui:keys:a-focused-control-keeps-enter-and-space`
- **Layers:** unit
- **WHEN** `↵` or `Space` is pressed on the hub or in the session drawer with focus on a button or a link
- **THEN** the control answers it and the cell's command does not run

#### Scenario: an overlay takes the keys first
- **Key:** `ui:keys:an-overlay-takes-the-keys-first`
- **Layers:** unit
- **WHEN** an overlay and the screen beneath it both declare a key
- **THEN** only the overlay's command runs

#### Scenario: a screen takes the keys before everywhere
- **Key:** `ui:keys:a-screen-takes-the-keys-before-everywhere`
- **Layers:** unit
- **WHEN** a screen and the keys offered everywhere both declare a key
- **THEN** only the screen's command runs

#### Scenario: Esc closes the nearest thing first
- **Key:** `ui:keys:esc-closes-the-nearest-thing-first`
- **Layers:** unit
- **WHEN** `Esc` is pressed with a suggestion list open in a field inside an overlay
- **THEN** the list closes, and the next `Esc` leaves the field, and the next closes the overlay

#### Scenario: the key list and the hints come from the declarations
- **Key:** `ui:keys:hints-come-from-the-declarations`
- **Layers:** unit
- **WHEN** a screen declares its commands
- **THEN** its button hints and the key list name each command's key and label
- **AND** no key bar is drawn

#### Scenario: Review moves between its panes
- **Key:** `ui:keys:review-moves-between-its-panes`
- **Layers:** unit
- **WHEN** on macOS `⌃L` is pressed from the rail three times, then `l` once
- **THEN** focus moves through the source pane and the sheet to ④
- **AND** `l` moves within ④, and no pane changes

#### Scenario: a row move keeps the column
- **Key:** `ui:keys:a-row-move-keeps-the-column`
- **Layers:** unit
- **WHEN** `j` is pressed on the cell modal's third image of a row whose next row holds two
- **THEN** the focus moves to that row's second image

#### Scenario: an Esc that ends a composition closes nothing
- **Key:** `ui:keys:an-esc-ending-a-composition-closes-nothing`
- **Layers:** unit
- **WHEN** `Esc` ends an input method's composition in a field inside an overlay
- **THEN** the field keeps the focus and the overlay stays open

#### Scenario: Review's panes move from a field on macOS
- **Key:** `ui:keys:review-panes-move-from-a-field-on-macos`
- **Layers:** unit
- **WHEN** `⌃L` is pressed with focus in a tag field, on macOS and then on Linux
- **THEN** on macOS the next pane takes the focus, and on Linux nothing moves

#### Scenario: the key list opens from a field
- **Key:** `ui:keys:the-key-list-opens-from-a-field`
- **Layers:** unit
- **WHEN** `?` and then `⌃/` are pressed with focus in a text field
- **THEN** `?` is typed into the field and `⌃/` opens the key list

#### Scenario: Review's fields move from a field on macOS
- **Key:** `ui:keys:review-fields-move-from-a-field-on-macos`
- **Layers:** unit
- **WHEN** Review's commands are declared on macOS and then on Linux
- **THEN** on macOS `⌃J` and `⌃K` move to the next and the previous field from a text field
- **AND** on Linux neither is declared

#### Scenario: a letter typed in a tag field is text
- **Key:** `ui:keys:a-letter-typed-in-a-tag-field-is-text`
- **Layers:** e2e
- **WHEN** `h`, `j`, `k` and `l` are typed into a tag field on Review
- **THEN** the field holds them and no pane moves
- **AND** `Esc` closes a suggestion list first, then leaves the field

#### Scenario: the pane keys move the focus in a browser
- **Key:** `ui:keys:the-pane-keys-move-the-focus-in-a-browser`
- **Layers:** e2e
- **WHEN** the pane key — `⌃L` on macOS, `l` outside a field elsewhere — is pressed from the rail three times
- **THEN** the focus moves to the source pane, the sheet and ④
- **AND** the key for the other way returns it to the sheet
