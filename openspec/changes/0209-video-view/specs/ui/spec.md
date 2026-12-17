## ADDED Requirements

### Requirement: A made video's clip is served, whole and by byte range

The system SHALL serve a made video's clip at `…/<seed>/videos/<n>/clip` as `video/mp4`, answering a byte range with
that range alone, and SHALL ask the browser to check the clip again before it reuses it. It SHALL refuse the clip of a
video that is not made, and of one whose clip is gone.

A browser seeks and loops a clip by ranges, and Safari plays nothing without them. A freed number goes to the next
video, so a copy kept at its address could be another video's clip.

#### Scenario: the clip is served whole and by range
- **Key:** `ui:video:the-clip-is-served-by-range`
- **Layers:** unit
- **WHEN** a made video's clip is asked for whole, then by a byte range
- **THEN** the whole clip answers as `video/mp4`, and the range answers its bytes alone
- **AND** each answer asks the browser to check again

#### Scenario: a video with no clip to play is refused
- **Key:** `ui:video:a-clip-of-no-made-video-is-refused`
- **Layers:** unit
- **WHEN** the clip of a queued video, of a failed one and of a made one whose clip is gone is asked for
- **THEN** each is refused, saying why

### Requirement: A made video's view plays it

The system SHALL show on a made video's view a player of its clip in place of the still it was made from, the still
standing as its poster, muted, looped and playing as the view opens, with a chip on it reading `playing` or `paused`.
`space`, the chip and a click on the player SHALL pause it and play it again, a focused button or link keeping
`space`. Under the browser's *reduce motion* the view SHALL open paused on the still.

A video is judged by watching it, and its loop by watching it come round. Motion a person asked their system to reduce
starts only when they ask for it.

#### Scenario: a made video plays as its view opens
- **Key:** `ui:videos:a-made-video-plays`
- **Layers:** e2e
- **WHEN** a made video's view is opened
- **THEN** a player holds its clip as source and the still as poster, muted and looped
- **AND** the chip reads `playing`

#### Scenario: space pauses and plays
- **Key:** `ui:videos:space-pauses-and-plays`
- **Layers:** e2e
- **WHEN** `space` is pressed on a made video's view, then again
- **THEN** the chip reads `paused`, then `playing`

#### Scenario: reduced motion opens paused
- **Key:** `ui:videos:reduced-motion-opens-paused`
- **Layers:** e2e
- **WHEN** a made video's view is opened under the browser's *reduce motion*
- **THEN** the player does not start by itself, and the chip reads `paused`

### Requirement: A made video whose clip is gone reads missing

The system SHALL list and show as `missing` a video recorded made whose clip is gone, its view showing the still, no
player, and the command that deletes it. The record SHALL stay as it is.

The record still says made, so without the word a row would offer a clip that cannot play.

#### Scenario: a gone clip reads missing
- **Key:** `ui:videos:a-gone-clip-reads-missing`
- **Layers:** unit
- **WHEN** a made video's clip is deleted by hand, then its render and the video are read
- **THEN** its row and its view read `missing`, the view naming the `discard` that deletes it
- **AND** its record is unchanged

### Requirement: A made, failed or missing video is deleted from its view after asking

The system SHALL offer *Delete* on the view of a made, failed or missing video, on `⇧⌫`, opening *Delete this video?*
over the video's number and motion, *No* first and focused. *Yes* SHALL delete the video by `isekai discard` and open
the large view of the image it was made from, and the verb's refusal SHALL stand in the dialog. It SHALL delete only
while the video's number holds the image, prompt and seed the view showed, and never a queued video, which *Take back*
takes.

A made clip was paid for, so it goes only after a question. The CLI's `discard` keeps its own refusals beside a
running session.

#### Scenario: Delete is offered on a finished video
- **Key:** `ui:delete-video:offered-on-a-finished-video`
- **Layers:** unit
- **WHEN** the views of a queued, a made, a failed and a missing video are opened
- **THEN** each but the queued one offers *Delete*

