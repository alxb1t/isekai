## ADDED Requirements

### Requirement: A video's prompt is composed from a motion and the still's sheet

The system SHALL read a recipe's motions, a name and a text each, in order, from `videos/<recipe>/motions.json`,
refusing a key it does not read or lacks. For an image it SHALL compose, for each motion, the recipe's opening words,
a sentence about the still and the motion's text, whose pronouns follow the sentence's subject. The sentence SHALL be
written from the render's approved sheet alone, as framing, count, hair colour and silhouette, clothes, pose and
background, each tag as words and an empty field skipped, with no model call.

A prompt that names what is in the still keeps the clip to it, and a template is free and local, so a person edits it
as they like. Eyes, marks and expression are left to the motion, and each motion says what stays still, because a
negative prompt does nothing at CFG 1.

#### Scenario: the motions load in order
- **Key:** `video:motions:the-motions-load-in-order`
- **Layers:** unit
- **WHEN** the motions of `loop-wan` are read
- **THEN** they are breathing, hair in a breeze, a slight head tilt, a blink and a smile, and camera only

#### Scenario: a wrong motions key is refused
- **Key:** `video:motions:a-wrong-key-is-refused`
- **Layers:** unit
- **WHEN** the motions file holds a key this build does not read, or lacks one it reads
- **THEN** loading is refused, naming the key

#### Scenario: the sentence follows the sheet
- **Key:** `video:prompt:the-sentence-follows-the-sheet`
- **Layers:** unit
- **WHEN** a sheet holds `close portrait`, `1girl`, `long hair`, `wavy hair`, `blonde hair`, `black leather jacket`,
  `leaning against a wall` and `dark background`
- **THEN** the sentence reads *Close portrait of a woman with long wavy blonde hair, in a black leather jacket,
  leaning against a wall, on a dark background.*

#### Scenario: an empty field is skipped
- **Key:** `video:prompt:an-empty-field-is-skipped`
- **Layers:** unit
- **WHEN** a sheet holds `1girl` and no framing, hair, clothes, pose or background
- **THEN** the sentence reads *A woman.*

#### Scenario: the pronoun follows the subject
- **Key:** `video:prompt:the-pronoun-follows-the-subject`
- **Layers:** unit
- **WHEN** the breathing prompt is composed for `1girl`, `1boy` and `2girls`
- **THEN** its motion text begins *She breathes*, *He breathes* and *They breathe*

#### Scenario: an offer carries a request
- **Key:** `video:offer:an-offer-carries-a-request`
- **Layers:** unit
- **WHEN** an offer is made for an 832×1216 image
- **THEN** it holds each motion's composed prompt, the size 416×608, 32 frames a second, 160 frames and a drawn seed
- **AND** 160 is the length the recipe's graph keeps

## MODIFIED Requirements

### Requirement: A video recipe is one flat directory pinned by its digest

The system SHALL read a video recipe from `videos/<recipe>/`, which holds `video.json`, `graph.json` and
`motions.json`, refusing a manifest key it does not read, a key it lacks and a role whose node the graph lacks. The
suite SHALL hold each tracked recipe's manifest and graph to a committed digest, which the changelog carries, and
SHALL leave `motions.json` out of it.

