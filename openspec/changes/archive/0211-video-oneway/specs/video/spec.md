## ADDED Requirements

### Requirement: A motion picks the recipe a video is requested under

The system SHALL request a video under the recipe `--recipe` names, else under the one whose motions hold the name
`--motion` gives, else under `loop-wan`, and SHALL record that recipe and its digest.

A motion is written for one shape of clip: a loop comes back to its first pose, and a one-way motion ends in a new one.
So one choice leaves nothing to get wrong, and a request that names neither is a loop.

#### Scenario: a one-way motion takes the one-way recipe
- **Key:** `video:choice:a-one-way-motion-takes-the-one-way-recipe`
- **Layers:** unit
- **WHEN** a render is requested with the motion `waves` and no recipe
- **THEN** its record names `oneway-wan` and that recipe's digest

#### Scenario: a loop motion takes the loop recipe
- **Key:** `video:choice:a-loop-motion-takes-the-loop-recipe`
- **Layers:** unit
- **WHEN** a render is requested with the motion `breathing` and no recipe
- **THEN** its record names `loop-wan` and that recipe's digest

#### Scenario: no motion takes the loop recipe
- **Key:** `video:choice:no-motion-takes-the-loop-recipe`
- **Layers:** unit
- **WHEN** a render is requested with no recipe, and with no motion or a name no recipe holds
- **THEN** its record names `loop-wan`

#### Scenario: a named recipe is taken
- **Key:** `video:choice:a-named-recipe-is-taken`
- **Layers:** unit
- **WHEN** `isekai video` is given `--recipe oneway-wan`, a prompt and no motion
- **THEN** its record names `oneway-wan`

### Requirement: The one-way recipe starts at the still and ends where its motion does

The system SHALL, in `videos/oneway-wan/`, give the sampler the still as the first frame alone, sample 81 frames, keep
each of them with no ring, double them and keep 160 at 32 frames a second.

A larger motion ends in a new pose, so nothing may pin the clip's last frame to the still.

#### Scenario: the graph starts at the still alone
- **Key:** `video:oneway:the-graph-starts-at-the-still-alone`
- **Layers:** unit
- **WHEN** the graph of `oneway-wan` is read
- **THEN** its `loop` node is `WanImageToVideo`, with a start image, no end image and 81 frames
- **AND** the decoded frames are doubled as they are, and 160 of them are kept at 32 a second

### Requirement: A video's finish takes it to the still's colours, and closes a loop's

The system SHALL, on the Mac and before a video is written, take every frame's colours to those of its source scaled to
the clip's size by lanczos, and then, unless the record's recipe is `oneway-wan`, fade the last twelve frames into the
first.

The pod's clip drifts from the still's colours, and a loop's steps where it turns. Both are put right from the still,
which never left this machine as it is; a one-way clip has nothing to close.

#### Scenario: the colours are the still's
- **Key:** `video:finish:the-colours-are-the-stills`
- **Layers:** unit
- **WHEN** frames whose channels are shifted from the still are finished
- **THEN** each channel of each frame comes back to the still's levels, within two levels on average

#### Scenario: the loop is closed
- **Key:** `video:finish:the-loop-is-closed`
- **Layers:** unit
- **WHEN** a loop's frames are finished
- **THEN** the last twelve step evenly toward the first
- **AND** the first frame takes no share of another

#### Scenario: a one-way clip is not faded
- **Key:** `video:finish:a-one-way-clip-is-not-faded`
- **Layers:** unit
- **WHEN** a one-way clip's frames are finished
- **THEN** each is its colour-matched frame, and none takes a share of the first

#### Scenario: the record's recipe decides
- **Key:** `video:finish:the-recipe-decides`
- **Layers:** unit
- **WHEN** the same raw clip is finished for a `loop-wan` record and for a `oneway-wan` record
- **THEN** the first is closed and the second is not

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
- **WHEN** each tracked recipe is loaded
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

### Requirement: The video's models have a manifest of their own

The system SHALL declare the video's models in `config/video_models.json`, in the form of the other manifests, derived
by `tools/derive_video_models.py`, which `make drift` runs. It SHALL declare each model file a tracked recipe's graph
names and no other, and `config/models.json` SHALL name none of them.

The pod image holds `config/models.json`, so a model added there costs a rebuild and a metered proof. A file a graph
names and no manifest declares would be missing on a rented pod.

#### Scenario: the graph and the manifest name the same files
- **Key:** `video:models:the-graph-and-the-manifest-name-the-same-files`
- **Layers:** unit
- **WHEN** every tracked recipe's graph is read beside `config/video_models.json`
- **THEN** each model file a graph names is declared, and each declared file is named by a graph
- **AND** `config/models.json` declares none of them

#### Scenario: a rerun is byte identical
- **Key:** `video:models:a-rerun-is-byte-identical`
- **Layers:** unit
- **WHEN** the deriver runs on the digests and sizes the committed manifest holds
- **THEN** it writes the committed bytes

### Requirement: A video is requested from a finished image, free and local

The system SHALL offer `isekai video <image> --prompt <text>`, with `--motion <name>`, `--recipe <name>`, `--edited`
and `--seed`, where `<image>` is a render or an edit's image. It SHALL write one record, queued, holding the source and
its digest, the recipe and its digest, the video's size, the prompt, the motion, the edited mark, the seed and when. It
SHALL reach no endpoint, and draw the seed when none is given.