#### Scenario: the dialog names the video
- **Key:** `ui:delete-video:the-dialog-names-the-video`
- **Layers:** unit
- **WHEN** `⇧⌫` is pressed on the view of video 2, of the motion breathing
- **THEN** *Delete this video?* names `video 2 · breathing`

#### Scenario: Yes discards the video
- **Key:** `ui:delete-video:yes-discards-the-video`
- **Layers:** unit
- **WHEN** a made video is deleted from its view
- **THEN** its record and clip are gone, and its render stays

#### Scenario: a queued or changed video is refused
- **Key:** `ui:delete-video:a-queued-or-changed-video-is-refused`
- **Layers:** unit
- **WHEN** a queued video is deleted, and one whose number now holds another video than the view showed
- **THEN** each is refused, and every file stays

### Requirement: A failed video's view says why and queues it again

The system SHALL show on a failed video's view its reason and *Queue again*, which SHALL queue it again by
`isekai video --again` under its number, prompt and seed, and SHALL then show it queued, a refusal standing on the view.
It SHALL queue it again only while its number holds the image, prompt and seed the view showed.

Queueing is free, so it takes no question.

#### Scenario: Queue again queues the failed video
- **Key:** `ui:videos:queue-again-queues-the-video`
- **Layers:** unit
- **WHEN** a failed video is queued again from its view
- **THEN** its record reads queued under its number, prompt and seed, its reason gone

#### Scenario: Queue again is refused for another video
- **Key:** `ui:videos:queue-again-is-refused`
- **Layers:** unit
- **WHEN** a video that is not failed is queued again, and one whose number now holds another video
- **THEN** each is refused, and every record is unchanged

#### Scenario: Queue again is on a failed video's view alone
- **Key:** `ui:videos:queue-again-is-offered-on-a-failed-video`
- **Layers:** unit
- **WHEN** the views of a queued, a made, a failed and a missing video are opened
- **THEN** only the failed one offers *Queue again*

### Requirement: Make another opens the make-a-video screen filled from a video

The system SHALL offer *Make another*, on `⇧V`, on the view of a made, failed or missing video, opening the
make-a-video screen of the image it was made from with its motion chosen and a fresh seed. Where the video's prompt was
edited, or its motion is not offered, its prompt SHALL stand as the chosen motion's edit; else the composed prompt
SHALL show. *Back* and `Esc` there SHALL return to the video's view.

A video that is nearly right is remade by changing one thing, so the screen opens holding what made it.

#### Scenario: the screen is filled from the video
- **Key:** `ui:make-video:make-another-is-filled-from-the-video`
- **Layers:** unit
- **WHEN** *Make another* is chosen on a video whose prompt was edited
- **THEN** its motion is chosen, its prompt shows as that motion's edit, and the seed is the offer's

#### Scenario: an unedited video shows the composed prompt
- **Key:** `ui:make-video:an-unedited-video-shows-the-composed-prompt`
- **Layers:** unit
- **WHEN** *Make another* is chosen on a video whose prompt was not edited
- **THEN** its motion is chosen with the composed prompt, and nothing reads as edited

#### Scenario: Back returns to the video
- **Key:** `ui:make-video:make-another-goes-back-to-the-video`
- **Layers:** unit
- **WHEN** `Esc` is pressed on a screen opened by *Make another*
- **THEN** the video's view opens

### Requirement: Compare sets a video beside an image or a video, played together

The system SHALL hold in Compare's pick, after each image, a tile per video of its seed that has a clip, captioned
`v<n> · video <k>`, and SHALL offer `⇧C` on a made video's view too, that video marked and the focus on the video of its
seed before it, else its image. A video SHALL be named with its number, in the pick's head as over its side, and its
side SHALL play its clip, muted. Two videos
SHALL start once both can play and start again together once both have ended, and one beside an image SHALL loop.
`space` SHALL pause every video, or play them all when none plays, and under *reduce motion* they SHALL stand paused.
A video whose clip fails to load SHALL be left out, the other playing as if alone in the pair.
`h` `l` on a large view SHALL still step through images alone.

