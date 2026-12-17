## MODIFIED Requirements

### Requirement: A video of an image is made on a screen of its own

The system SHALL offer *Make a video* and `⇧V` on the large view of a render, of a baked bake and of a queued video,
opening a screen of its own address that shows the still, the recipes' motions in a *loop* and a *one-way* group, the
chosen motion's composed prompt, a seed, the video's size, frame rate, frame count and length, and *Queue* on `Mod+↵`.
A prompt the operator edits SHALL be kept for its motion while the screen stays and SHALL be restorable to the composed
one, and leaving with an edit held SHALL ask first. *Queue* SHALL send what the screen shows and then open the queued
video's view, and a refusal SHALL stand on the screen with nothing lost.

Queueing is free, so the screen is where a person looks and words a clip, and a later session spends the money. An
edited prompt is work, so neither a change of motion nor a stray key loses it.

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

The system SHALL serve an image's offer, which is each motion's composed prompt and recipe, the size, the frame rate,
the frame count and a fresh seed, writing nothing. It SHALL queue a video by running `isekai video` and take one back by
running `isekai discard`, each as a child of the server, answering the verb's refusal in its own words. It SHALL take
back only a queued video with no paid clip waiting, and only while its number holds the image, prompt and seed the view
showed: a freed number goes to the next video.

The CLI is the one path
([D4](../../../docs/decisions.md#d4--the-ui-runs-stages-only-as-the-clis-children)), so a video queued from the page is
the video the terminal queues, with the same refusals. A queued video costs nothing to take back, so it takes no
question; a paid clip is money, so it goes only after one.

#### Scenario: the offer is served
- **Key:** `ui:video:the-offer-is-served`
- **Layers:** unit
- **WHEN** the offer is asked for a render and for a baked edit
- **THEN** each answers its motions' prompts and recipes, size, frame rate, frame count and a seed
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
