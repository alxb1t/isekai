## ADDED Requirements

### Requirement: A video of an image is made on a screen of its own

The system SHALL offer *Make a video* and `⇧V` on the large view of a render, of a baked bake and of a queued video,
opening a screen of its own address that shows the still, the recipe's motions, the chosen motion's composed prompt, a
seed, the video's size, frame rate, frame count and length, and *Queue* on `Mod+↵`. A prompt the operator edits SHALL
be kept for its motion while the screen stays and SHALL be restorable to the composed one, and leaving with an edit
held SHALL ask first. *Queue* SHALL send what the screen shows and then open the queued video's view, and a refusal
SHALL stand on the screen with nothing lost.

Queueing is free, so the screen is where a person looks and words a clip, and a later session spends the money. An
edited prompt is work, so neither a change of motion nor a stray key loses it.

#### Scenario: Make a video is offered on an image with a file
- **Key:** `ui:make-video:offered-on-an-image-with-a-file`
- **Layers:** unit
- **WHEN** the large view is opened on a render, a baked bake, a queued bake and a queued video
- **THEN** each but the queued bake offers *Make a video*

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

#### Scenario: Queue sends what the screen shows
- **Key:** `ui:make-video:queue-sends-what-shows`
- **Layers:** unit
- **WHEN** *Queue* is chosen on a bake's screen with an edited prompt
- **THEN** the request holds the motion, that prompt, the edited mark, the seed and the bake's number

#### Scenario: leaving with an edit asks
- **Key:** `ui:make-video:leaving-with-an-edit-asks`
- **Layers:** unit
- **WHEN** the screen is left while a prompt is edited
- **THEN** it asks, *Stay* holding the screen and *Leave* leaving it
- **AND** with no edit held it is left at once

### Requirement: The app queues and takes back a video through the CLI's child

The system SHALL serve an image's offer, which is each motion's composed prompt, the size, the frame rate, the frame
count and a fresh seed, writing nothing. It SHALL queue a video by running `isekai video` and take one back by running
`isekai discard`, each as a child of the server, answering the verb's refusal in its own words. It SHALL take back
only a queued video with no paid clip waiting, and only while its number holds the image, prompt and seed the view
showed: a freed number goes to the next video.

The CLI is the one path
([D4](../../../docs/decisions.md#d4--the-ui-runs-stages-only-as-the-clis-children)), so a video queued from the page is
the video the terminal queues, with the same refusals. A queued video costs nothing to take back, and a paid clip is
money, which goes from the terminal alone.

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
from, with its motion and state, and SHALL show the chain when the render has a bake or a video. A queued video's row
SHALL open its view at `…/<seed>/video/<n>`, showing the still, motion, prompt, seed, size and state with *Take back*
and none of the render's writes, and a video whose record cannot be read SHALL be listed damaged, naming its file,
and open no view. On the
large view `j` and `k` SHALL walk the chain's rows that have a view, held at its ends.

A video is made from one image, so it is listed under it. A made or a failed video's row names its state and opens
nothing, as the app plays no clip.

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
- **WHEN** `j` and `k` are pressed on a chain holding a baked bake, a queued bake, a queued video and a made one
- **THEN** they step through the render, the baked bake and the queued video alone, held at the ends

#### Scenario: a video's view offers no writes
- **Key:** `ui:videos:a-videos-view-offers-no-writes`
- **Layers:** unit
- **WHEN** the large view is opened on a video's address
- **THEN** it offers no *Draft from this*, *Compare with…*, *Place a tattoo* or *Delete*

#### Scenario: a queued video's view shows its record
- **Key:** `ui:videos:a-queued-video-shows-its-record`
- **Layers:** unit
- **WHEN** a queued video is read
- **THEN** its motion, prompt, seed, size, source and state are answered

### Requirement: The Hub and the cell modal say how many videos a render has

The system SHALL mark a render's tile on the Hub and in the cell modal with the number of videos of its seed, and
SHALL mark none for a render with no video.

A video is kept with its render, so the grid says where videos are without opening each image.

#### Scenario: a render carries its count
- **Key:** `ui:videos:a-render-carries-its-count`
- **Layers:** unit
- **WHEN** a group holds two videos of seed 7 and none of seed 9
- **THEN** the hub carries 2 for seed 7 and 0 for seed 9

#### Scenario: the badge reads the count
- **Key:** `ui:videos:the-badge-reads-the-count`
- **Layers:** unit
- **WHEN** the counts 0, 1 and 2 are drawn
- **THEN** they read nothing, `1 video` and `2 videos`