Every video is the same length, so two started together stay together.

#### Scenario: the pick holds each made video
- **Key:** `ui:compare:the-pick-holds-each-made-video`
- **Layers:** unit
- **WHEN** an image's seed has a made video, a queued one and a made one whose clip is gone
- **THEN** the pick holds the made video's tile after the image, and no other video's

#### Scenario: a video's pick starts on the video before it
- **Key:** `ui:compare:a-videos-pick-starts-on-the-video-before-it`
- **Layers:** unit
- **WHEN** `⇧C` is pressed on the view of a seed's second made video, then on its first's
- **THEN** the focus opens on the first video, then on the image

#### Scenario: a video is served as a side
- **Key:** `ui:compare:a-video-is-served-as-a-side`
- **Layers:** unit
- **WHEN** an image is compared with its own video, and a video with itself and with a queued one
- **THEN** the first pair is served, the video's side naming its number
- **AND** the others are refused

#### Scenario: two videos start and loop together
- **Key:** `ui:compare:two-videos-start-and-loop-together`
- **Layers:** unit
- **WHEN** both videos of a pair can play, and later one ends before the other
- **THEN** both start at once, and both start again only once both have ended

#### Scenario: space pauses both
- **Key:** `ui:compare:space-pauses-both`
- **Layers:** unit
- **WHEN** `space` is pressed with two videos playing, then again
- **THEN** both pause, then both play

#### Scenario: back opens the view compare started from
- **Key:** `ui:compare:back-opens-the-view-it-started-from`
- **Layers:** unit
- **WHEN** `Esc` is pressed on a compare started from a video's view
- **THEN** that video's view opens

## MODIFIED Requirements

### Requirement: A version says what it was, and Compare sets an image beside any image of its source

The system SHALL head each image's large view with its approval version, the version it came from, read from its
producer, naming it a revision when its fields differ from that version's and a re-roll when only its count or seeds
do, and the approval's time, count and seeds. `⇧C` on a large view SHALL open a pick of its source's images: the
photograph's row on top, then a row per flow holding images of the source, each row its images oldest to newest, each
captioned by its version and followed by its seed's videos, the image compare started from marked, the pick's head
naming the focused image's flow, version and seed on two lines, `Compare <the image started from>` and
`with <the focused image>`, each cut at its end; the pick SHALL be as wide as its longest row, its images 20 px apart,
at least 480 px and at most the window less 96 px, a longer row scrolling inside it, whatever is focused; from an image
the focus SHALL start on the newest older version of its seed, else the image before it, else the photograph;
`h j k l` and the arrows SHALL move it, keeping the column, held at a shorter row's end, `↵` SHALL compare the image
picked and `Esc` close the pick. Compare SHALL set the image picked on the left and the image compare started from on
the right, at equal size, each headed by its flow, version and seed, a video's with its number, and nothing else: the
pair as tall as the window less the app bar and the heads, centred. The large view SHALL offer no *Side by side*.

```
large view · summon v2 · seed 9423  ⇧C ─▶  photo                  [▣]
                                           summon-anime-wai       [v1][v2·][v3]
                                           summon-flat-anime-wai  [v1]
                                       ↵ ─▶ Compare: the image picked │ summon v2 · seed 9423
```

The origin is already on disk, so nothing new records it. A pick reads as a choice when every choice is in view; one
source's images are every comparison the operator makes for one person. The eye returns to where it came from, on the
right. The images are what is compared, so they take the room.

#### Scenario: a version is named a revision or a re-roll
- **Key:** `ui:compare:a-version-is-named-by-what-changed`
- **Layers:** unit
- **WHEN** one version changes a field of the version it came from and another changes only its seeds
- **THEN** the first's large view is headed a revision and the second's a re-roll

