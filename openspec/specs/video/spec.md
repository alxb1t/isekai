# Capability: `video`

## Purpose

A video of a finished image: its recipe and models, the free request that queues it, its files beside the render,
and the delete that takes them.

## Requirements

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

### Requirement: A video's files sit beside its render

The system SHALL keep video `k` of a render's seed in that render's group: the clip `<seed>.video-<k>.mp4`, its record
`<seed>.video-<k>.json` and the pod's clip, `<seed>.video-<k>.raw.mp4`, or each segment's clip of a chain,
`<seed>.video-<k>.raw-<n>.mp4`. `k` SHALL count per seed, whichever image of the seed a video is made from. `isekai
show` SHALL list each video under its run's group, with its seed, number, state, motion and source, or why its record
cannot be read, and no render listing SHALL count one as a render.

```
  outputs/001/  42.png  ──┬──▶ 42.video-1.json   42.video-1.mp4   42.video-1.raw-1.mp4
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

#### Scenario: a segment's clip holds its video's number
- **Key:** `video:files:a-segments-clip-holds-its-videos-number`
- **Layers:** unit
- **WHEN** a group holds `42.video-1.raw-2.mp4` and nothing else of video 1
- **THEN** the seed's next video is 2, and `show` reads the file as a video's and no render's

### Requirement: A video is requested from a finished image, free and local

The system SHALL offer `isekai video <image> --prompt <text>`, with `--motion <name>`, `--recipe <name>`, `--seconds
<n>`, `--edited` and `--seed`, where `<image>` is a render or an edit's image. It SHALL write one record, queued,
holding the source and its digest, the recipe and its digest, the video's size and seconds, the prompt, the motion, the
edited mark, the seed and when. It SHALL reach no endpoint, and draw the seed when none is given.

A request costs nothing, so a person queues as they look and pays once, for a session. The video's size is half the
source's, and the record holds what shaped the clip.

#### Scenario: a render is queued
- **Key:** `video:request:a-render-is-queued`
- **Layers:** unit
- **WHEN** a render is requested with a prompt, a motion and a seed
- **THEN** video 1's record holds them, half the render's size, its seconds and the outcome `queued`
- **AND** no other file is written

#### Scenario: an edit's image is queued
- **Key:** `video:request:an-edit-image-is-queued`
- **Layers:** unit
- **WHEN** an edit's image is requested with no seed, after a video of its render
- **THEN** video 2's record of the render's seed names the edit's image as its source, with a drawn seed

### Requirement: A request that would waste a paid clip is refused

The system SHALL refuse a video request, writing nothing, when the prompt is empty, the image is an edit with no image
yet, half of either side of the image is no multiple of 16, a video of the same image has the same prompt and seed, the
named motion is held by a recipe other than the one named, the seconds are outside 2 to 10, or the seconds are more
than 5 for a loop. It SHALL hold the repeat as the record is published, and SHALL refuse an image that is gone once its
record is linked, making no directory and leaving no record.

Each would spend a session's time on a clip that cannot be made, is already queued or made, or takes the wrong shape. A
loop is one pass that closes on the still, and a longer pass drifts from it.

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

#### Scenario: seconds outside two to ten
- **Key:** `video:refusals:seconds-outside-two-to-ten`
- **Layers:** unit
- **WHEN** the request names 1 second, 11 seconds, or a number that is no whole
- **THEN** it is refused, naming the bounds, and nothing is written

#### Scenario: a loop past five seconds
- **Key:** `video:refusals:a-loop-past-five-seconds`
- **Layers:** unit
- **WHEN** a request under `loop-wan` names 6 seconds
- **THEN** it is refused, naming the loop's bound, and nothing is written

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

### Requirement: A failed video waits to be queued again

The system SHALL offer `isekai video --again <video>`, which sets a failed video's record back to queued and drops its
reason and what its run recorded, and keeps its seconds. It SHALL refuse a video in any other state, one whose recipe's
digest has changed since its request, and `--again` beside a request's arguments.

The paid stage is never retried on its own
([D21](../../../docs/decisions.md#d21--retries-follow-what-can-fail)), so a failed clip stays failed, with its reason,
until a person asks again.

#### Scenario: a failed video is queued again
- **Key:** `video:again:a-failed-video-is-queued-again`
- **Layers:** unit
- **WHEN** `--again` names a failed video, which has no clip
- **THEN** its record reads `queued`, with no reason, and its prompt and seed are unchanged

#### Scenario: a failed video keeps its seconds
- **Key:** `video:again:a-failed-video-keeps-its-seconds`
- **Layers:** unit
- **WHEN** `--again` names a failed video of 8 s
- **THEN** its record reads `queued` with the same seconds

#### Scenario: any other video is refused
- **Key:** `video:again:any-other-video-is-refused`
- **Layers:** unit
- **WHEN** `--again` names a queued video or a made one
- **THEN** it is refused, naming the video's state, and its record is unchanged

#### Scenario: a video of a changed recipe is refused
- **Key:** `video:again:a-video-of-a-changed-recipe-is-refused`
- **Layers:** unit
- **WHEN** `--again` names a failed video whose recipe digest is not the recipe's
- **THEN** it is refused, naming the discard of that video, and its record is unchanged

#### Scenario: seconds beside again are refused
- **Key:** `video:again:seconds-beside-again-are-refused`
- **Layers:** unit
- **WHEN** `--again` is given beside `--seconds`
- **THEN** it is refused, naming `--seconds`, and the record is unchanged

### Requirement: A delete takes a video, and every video of what goes

The system SHALL delete, given a video's path, its clip, raw clips and record and nothing else. A discarded render
SHALL take every video of its seed, and a discarded edit every video made from an image that goes, in the terminal and
in the app. A video record that cannot be read, or a video with a clip and no record, SHALL refuse an edit's delete
before anything is deleted.

A delete leaves no likeness behind
([D72](../../../docs/decisions.md#d72--a-delete-has-one-owner-isekaifoundationdiscardpy)).

#### Scenario: a video alone
- **Key:** `video:discard:a-video-alone`
- **Layers:** unit
- **WHEN** a video's path is discarded, queued with no clip or made with one
- **THEN** its files are deleted, and its render, the render's edits and the other videos stay

#### Scenario: a chain's raw clips go with it
- **Key:** `video:discard:a-chains-raw-clips-go-with-it`
- **Layers:** unit
- **WHEN** a video of 10 s holding `raw-1` and its record is discarded
- **THEN** the record and `raw-1` are deleted, and the other videos stay

#### Scenario: a render takes its videos
- **Key:** `video:discard:a-render-takes-its-videos`
- **Layers:** unit
- **WHEN** a render with a video of its own and one of its edit's is deleted
- **THEN** both videos' files are deleted, and the group goes as it would with none

#### Scenario: an edit takes its videos
- **Key:** `video:discard:an-edit-takes-its-videos`
- **Layers:** unit
- **WHEN** an edit is deleted that has a video, and another edit chained from it has one
- **THEN** both videos are deleted, and the render's own video stays

#### Scenario: an unreadable record refuses
- **Key:** `video:discard:an-unreadable-record-refuses`
- **Layers:** unit
- **WHEN** an edit is deleted and a video record of its seed cannot be read, or a video of the seed has no record
- **THEN** the delete is refused, and every file stays

### Requirement: The Mac reads and writes a video with its own ffmpeg

The system SHALL read a clip and write a video with the Mac's `ffmpeg`, and SHALL refuse a video session before
anything is rented when `ffmpeg` is missing or has no `libx264`, naming `brew install ffmpeg`. It SHALL read a clip as
a local MP4 file alone, scaled to the record's size, SHALL refuse one of more than 320 frames, and SHALL write a video
whole or not at all: h264 from `libx264`, CRF 14, `yuv420p`, 32 frames a second and no sound.

A missing tool found after the pod is paid for loses the clip's money. A clip is a rented machine's bytes, and a file
that `ffmpeg` is left to guess the form of can name other files on this one
([D35](../../../docs/decisions.md#d35--the-pods-operator-is-a-trust-boundary-accepted-knowingly)).

#### Scenario: no ffmpeg is refused
- **Key:** `video:ffmpeg:missing-is-refused`
- **Layers:** unit
- **WHEN** a video session starts and no `ffmpeg` is found
- **THEN** it is refused, naming `brew install ffmpeg`, and nothing is rented

#### Scenario: an ffmpeg without libx264 is refused
- **Key:** `video:ffmpeg:no-libx264-is-refused`
- **Layers:** unit
- **WHEN** the `ffmpeg` found lists no `libx264` encoder
- **THEN** the session is refused, naming `brew install ffmpeg`, and nothing is rented

#### Scenario: a clip is read as a file alone
- **Key:** `video:ffmpeg:a-clip-is-read-as-a-file`
- **Layers:** unit
- **WHEN** a clip is read
- **THEN** the command names the `mp4` form and allows the `file` protocol alone
- **AND** output that is no whole number of frames is refused

#### Scenario: a video is written whole
- **Key:** `video:ffmpeg:a-video-is-written-whole`
- **Layers:** unit
- **WHEN** frames are written
- **THEN** the command encodes `libx264` at CRF 14, `yuv420p`, 32 frames a second, with no sound
- **AND** a write that fails leaves no file under the video's name

### Requirement: A video session has a pod and a volume of its own

The system SHALL open a video session from `video/gpunit.toml`, a project of its own on the image `gpunit.toml` names:
cards of at least 32 GB, a host of at least 48 GB, CUDA 12.8, at most $1.10 an hour, a ceiling of two hours inside a
four-hour window over a 70 GB volume, and the pod's port 8188 on 8189 here. It SHALL set no telemetry switch, open no
volume, refuse a port 8189 that answers before anything is rented, close on every way out and end at its limit.

The video's models and cards are not the image's, and a video session runs beside an image session, so each needs a
pod, a volume and a port of its own. The operator opens and closes the volume, or the app around the session it runs,
as for images.

#### Scenario: the spec states the pod
- **Key:** `video:pod:the-spec-states-the-pod`
- **Layers:** unit
- **WHEN** `video/gpunit.toml` is read
- **THEN** it names the project, cards, floors, price, window and ports above
- **AND** its image is `gpunit.toml`'s, and it sets no telemetry switch

#### Scenario: the ceiling ends inside the window
- **Key:** `video:pod:the-ceiling-ends-inside-the-window`
- **Layers:** unit
- **WHEN** `video/gpunit.toml` is read
- **THEN** its ceiling is at most three hours, and with its timeout is shorter than its volume ceiling

#### Scenario: a busy port is refused
- **Key:** `video:pod:a-busy-port-is-refused`
- **Layers:** unit
- **WHEN** something already answers on 8189
- **THEN** the session is refused before anything is finished or rented

#### Scenario: every exit closes the session
- **Key:** `video:pod:every-exit-closes-the-session`
- **Layers:** unit
- **WHEN** the endpoint never answers, or the limit passes inside the session
- **THEN** the session's block is left and the session closes
- **AND** every video it did not take stays queued

### Requirement: The video's models are landed over SSH by the image's own fetcher

The system SHALL, once the endpoint answers and before any video is made, send `config/video_models.json` over the
session's SSH and run the image's fetcher on it, up to three tries 15 s apart. When every try fails it SHALL end the
session and leave every video queued. It SHALL never wait for a password, and SHALL print the pod's lines with their
printable characters alone.

The image fetches its own manifest at boot and names no other, and a rebuild costs more than the image models' two
minutes. The fetcher verifies every byte it lands.

#### Scenario: the manifest is landed first
- **Key:** `video:landing:the-manifest-is-landed-first`
- **Layers:** unit
- **WHEN** a session's endpoint answers
- **THEN** the image's fetcher is run on the pod with the manifest on its standard input, before any upload

#### Scenario: a failed try is tried again
- **Key:** `video:landing:a-failed-try-is-tried-again`
- **Layers:** unit
- **WHEN** the first try fails and the second succeeds
- **THEN** the session makes its videos

#### Scenario: three failures end the session
- **Key:** `video:landing:three-failures-end-the-session`
- **Layers:** unit
- **WHEN** every one of three tries fails
- **THEN** the session is refused and closes
- **AND** every video stays queued

### Requirement: A video is made from its still, and its paid clip is kept first

The system SHALL make a queued video by uploading its source with its metadata stripped, running its record's recipe's
graph with only the still, the size, the length, the prompt, the seed and the output's name set, and waiting at most
1 800 s for each pass. It SHALL write the pod's clip as the video's raw file before anything reads it, record the
graph's digest, the runtime and the seconds, write the finished video, record it made and then delete the raw files. A
fault of the Mac's disk while the clip or a failure is written SHALL end the session, refused, naming the retry.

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
- **THEN** `oneway-wan`'s graph runs with only the still, the size, the length, the prompt, the seed and the output's
  name set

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

### Requirement: A video that fails on the pod stays failed

The system SHALL record a video `failed`, with its reason, when the endpoint refuses its graph or gives no clip. It
SHALL then ask the endpoint for its report, and with no answer SHALL end the session, leaving the rest queued. No
session SHALL take a failed video. A transient failure of the transport, a closed tunnel, a server error or the
deadline, SHALL leave the video `queued`, count as a failure, and ask for the report the same way.

The paid stage is never retried on its own
([D21](../../../docs/decisions.md#d21--retries-follow-what-can-fail)), and a dead endpoint would fail every video after
it.

#### Scenario: a failed video records why
- **Key:** `video:failing:a-failed-video-records-why`
- **Layers:** unit
- **WHEN** the endpoint refuses one video's graph and still answers
- **THEN** its record reads `failed` with the reason
- **AND** the next video is made, and the session exits 1

#### Scenario: a silent endpoint ends the session
- **Key:** `video:failing:a-silent-endpoint-ends-the-session`
- **Layers:** unit
- **WHEN** a video fails and the endpoint no longer answers
- **THEN** the session closes, and the videos after it stay `queued`

#### Scenario: a failed video is not taken
- **Key:** `video:failing:a-failed-video-is-not-taken`
- **Layers:** unit
- **WHEN** a session starts over a failed video with no raw file
- **THEN** it is not made, and its record is unchanged

### Requirement: `render --videos` renders the queued videos alone, free work first

The system SHALL, given `isekai render --videos <runs>…`, make every queued video of those runs roots in one session
and nothing an approval lacks. Before renting it SHALL finish every video whose raw clips are all on disk, and SHALL
refuse the whole session for a video record it cannot read, a source gone or changed of a video to finish or make, or a
queued video's recipe that differs from its record's. It SHALL rent nothing when such a finish fails. `--without
<video>` SHALL keep that video out of both.

A pod is rented only for work that can be done on it, and a clip already paid for costs nothing to finish. A request
beside `--videos`, or a `--without` naming no video of the session, is a mistake a session would pay for.

#### Scenario: the queued videos alone are made
- **Key:** `video:session:queued-videos-alone`
- **Layers:** unit
- **WHEN** a runs root holds a queued video, a made one and an approval short of its count
- **THEN** the queued video is made and nothing else is rendered

#### Scenario: a clip left by a fault is finished free
- **Key:** `video:session:a-left-clip-is-finished-free`
- **Layers:** unit
- **WHEN** a video's raw file is on disk and nothing else is queued
- **THEN** it is finished and recorded `made`, the raw file deleted
- **AND** nothing is rented

#### Scenario: a chain short of a segment is made, not finished
- **Key:** `video:session:a-chain-short-of-a-segment-is-made`
- **Layers:** unit
- **WHEN** a video of 10 s holds `raw-1` and no `raw-2`
- **THEN** it is made from its second segment, and not finished before

#### Scenario: a failed free finish rents nothing
- **Key:** `video:session:a-failed-free-finish-rents-nothing`
- **Layers:** unit
- **WHEN** finishing a left clip fails while another video is queued
- **THEN** nothing is rented, and the raw file stays with its video `queued`
- **AND** the refusal names `--without` for that video

#### Scenario: a stale record refuses the session
- **Key:** `video:session:a-stale-record-refuses`
- **Layers:** unit
- **WHEN** a queued video's source is gone or changed, its recipe differs or its record cannot be read
- **THEN** the session is refused naming that video, and nothing is rented

#### Scenario: without takes a video out
- **Key:** `video:session:without-takes-a-video-out`
- **Layers:** unit
- **WHEN** `--without` names one of two queued videos
- **THEN** the other is made, and the named one stays `queued`

#### Scenario: a wrong argument is refused
- **Key:** `video:session:a-wrong-argument-is-refused`
- **Layers:** unit
- **WHEN** `--videos` is given a request, or a `--without` that names no video it would make or finish
- **THEN** it is refused before anything is rented

#### Scenario: nothing queued rents nothing
- **Key:** `video:session:nothing-queued-rents-nothing`
- **Layers:** unit
- **WHEN** no video of the runs roots is queued or left with a raw file
- **THEN** it says so, rents nothing and exits 0

### Requirement: A video session's limit and price are estimated from its videos

The system SHALL bound a video session by `--limit`, or else 1.5 times a boot, the models' landing, each segment of each
video at the median seconds of a segment of the collection's last made videos and never below the configured time, and a
teardown; never below the pod's provisioning hold plus five minutes, and at most `video/gpunit.toml`'s ceiling. A video
SHALL weigh its seconds ÷ 5 segments, and a video of 5 s or under one, so a recorded duration is taken by that
weight. It SHALL refuse a `--limit` outside those bounds, and SHALL print the limit and the price before it rents,
saying when the estimate is above the limit that the session ends before every video is made.

A bound that never runs short is worth a price a little high
([D26](../../../docs/decisions.md#d26--renders-run-on-a-rented-gpu)). The price is made at the spec's highest hourly
price and the volume's rate, so it is a bound and no forecast, and a long video costs by what it asks of the pod.

#### Scenario: the limit is estimated
- **Key:** `video:limit:the-limit-is-estimated`
- **Layers:** unit
- **WHEN** a session is opened over two queued videos of 5 s with no recorded duration
- **THEN** its limit is 1.5 times the boot, the landing, two configured segments and the teardown

#### Scenario: a long video is quoted by its segments
- **Key:** `video:limit:a-long-video-is-quoted-by-its-segments`
- **Layers:** unit
- **WHEN** a session is opened over one queued video of 10 s and one of 3 s
- **THEN** it is quoted as three configured segments, and a recorded duration is taken a segment by its
  video's weight, a 6 s chain counting 1.2

#### Scenario: a limit outside the bounds is refused
- **Key:** `video:limit:a-limit-outside-the-bounds-is-refused`
- **Layers:** unit
- **WHEN** `--limit` is above the video ceiling or below the floor
- **THEN** it is refused, naming the bound, and nothing is rented

#### Scenario: the price is printed
- **Key:** `video:limit:the-price-is-printed`
- **Layers:** unit
- **WHEN** a session is about to rent
- **THEN** standard error names its videos, its limit and the price about and at most

### Requirement: A video session writes its record apart from a render's

The system SHALL write each collection's video session to `<collection>/video-sessions/`, in the form of a render
session's record and with its lock, id and log rules, each image entry naming the run, flow, version and seed of a
made video. Under `--progress json` it SHALL report the steps and lines a render session does, a `models` step from the
endpoint's answer until the models are landed, and on each video's line its number; a video the endpoint or the finish
leaves unmade SHALL have a line too, before the endpoint is asked again, reading `failed` with why, and no record entry.
Each segment of a chain SHALL have a `segment` line when it starts, naming the video and the segment's number of the
chain's, and a line on standard error, `segment 2/2`, and a video of one pass SHALL have none.

The app reads every record of `sessions/` as a render, so a video session's record there would be read wrongly. One
form means one reader for both. A video that failed says so on standard error alone without its line, and whoever draws
the session would take it for running. A chain runs for minutes a segment, so its progress is told as it happens.

#### Scenario: the record is written apart
- **Key:** `video:record:written-apart`
- **Layers:** unit
- **WHEN** a video session makes a video
- **THEN** `video-sessions/` holds its record with that video and the outcome `done`
- **AND** `sessions/` gains no file

#### Scenario: progress is reported
- **Key:** `video:record:progress-is-reported`
- **Layers:** unit
- **WHEN** a video session runs under `--progress json`
- **THEN** standard output carries the pod's, models' and teardown's steps
- **AND** a line per video made, naming its number

#### Scenario: an unmade video is reported
- **Key:** `video:record:an-unmade-video-is-reported`
- **Layers:** unit
- **WHEN** one video of a session under `--progress json` is not made and the next is
- **THEN** the first has a line reading `failed` with why, counted before the second's
- **AND** the record holds the second alone

#### Scenario: a segment is reported
- **Key:** `video:record:a-segment-is-reported`
- **Layers:** unit
- **WHEN** a video of 10 s is made under `--progress json`
- **THEN** a `segment` line names the video with 1 of 2, then another with 2 of 2, each before its segment is asked for
- **AND** a video of 5 s has none

### Requirement: A video session holds its runs roots against a delete and a cancel

The system SHALL, while a video session holds a runs root, from before it finds its videos until it ends and whether or
not it rents, refuse to delete a video there or an image that has videos, and to cancel an approval there, in the
terminal and in the app.

A delete under a running session would take the record or the source of a clip being paid for, as beside a live render
([D74](../../../docs/decisions.md#d74--a-terminal-delete-or-cancel-refuses-beside-a-live-render)).

#### Scenario: a delete is refused
- **Key:** `video:held:a-delete-is-refused`
- **Layers:** unit
- **WHEN** `discard` names a video, a render with a video or an edit with one, under a held runs root
- **THEN** it is refused, saying a video session is running, and every file stays

#### Scenario: a free finish holds its root
- **Key:** `video:held:a-free-finish-holds-its-root`
- **Layers:** unit
- **WHEN** `discard` names a video while a session that rents nothing is finishing its clip
- **THEN** it is refused, and every file stays

#### Scenario: an image with no video goes
- **Key:** `video:held:an-image-with-no-video-goes`
- **Layers:** unit
- **WHEN** `discard` names a render with no video under a held runs root
- **THEN** it is deleted

#### Scenario: a cancel is refused
- **Key:** `video:held:a-cancel-is-refused`
- **Layers:** unit
- **WHEN** `approve --cancel` names a run under a held runs root
- **THEN** it is refused, saying a video session is running, and the approval stays

#### Scenario: the app refuses the same
- **Key:** `video:held:the-app-refuses-the-same`
- **Layers:** unit
- **WHEN** the app is asked to delete a render with a video, or to cancel an approval, while a video session holds it
- **THEN** it refuses, and every file stays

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
- **THEN** it holds each motion's prompt and recipe, the size 416×608, 32 frames a second, the default seconds 5 with
  the least, the most and a loop's most, and a drawn seed
- **AND** it holds no frame count, which the seconds and the frame rate give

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

The system SHALL, in `videos/oneway-wan/`, give the sampler the still as the first frame alone, sample the frames of
the pass, keep each of them with no ring, double them and keep twice the frames of the pass at 32 frames a second. Its
committed graph SHALL hold the values of a pass of 5 s.

A larger motion ends in a new pose, so nothing may pin the clip's last frame to the still.

#### Scenario: the graph starts at the still alone
- **Key:** `video:oneway:the-graph-starts-at-the-still-alone`
- **Layers:** unit
- **WHEN** the graph of `oneway-wan` is read
- **THEN** its `loop` node is `WanImageToVideo`, with a start image, no end image and 81 frames
- **AND** the decoded frames are doubled as they are, and 160 of them are kept at 32 a second

### Requirement: A video's finish takes it to the still's colours, and closes a loop's

The system SHALL, on the Mac and before a video is written, join a chain's segments into one clip by dropping each later
segment's first frame, take every frame's colours to those of its source scaled to the clip's size by lanczos, and then,
unless the record's recipe is `oneway-wan`, fade the last twelve frames into the first.

The pod's clip drifts from the still's colours, and a loop's steps where it turns. Both are put right from the still,
which never left this machine as it is; a one-way clip has nothing to close. A later segment starts at the frame the one
before ended on, so its first frame is that frame again.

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

#### Scenario: a chain is joined, then matched
- **Key:** `video:finish:a-chain-is-joined-then-matched`
- **Layers:** unit
- **WHEN** a video of 10 s is finished from its two raw clips
- **THEN** the video holds the first clip's frames and the second's after its first, 320 in all
- **AND** the colours are matched over the whole of it

### Requirement: A video runs a whole number of seconds

The system SHALL give a video `seconds`, a whole number from 2 to 10 with the default 5, record it when the video is
requested, and read a record that holds none as 5. It SHALL take a recipe's clip at 32 frames a second, so a video holds
32 frames for each second it runs.

A clip's length is what a person chooses and what the pod's time is quoted from, so it is written down with the clip.
An older record has no length, and the only length the older clips had is the default.

#### Scenario: a request records its seconds
- **Key:** `video:seconds:a-request-records-its-seconds`
- **Layers:** unit
- **WHEN** a render is requested with `--seconds` set, and another with none
- **THEN** the first record holds that number and the second holds 5

#### Scenario: a record with none reads as five
- **Key:** `video:seconds:a-record-with-none-reads-as-five`
- **Layers:** unit
- **WHEN** a record written with no `seconds` is read by the session, the offer's quote and `--again`
- **THEN** each reads 5, and the record's bytes are not changed

### Requirement: A video's length is set in its recipe's graph by role

The system SHALL set a pass's length in a recipe's graph through the manifest's roles, never by a node's name: `loop`,
the node that samples, takes the frames of the pass plus one; `kept`, the last trim before the video is made, takes
twice the frames of the pass, plus one for a later segment of a chain; and `unseamed`, which only a recipe that closes a
ring declares, takes the frames of the pass. A pass samples 16 frames for each second it runs.

The graph is pinned, so what a person may choose has to be a value a request sets, as the still and the seed are. A
role names the node whatever the recipe calls it, and a recipe with no ring declares no `unseamed`.

```
  pass of t s:   sampled 16t+1  ─▶ [unseamed 16t, a ring's] ─▶ doubled by RIFE ─▶ kept 32t  (32t+1 for a later segment)
```

#### Scenario: a pass of five seconds keeps what the graph was pinned at
- **Key:** `video:length:a-pass-of-five-seconds-keeps-the-pinned-values`
- **Layers:** unit
- **WHEN** each tracked recipe's graph is patched for a pass of 5 s
- **THEN** `loop` holds 81 frames and `kept` 160, and a loop's `unseamed` holds 80

#### Scenario: a shorter pass follows the roles
- **Key:** `video:length:a-shorter-pass-follows-the-roles`
- **Layers:** unit
- **WHEN** each tracked recipe's graph is patched for a pass of 3 s
- **THEN** `loop` holds 49 frames and `kept` 96, and a loop's `unseamed` holds 48

#### Scenario: a later segment keeps one frame more
- **Key:** `video:length:a-later-segment-keeps-one-frame-more`
- **Layers:** unit
- **WHEN** the graph is patched for a later segment of a pass of 5 s
- **THEN** `kept` holds 161, and no other length differs from the first segment's

### Requirement: A video longer than one pass is a chain of segments

The system SHALL run a video of more than 5 s as ⌈seconds ÷ 5⌉ segments of equal length, in turn, each under the
video's seed and the recipe's graph. The first SHALL start from the still, and each later one from the last frame of the
segment before, read on this machine and uploaded as a still of its own. It SHALL keep each segment's clip as
`<seed>.video-<k>.raw-<n>.mp4` before anything reads it, SHALL finish the video once every segment is kept, and SHALL,
when a session finds some kept, make the first segment not kept. A video of 5 s or less is one pass, kept as
`<seed>.video-<k>.raw.mp4`.

A 14B model samples 5 s as it was trained to, and a longer pass repeats its motion or drifts. A chain keeps a pass to
the card's memory and loses at most one segment to a stop.

```
  still ──▶ segment 1 ──▶ raw-1.mp4 ─┐  its last frame
                                     ▼
                        segment 2 ──▶ raw-2.mp4
  raw-1 + raw-2 without its first frame ──▶ the still's colours ──▶ <seed>.video-<k>.mp4
```

#### Scenario: a later segment starts from the last frame
- **Key:** `video:chain:a-later-segment-starts-from-the-last-frame`
- **Layers:** unit
- **WHEN** a video of 10 s is made
- **THEN** the endpoint is asked for two segments in turn, the second uploaded the first clip's last frame as its still
- **AND** both take the video's seed

#### Scenario: each segment is kept before it is read
- **Key:** `video:chain:each-segment-is-kept-before-it-is-read`
- **Layers:** unit
- **WHEN** the first segment's clip lands
- **THEN** it is on disk as `raw-1` before it is read, and the record stays queued

#### Scenario: a stopped chain resumes
- **Key:** `video:chain:a-stopped-chain-resumes`
- **Layers:** unit
- **WHEN** a session finds `raw-1` of a video of 10 s and no `raw-2`
- **THEN** it asks the endpoint for the second segment alone, from the first clip's last frame

#### Scenario: a failed segment fails the video
- **Key:** `video:chain:a-failed-segment-fails-the-video`
- **Layers:** unit
- **WHEN** the endpoint refuses the second segment's graph
- **THEN** the video's record reads `failed` with the reason, and `raw-1` stays

#### Scenario: a clip of five seconds is one pass
- **Key:** `video:chain:a-clip-of-five-seconds-is-one-pass`
- **Layers:** unit
- **WHEN** a video of 5 s is made
- **THEN** the endpoint is asked once, and its clip is kept as `raw.mp4`
