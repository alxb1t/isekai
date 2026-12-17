## MODIFIED Requirements

### Requirement: A video of an image is made on a screen of its own

The system SHALL offer *Make a video* and `⇧V` on the large view of a render, of a baked bake and of a queued video,
opening a screen of its own address that shows the still, the recipes' motions in a *loop* and a *one-way* group, the
chosen motion's composed prompt, a seed, a seconds field with *−* and *+* beside it on `-` and `=`, the video's size,
frame rate, frame count and length, and *Queue* on `Mod+↵`. The seconds SHALL hold the offer's bounds, a loop motion
SHALL cap them at a loop's most, and choosing a loop motion SHALL clamp them to it. A prompt the operator edits SHALL be
kept for its motion while the screen stays and SHALL be restorable to the composed one, and leaving with an edit held
SHALL ask first. *Queue* SHALL send what the screen shows and then open the queued video's view, and a refusal SHALL
stand on the screen with nothing lost.

Queueing is free, so the screen is where a person looks and words a clip, and a later session spends the money. The
bounds are the offer's, so the screen holds no copy of them to drift from the verb's. An edited prompt is work, so
neither a change of motion nor a stray key loses it.

```
  416×608 · 32 fps · 320 frames · 10 s          seconds  [ − ] 10 [ + ]     − and + on - and =
```

#### Scenario: Make a video is offered on an image with a file
- **Key:** `ui:make-video:offered-on-an-image-with-a-file`
- **Layers:** unit
- **WHEN** the large view is opened on a render, a baked bake, a queued bake and a queued video
- **THEN** each but the queued bake offers *Make a video*

#### Scenario: the motions are grouped
- **Key:** `ui:make-video:the-motions-are-grouped`
- **Layers:** unit
- **WHEN** the screen's offer holds loop motions and one-way motions
- **THEN** the loop's stand under *loop* and the others under *one-way*
- **AND** `j` and `k` walk from one group into the other

#### Scenario: each motion keeps its own edit
- **Key:** `ui:make-video:each-motion-keeps-its-edit`
- **Layers:** unit
- **WHEN** a motion's prompt is edited, another motion is chosen, then the first again
- **THEN** the first shows the edit and the other its composed prompt

#### Scenario: the composed prompt comes back
- **Key:** `ui:make-video:the-composed-prompt-comes-back`
- **Layers:** unit
- **WHEN** *Use the composed prompt* is chosen on an edited motion
- **THEN** its prompt reads as composed, and is no edit

#### Scenario: the seconds step within the bounds
- **Key:** `ui:make-video:the-seconds-step-within-the-bounds`
- **Layers:** unit
- **WHEN** `=` is pressed at the offer's most, then `-` at its least
- **THEN** the seconds stay at the most, then at the least, and each press between moves them by one

#### Scenario: a loop motion caps the seconds
- **Key:** `ui:make-video:a-loop-motion-caps-the-seconds`
- **Layers:** unit
- **WHEN** a one-way motion is chosen at 10 s, then a loop motion
- **THEN** the seconds read a loop's most, and `=` does not raise them

#### Scenario: the shape line follows the seconds
- **Key:** `ui:make-video:the-shape-line-follows-the-seconds`
- **Layers:** unit
- **WHEN** the seconds read 10 on a 416×608 offer at 32 fps
- **THEN** the line reads `416×608 · 32 fps · 320 frames · 10 s`

#### Scenario: Queue sends what the screen shows
- **Key:** `ui:make-video:queue-sends-what-shows`
- **Layers:** unit
- **WHEN** *Queue* is chosen on a bake's screen with an edited prompt
- **THEN** the request holds the motion, that prompt, the edited mark, the seed, the seconds and the bake's number

#### Scenario: leaving with an edit asks
- **Key:** `ui:make-video:leaving-with-an-edit-asks`
- **Layers:** unit
- **WHEN** the screen is left while a prompt is edited
- **THEN** it asks, *Stay* holding the screen and *Leave* leaving it
- **AND** with no edit held it is left at once

### Requirement: The app queues and takes back a video through the CLI's child

The system SHALL serve an image's offer, which is each motion's composed prompt and recipe, the size, the frame rate,
the default seconds with their least, most and a loop's most, and a fresh seed, writing nothing. It SHALL queue a video
by running `isekai video` with the seconds sent and take one back by running `isekai discard`, each as a child of the
server, answering the verb's refusal in its own words. It SHALL take back only a queued video with no paid clip waiting,
and only while its number holds the image, prompt and seed the view showed: a freed number goes to the next video.

The CLI is the one path
([D4](../../../docs/decisions.md#d4--the-ui-runs-stages-only-as-the-clis-children)), so a video queued from the page is
the video the terminal queues, with the same refusals. A queued video costs nothing to take back, so it takes no
question; a paid clip is money, so it goes only after one.

#### Scenario: the offer is served
- **Key:** `ui:video:the-offer-is-served`
- **Layers:** unit
- **WHEN** the offer is asked for a render and for a baked edit
- **THEN** each answers its motions' prompts and recipes, size, frame rate, seconds with their bounds and a seed
- **AND** no file is written

#### Scenario: Queue runs the verb
- **Key:** `ui:video:queue-runs-the-verb`
- **Layers:** unit
- **WHEN** a video is queued through the app
- **THEN** `isekai video` writes the record holding what was sent, seconds included, and the answer names its number

#### Scenario: a refusal is the verb's
- **Key:** `ui:video:a-refusal-is-the-verbs`
- **Layers:** unit
- **WHEN** the same image, prompt and seed are queued again, or seconds the verb refuses are sent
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

### Requirement: A video session opens in the drawer

The system SHALL draw the video slot's session in the session drawer: its time against its limit, the videos made of
those asked, the steps volume up, pod boot, models, videos, teardown and volume down, and a grid per collection with a
tile per video in the order made, waiting, running, made or failed with the CLI's words. A tile of a chain SHALL read
`running 2/2` while the child reports its second of two segments, and a tile of one pass SHALL name none. `h` `l` SHALL
move among tiles, `j` `k` among collections and `↵` open a made video's player, and confirming a session SHALL open it.
It SHALL offer Stop while it runs; ended, it SHALL say when and how many of how many, after a stop mark the rest queued
again, and say `Nothing is billing.` only when teardown and volume down are confirmed and no pod or volume is recorded.
When a render and a video session both run, `⇧G` and `⇧V` SHALL switch between them.

The slot holds what is still to come, which no record does, and it keeps the ended session until another video session
starts or the server stops. A chain runs for minutes a segment, so its tile says how far it has come.

#### Scenario: the steps and tiles follow the job
- **Key:** `ui:video-drawer:the-steps-and-tiles-follow-the-job`
- **Layers:** unit
- **WHEN** the pod is ready, the models are landed and one of two videos is made
- **THEN** the videos step runs, the first tile reads made and the second running

#### Scenario: a chain's tile names its segment
- **Key:** `ui:video-drawer:a-chains-tile-names-its-segment`
- **Layers:** unit
- **WHEN** the child reports the second of two segments of the running video, and then of a video of one pass
- **THEN** the first tile reads `running 2/2`, and the other reads `running`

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