#### Scenario: Compare pairs a seed with its newest older version
- **Key:** `ui:compare:a-seed-pairs-with-its-newest-older-version`
- **Layers:** unit
- **WHEN** a seed is rendered under versions one, two and three
- **THEN** version three's pick opens focused on version two

#### Scenario: Compare shows the pair and the changed fields
- **Key:** `ui:compare:compare-shows-the-pair-and-the-change`
- **Layers:** e2e
- **WHEN** `⇧C` is pressed on a revised image, then `↵`
- **THEN** the older version is on the left and the revised image on the right, each under its head alone
- **AND** a pick of another flow's image compares it, saying the seeds differ

#### Scenario: the photograph's pick sets it beside the image
- **Key:** `ui:compare:side-by-side-sets-the-image-beside-its-photograph`
- **Layers:** e2e
- **WHEN** `⇧C` is pressed on an image's large view, then `k` to the photograph's row and `↵`
- **THEN** the photograph is on the left and the image on the right, at equal height, with no fields

#### Scenario: Compare takes any two images of a source
- **Key:** `ui:compare:any-two-images-of-a-cell`
- **Layers:** unit
- **WHEN** Compare is asked for a summon image of v4 against a flat summon image of v1 with another seed
- **THEN** it serves both images' heads, and no changed field
- **AND** the image picked is on the left, the image compare started from on the right

#### Scenario: the pick moves by row and column
- **Key:** `ui:compare:the-pick-moves-by-row-and-column`
- **Layers:** unit
- **WHEN** `j` is pressed on the photograph's row, then `l` twice, then `j` onto a shorter row
- **THEN** the focus moves to the first flow's first image, then its third, then the shorter row's last

#### Scenario: the pick names the focused tile
- **Key:** `ui:compare:the-pick-names-the-focused-tile`
- **Layers:** unit
- **WHEN** the focus moves to the second of two seeds of one version
- **THEN** its caption reads the version alone, and the pick's head names its flow, version and seed

#### Scenario: the pick holds its width
- **Key:** `ui:compare:the-pick-holds-its-width`
- **Layers:** e2e
- **WHEN** the focus moves in the pick from an image to the photograph
- **THEN** the pick's width does not change

### Requirement: The large view deletes its render after asking, and the Hub opens on its cell

The system SHALL offer *Delete* on a render's large view, on `⇧⌫`, after *Compare with…*, opening a modal dialog,
*Delete this render?*, naming under it each bake and video that goes with the render, and no name where there
is none, whose *No* comes first and holds the focus; `h` `l` and `←` `→` SHALL move between *No* and
*Yes*, `↵` SHALL press the focused one, and `Esc` SHALL answer *No*. *Yes* SHALL delete the render's own thumbnails from
the library's cache, discard the render through the render stage — its approval going with its last render, and a flow
left with no approval keeping only its assignment — and open the Hub focused on the render's cell, from whichever screen
opened the view. The server SHALL refuse the delete while a render session runs for the collection, deleting nothing,
and the dialog SHALL show the refusal.

A failed render is deleted where it is seen. *No* first makes a stray `↵` harmless, and a write beside a running session
is refused, as *Cancel approve* is. The cell is where the delete shows: one image fewer, an older approval's images once
the newest's last image goes, or *tagged* once the flow's last approval goes, with nothing to review. A thumbnail is
told from another collection's of the same photograph and seed by its image's digest, so only the render's own goes.

```
large view ──⇧⌫──▶ Delete this render?  [No] [Yes]
                     │ Esc · No              │ Yes
                     ▼                       ▼
                 large view           thumbnails ─▶ discard ─▶ its approval, if emptied ─▶ the Hub on the cell
```

#### Scenario: the dialog opens on No
- **Key:** `ui:delete-render:the-dialog-opens-on-no`
- **Layers:** e2e
- **WHEN** `⇧⌫` is pressed on a large view, then `l`, `h` and `Esc`
- **THEN** *Delete this render?* opens with *No* focused, `l` focusing *Yes* and `h` *No*
- **AND** `Esc` closes it, the image still shown