A recipe shapes a paid clip, so what shaped one has to be read back. It is a second thing pinned by its bytes, after
the edit ([D51](../../../docs/decisions.md#d51--an-edit-is-one-flat-directory-pinned-by-its-digest)). A motion is only
words for a prompt, which each record keeps whole, so retuning one never makes a queued video stale.

#### Scenario: a tracked recipe loads
- **Key:** `video:recipe:a-tracked-recipe-loads`
- **Layers:** unit
- **WHEN** `loop-wan` is loaded
- **THEN** its size rule and nodes are what `video.json` states, and every node is in the graph

#### Scenario: a wrong key is refused
- **Key:** `video:recipe:a-wrong-key-is-refused`
- **Layers:** unit
- **WHEN** a manifest holds a key this build does not read, or lacks one it reads
- **THEN** loading is refused, naming the key

#### Scenario: a changed file fails the pin
- **Key:** `video:recipe:a-changed-file-fails-the-pin`
- **Layers:** unit
- **WHEN** a byte of a tracked recipe's manifest or graph changes
- **THEN** its digest no longer matches the committed one

#### Scenario: a retuned motion keeps the digest
- **Key:** `video:recipe:a-retuned-motion-keeps-the-digest`
- **Layers:** unit
- **WHEN** a byte of a tracked recipe's `motions.json` changes
- **THEN** its digest still matches the committed one

#### Scenario: the digest is recorded
- **Key:** `video:recipe:the-digest-is-recorded`
- **Layers:** unit
- **WHEN** the suite reads the changelog
- **THEN** it carries each tracked recipe's committed digest

### Requirement: A video's files sit beside its render

The system SHALL keep video `k` of a render's seed in that render's group: the clip `<seed>.video-<k>.mp4`, its record
`<seed>.video-<k>.json` and the pod's clip `<seed>.video-<k>.raw.mp4`. `k` SHALL count per seed, whichever image of the
seed a video is made from. `isekai show` SHALL list each video under its run's group, with its seed, number, state,
motion and source, or why its record cannot be read, and no render listing SHALL count one as a render.

```
  outputs/001/  42.png  ──┬──▶ 42.video-1.json   42.video-1.mp4
                          │
                42.edit-1.png ──▶ 42.video-2.json
```

A video is a likeness made from one image, so it lives and goes with it
([D50](../../../docs/decisions.md#d50--the-last-render-takes-its-approval-and-a-flow-holds-only-its-own-files)).

#### Scenario: a number is never taken twice
- **Key:** `video:files:a-number-is-never-taken-twice`
- **Layers:** unit
- **WHEN** a group holds any one file of a seed's videos 1 and 3
- **THEN** the seed's next video is 4, and a record published meanwhile under that number is not overwritten

#### Scenario: show reads a video's files
- **Key:** `video:files:show-reads-a-videos-files`
- **Layers:** unit
- **WHEN** `show` reads a run whose group holds a video's record, clip and raw clip
- **THEN** it names none of them as not read

#### Scenario: show lists each video
- **Key:** `video:files:show-lists-each-video`
- **Layers:** unit
- **WHEN** `show` reads a run whose group holds a queued video of its render and an unreadable video record
- **THEN** the first is listed with its seed, number, state, motion and source
- **AND** the second is listed with why it cannot be read

#### Scenario: a video is no render
- **Key:** `video:files:a-video-is-no-render`
- **Layers:** unit
- **WHEN** a group holds a video's files beside a render
- **THEN** the rendered seeds are the render's alone

### Requirement: A request that would waste a paid clip is refused

The system SHALL refuse a video request, writing nothing, when the prompt is empty, the image is an edit with no image
yet, half of either side of the image is no multiple of 16, or a video of the same image has the same prompt and seed.
It SHALL hold the last as the record is published, and SHALL refuse an image that is gone once its record is linked,
making no directory and leaving no record.

Each would spend a session's time on a clip that cannot be made or is already queued or made.

#### Scenario: an empty prompt
- **Key:** `video:refusals:an-empty-prompt`
- **Layers:** unit
- **WHEN** the prompt is empty or blank
- **THEN** the request is refused, and nothing is written

#### Scenario: an edit with no image
- **Key:** `video:refusals:an-edit-with-no-image`
- **Layers:** unit
- **WHEN** the image is a pending edit's
- **THEN** the request is refused, saying the edit has no image yet, and nothing is written

#### Scenario: a size whose half is no multiple of 16
- **Key:** `video:refusals:a-size-whose-half-is-no-multiple-of-16`
- **Layers:** unit
- **WHEN** a side of the image, halved, is no multiple of 16
- **THEN** the request is refused, naming the size, and nothing is written

#### Scenario: the same image, prompt and seed
- **Key:** `video:refusals:the-same-image-prompt-and-seed`
- **Layers:** unit
- **WHEN** a video of the image holds the same prompt and seed
- **THEN** the request is refused, naming that video, and nothing is written

#### Scenario: an image deleted meanwhile
- **Key:** `video:refusals:an-image-deleted-meanwhile`
- **Layers:** unit
- **WHEN** the image or its group is deleted before the record is published
- **THEN** the request is refused, and neither a record nor the group is made

#### Scenario: an image deleted as the record lands
- **Key:** `video:refusals:an-image-deleted-as-the-record-lands`
- **Layers:** unit
- **WHEN** the image is deleted after the request has checked it and before its record is linked
- **THEN** the request is refused, and no record stays