A request costs nothing, so a person queues as they look and pays once, for a session. The video's size is half the
source's, and the record holds what shaped the clip.

#### Scenario: a render is queued
- **Key:** `video:request:a-render-is-queued`
- **Layers:** unit
- **WHEN** a render is requested with a prompt, a motion and a seed
- **THEN** video 1's record holds them, half the render's size and the outcome `queued`
- **AND** no other file is written

#### Scenario: an edit's image is queued
- **Key:** `video:request:an-edit-image-is-queued`
- **Layers:** unit
- **WHEN** an edit's image is requested with no seed, after a video of its render
- **THEN** video 2's record of the render's seed names the edit's image as its source, with a drawn seed

### Requirement: A request that would waste a paid clip is refused

The system SHALL refuse a video request, writing nothing, when the prompt is empty, the image is an edit with no image
yet, half of either side of the image is no multiple of 16, a video of the same image has the same prompt and seed, or
the named motion is held by a recipe other than the one named. It SHALL hold the repeat as the record is published, and
SHALL refuse an image that is gone once its record is linked, making no directory and leaving no record.

Each would spend a session's time on a clip that cannot be made, is already queued or made, or takes the wrong shape.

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

#### Scenario: a recipe that is not the motion's
- **Key:** `video:refusals:a-recipe-that-is-not-the-motions`
- **Layers:** unit
- **WHEN** the request names the recipe `loop-wan` and the motion `waves`
- **THEN** it is refused, naming the motion's recipe, and nothing is written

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

### Requirement: A video is made from its still, and its paid clip is kept first

The system SHALL make a queued video by uploading its source with its metadata stripped, running its record's recipe's
graph with only the still, the size, the prompt, the seed and the output's name set, and waiting at most 1 800 s. It
SHALL write the pod's clip as the video's raw file before anything reads it, record the graph's digest, the runtime and
the seconds, write the finished video, record it made and then delete the raw file. A fault of the Mac's disk while the
clip or a failure is written SHALL end the session, refused, naming the retry.

A clip is paid for when it lands. Kept first, it survives any fault on the Mac, and the record says what shaped it.

#### Scenario: a video is made
- **Key:** `video:making:a-video-is-made`
- **Layers:** unit
- **WHEN** a session makes a queued video
- **THEN** its clip is written and its record reads `made`, with the graph's digest, the runtime and the seconds
- **AND** no raw file is left

#### Scenario: a one-way video runs its own graph
- **Key:** `video:making:a-one-way-video-runs-its-own-graph`
- **Layers:** unit
- **WHEN** a queued `oneway-wan` video is sampled
- **THEN** `oneway-wan`'s graph runs with only the still, the size, the prompt, the seed and the output's name set

#### Scenario: the raw clip is written first
- **Key:** `video:making:the-raw-clip-is-written-first`
- **Layers:** unit
- **WHEN** the pod's clip lands
- **THEN** it is on disk as the raw file before it is read

#### Scenario: a fault on the Mac keeps the clip
- **Key:** `video:making:a-fault-on-the-mac-keeps-the-clip`
- **Layers:** unit
- **WHEN** finishing a landed clip fails
- **THEN** the raw file stays and the record stays `queued`
- **AND** the session goes on to the next video, and exits 1

### Requirement: A video's prompt is composed from a motion and the still's sheet

The system SHALL read a recipe's motions, a name and a text each, in order, from `videos/<recipe>/motions.json`,
refusing a key it does not read or lacks, and a motion's name SHALL belong to one recipe alone. For an image it SHALL
compose, for each motion of `loop-wan` and then of `oneway-wan`, that recipe's opening words, a sentence about the
still and the motion's text, whose pronouns follow the sentence's subject, and SHALL name each motion's recipe. The
sentence SHALL be written from the render's approved sheet alone, as framing, count, hair colour and silhouette,
clothes, pose and background, each tag as words and an empty field skipped, with no model call.

A prompt that names what is in the still keeps the clip to it, and a template is free and local, so a person edits it
as they like. Eyes, marks and expression are left to the motion, and each motion says what the camera and the person do,
because a negative prompt does nothing at CFG 1.

#### Scenario: the motions load in order
- **Key:** `video:motions:the-motions-load-in-order`
- **Layers:** unit
- **WHEN** the motions of `loop-wan` are read
- **THEN** they are breathing, hair in a breeze, a slight head tilt, a blink and a smile, and camera only

#### Scenario: the one-way motions load in order
- **Key:** `video:motions:the-one-way-motions-load-in-order`
- **Layers:** unit
- **WHEN** the motions of `oneway-wan` are read
- **THEN** they are walks away, turns around, raises both hands, hands on the head, waves, and walks toward the camera
- **AND** their prefix is *Anime illustration, smooth natural motion.*

#### Scenario: a name belongs to one recipe
- **Key:** `video:motions:a-name-belongs-to-one-recipe`
- **Layers:** unit
- **WHEN** every tracked recipe's motions are read
- **THEN** no name is in two of them
- **AND** the recipes share one size rule and keep the same length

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
- **THEN** it holds each motion's prompt and recipe, the size 416×608, 32 frames a second, 160 frames and a drawn seed
- **AND** 160 is the length each recipe's graph keeps

## REMOVED Requirements

### Requirement: A video's finish takes it to the still's colours and closes its loop

**Reason:** A one-way clip has no loop to close.
**Migration:** *A video's finish takes it to the still's colours, and closes a loop's* holds its scenarios.