#### Scenario: Yes deletes the render and opens the Hub on its cell
- **Key:** `ui:delete-render:yes-opens-the-hub-on-the-cell`
- **Layers:** e2e
- **WHEN** `⇧⌫`, `l` and `↵` are pressed on the large view of a cell's only image, opened at its address
- **THEN** the Hub opens focused on that cell, reading *tagged*
- **AND** the image, its approval's prompt and the flow's sheet are gone from the run

#### Scenario: the Hub opens without the deleted render
- **Key:** `ui:delete-render:the-hub-opens-without-the-deleted-render`
- **Layers:** e2e
- **WHEN** `⇧⌫`, `l` and `↵` are pressed on the large view of a cell's only image
- **THEN** the Hub is read again before it opens, and no thumbnail of the deleted render is asked for

#### Scenario: the route deletes the render and its thumbnail
- **Key:** `ui:delete-render:the-route-deletes-the-render-and-its-thumbnail`
- **Layers:** unit
- **WHEN** a render whose thumbnail is cached is deleted at its address
- **THEN** its image, its record and its thumbnail are gone
- **AND** the other render and its thumbnail stay, and so does another collection's thumbnail of the same photograph
  and seed

#### Scenario: the delete is refused while a render runs
- **Key:** `ui:delete-render:refused-while-a-render-runs`
- **Layers:** unit
- **WHEN** a render is deleted while a render session runs for its collection
- **THEN** the delete is refused, saying a render session is running
- **AND** no file is deleted

#### Scenario: the delete is refused while a session of another process renders
- **Key:** `ui:delete-render:refused-while-another-process-renders`
- **Layers:** unit
- **WHEN** a render is deleted while a render session of another process holds its collection, and the app's render
  slot is empty
- **THEN** the delete is refused, saying a render session is running
- **AND** no file is deleted, and a session held in another collection refuses nothing

#### Scenario: a reload that lands after leaving moves nothing
- **Key:** `ui:delete-render:a-reload-that-lands-after-leaving-moves-nothing`
- **Layers:** unit
- **WHEN** a render is deleted, the operator leaves the large view, and the Hub's read that followed the deletion ends
- **THEN** the Hub is not opened, whether that read was answered or refused
- **AND** a read that ends while the view stays opens the Hub on the render's cell

#### Scenario: a dismissed dialog still opens the Hub
- **Key:** `ui:delete-render:a-dismissed-dialog-still-opens-the-hub`
- **Layers:** unit
- **WHEN** *Yes* is pressed, the dialog is dismissed before the deletion answers, and the deletion succeeds
- **THEN** the Hub is read again and opens on the render's cell
- **AND** a deletion that is refused opens nothing

#### Scenario: the dialog names the bakes and videos
- **Key:** `ui:delete-render:the-dialog-names-bakes-and-videos`
- **Layers:** unit
- **WHEN** *Delete this render?* opens on a render with a bake and two videos, and on one with neither
- **THEN** the first names `edit 1`, `video 1` and `video 2`, and the second names nothing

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
SHALL take `⇧` and a letter, but for `⌫` on a chosen file, which removes it before anything is committed, and `⇧⌫` on a
large view, which asks before it deletes the render or the video shown. No key SHALL spend money but the Render
dialog's `Mod+↵`, which confirms the price it quotes.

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

### Requirement: The app queues and takes back a video through the CLI's child

The system SHALL serve an image's offer, which is each motion's composed prompt, the size, the frame rate, the frame
count and a fresh seed, writing nothing. It SHALL queue a video by running `isekai video` and take one back by running
`isekai discard`, each as a child of the server, answering the verb's refusal in its own words. It SHALL take back
only a queued video with no paid clip waiting, and only while its number holds the image, prompt and seed the view
showed: a freed number goes to the next video.

