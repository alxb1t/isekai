# Capability: `video`

## Purpose

A video of a finished image: its recipe and models, the free request that queues it, its files beside the render,
and the delete that takes them.

## Requirements

### Requirement: A video recipe is one flat directory pinned by its digest

The system SHALL read a video recipe from `videos/<recipe>/`, which holds `video.json` and `graph.json`, refusing a
manifest key it does not read, a key it lacks and a role whose node the graph lacks. The suite SHALL hold each tracked
recipe to a committed digest, which the changelog carries.

A recipe shapes a paid clip, so what shaped one has to be read back. It is a second thing pinned by its bytes, after
the edit ([D51](../../../docs/decisions.md#d51--an-edit-is-one-flat-directory-pinned-by-its-digest)).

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

#### Scenario: the digest is recorded
- **Key:** `video:recipe:the-digest-is-recorded`
- **Layers:** unit
- **WHEN** the suite reads the changelog
- **THEN** it carries each tracked recipe's committed digest

### Requirement: The video's models have a manifest of their own

The system SHALL declare the video's models in `config/video_models.json`, in the form of the other manifests, derived
by `tools/derive_video_models.py`, which `make drift` runs. It SHALL declare each model file the recipe's graph names
and no other, and `config/models.json` SHALL name none of them.

The pod image holds `config/models.json`, so a model added there costs a rebuild and a metered proof. A file the graph
names and no manifest declares would be missing on a rented pod.

#### Scenario: the graph and the manifest name the same files
- **Key:** `video:models:the-graph-and-the-manifest-name-the-same-files`
- **Layers:** unit
- **WHEN** the recipe's graph is read beside `config/video_models.json`
- **THEN** each model file the graph names is declared, and each declared file is named by the graph
- **AND** `config/models.json` declares none of them

#### Scenario: a rerun is byte identical
- **Key:** `video:models:a-rerun-is-byte-identical`
- **Layers:** unit
- **WHEN** the deriver runs on the digests and sizes the committed manifest holds
- **THEN** it writes the committed bytes

### Requirement: A video's files sit beside its render

The system SHALL keep video `k` of a render's seed in that render's group: the clip `<seed>.video-<k>.mp4`, its record
`<seed>.video-<k>.json` and the pod's clip `<seed>.video-<k>.raw.mp4`. `k` SHALL count per seed, whichever image of the
seed a video is made from. `isekai show` SHALL read these files, and no render listing SHALL count one.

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

#### Scenario: a video is no render
- **Key:** `video:files:a-video-is-no-render`
- **Layers:** unit
- **WHEN** a group holds a video's files beside a render
- **THEN** the rendered seeds are the render's alone

### Requirement: A video is requested from a finished image, free and local

The system SHALL offer `isekai video <image> --prompt <text>`, with `--motion <name>`, `--edited` and `--seed`, where
`<image>` is a render or an edit's image. It SHALL write one record, queued, holding the source and its digest, the
recipe and its digest, the video's size, the prompt, the motion, the edited mark, the seed and when. It SHALL reach no
endpoint, and draw the seed when none is given.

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
yet, half of either side of the image is no multiple of 16, or a video of the same image has the same prompt and seed.
It SHALL hold the last as the record is published, and SHALL refuse, making no directory, an image deleted meanwhile.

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

### Requirement: A failed video waits to be queued again

The system SHALL offer `isekai video --again <video>`, which sets a failed video's record back to queued and drops its
reason and what its run recorded. It SHALL refuse a video in any other state, one whose recipe's digest has changed
since its request, and `--again` beside a request's arguments.

The paid stage is never retried on its own
([D21](../../../docs/decisions.md#d21--retries-follow-what-can-fail)), so a failed clip stays failed, with its reason,
until a person asks again.

#### Scenario: a failed video is queued again
- **Key:** `video:again:a-failed-video-is-queued-again`
- **Layers:** unit
- **WHEN** `--again` names a failed video, which has no clip
- **THEN** its record reads `queued`, with no reason, and its prompt and seed are unchanged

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

### Requirement: A delete takes a video, and every video of what goes

The system SHALL delete, given a video's path, its clip, raw clip and record and nothing else. A discarded render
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