The CLI is the one path
([D4](../../../docs/decisions.md#d4--the-ui-runs-stages-only-as-the-clis-children)), so a video queued from the page is
the video the terminal queues, with the same refusals. A queued video costs nothing to take back, so it takes no
question; a paid clip is money, so it goes only after one.

#### Scenario: the offer is served
- **Key:** `ui:video:the-offer-is-served`
- **Layers:** unit
- **WHEN** the offer is asked for a render and for a baked edit
- **THEN** each answers its motions' prompts, size, frame rate, frame count and a seed
- **AND** no file is written

#### Scenario: Queue runs the verb
- **Key:** `ui:video:queue-runs-the-verb`
- **Layers:** unit
- **WHEN** a video is queued through the app
- **THEN** `isekai video` writes the record holding what was sent, and the answer names its number

#### Scenario: a refusal is the verb's
- **Key:** `ui:video:a-refusal-is-the-verbs`
- **Layers:** unit
- **WHEN** the same image, prompt and seed are queued again
- **THEN** the request is refused in the verb's words, and no second record is written

#### Scenario: Take back deletes a queued video
- **Key:** `ui:video:take-back-deletes-a-queued-video`
- **Layers:** unit
- **WHEN** a queued video is taken back
- **THEN** its record is gone, and its render stays

#### Scenario: Take back refuses a made or paid video
- **Key:** `ui:video:take-back-refuses-a-made-or-paid-video`
- **Layers:** unit
- **WHEN** a made video, a failed one, and a queued one with a raw clip are taken back
- **THEN** each is refused, naming what to run instead, and every file stays

### Requirement: A render's large view lists its videos, and a queued video has a view of its own

The system SHALL show in a render's chain each video of its seed by its number, one level in from the image it was made
from, with its motion and state, and SHALL show the chain when the render has a bake or a video. Each video's row but a
damaged one SHALL open its view at `…/<seed>/video/<n>`, showing the still, motion, prompt, marked where it was edited,
seed, size, state and time, and none of the render's writes; a queued one's SHALL offer *Take back*. A video whose
record cannot be read SHALL be listed damaged, naming its file, and open no view. On the large view `j` and `k` SHALL
walk the chain's rows that have a view, held at its ends.

A video is made from one image, so it is listed under it, and its own view is where it is watched, queued again or
deleted.

#### Scenario: the render's detail lists its videos
- **Key:** `ui:videos:the-detail-lists-the-videos`
- **Layers:** unit
- **WHEN** a render has a video of its own and one of its bake's
- **THEN** its detail lists each by number with its state, motion and the bake's number or none

#### Scenario: a damaged record marks its row
- **Key:** `ui:videos:a-damaged-record-marks-its-row`
- **Layers:** unit
- **WHEN** one video's record is not valid JSON
- **THEN** it is listed damaged, naming its file, and the other videos are listed whole

#### Scenario: the chain nests each video under its image
- **Key:** `ui:videos:the-chain-nests-each-video`
- **Layers:** unit
- **WHEN** a render holds a video of its own, a bake and a video of that bake
- **THEN** the render's video stands one level in from the render, and the bake's one level in from the bake

#### Scenario: j and k walk the chain's views
- **Key:** `ui:videos:j-and-k-walk-the-views`
- **Layers:** unit
- **WHEN** `j` and `k` are pressed on a chain holding a baked bake, a queued bake, a queued video, a made one and a
  damaged one
- **THEN** they step through the render, the baked bake and each video but the damaged one, held at the ends

#### Scenario: a video's view offers no writes
- **Key:** `ui:videos:a-videos-view-offers-no-writes`
- **Layers:** unit
- **WHEN** the large view is opened on a video's address
- **THEN** it offers no *Draft from this*, *Place a tattoo* or delete of the render
- **AND** *Compare with…* is offered on a made video alone

#### Scenario: a queued video's view shows its record
- **Key:** `ui:videos:a-queued-video-shows-its-record`
- **Layers:** unit
- **WHEN** a queued video is read
- **THEN** its motion, prompt, seed, size, source and state are answered
