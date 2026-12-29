# Capability: `model-provisioning`

## Purpose

Which model artifacts the shipped graph requires, where each comes from, and how its bytes are proven to be the
intended ones before anything loads them. The manifest is the source of truth: every source pinned to an immutable
revision, every artifact carrying a digest, nothing trusted by name.

## Requirements

### Requirement: The manifest declares every artifact the shipped graph requires

The manifest SHALL declare an entry for every model file a render of a tracked flow's graph loads,
including files that no field of the graph names — the annotator checkpoints a preprocessor node
fetches for itself. A graph that requires a file the manifest does not declare MUST fail the suite
offline.

Otherwise the missing file is found on a metered pod. The rule is stated over every tracked flow's
`flows/<id>/graph.json`, because a check against one hand-named graph still passes once that graph is no longer
rendered.

#### Scenario: a model filename named in the graph has a manifest entry
- **Key:** `model-provisioning:manifest-completeness:graph-filename-has-an-entry`
- **Layers:** unit
- **WHEN** the shipped graph names a model file in a node's inputs — a checkpoint, a ControlNet, an
  InstantID file, a detector or a pose estimator
- **THEN** the manifest declares an entry whose destination filename is that file
- **AND** a graph edited to name a file the manifest does not carry fails the check

#### Scenario: a preprocessor's own models are declared even though the graph never names them
- **Key:** `model-provisioning:manifest-completeness:preprocessor-models-are-declared`
- **Layers:** unit
- **WHEN** the graph contains a preprocessor node that downloads model files it exposes no field for
- **THEN** the manifest declares those files, resolved through a tracked mapping from node class to
  required filenames
- **AND** adding such a node without extending the mapping fails the check

### Requirement: Every source is pinned to an immutable revision and a digest

Every entry SHALL name its bytes by a revision that cannot move and by a SHA-256 digest. Where every host
serving an artifact is a mirror, its digest SHALL be the one the artifact's publisher states, not one computed from
a fetched copy. These rules SHALL be enforced where the manifest is read on the pod: the system SHALL refuse,
before any transfer begins and with a message naming the entry, a destination that does not resolve inside the
models root, a source that is not a pinned URL free of whitespace, and an entry declaring no sources at all. The
system SHALL carry the resolved destination through to whatever performs the transfer, rather than have that
component join paths of its own.

A branch is not a pin: one URL returns different bytes on different days, and no record here would show it. Where
no first-party source exists the digest is the whole trust root, and a digest taken from a mirror attests only that
the mirrors agree. A check at commit time constrains the tracked manifest, not one the module is handed, and the
module is what joins a destination onto the filesystem and hands a URL to a transfer; carrying the resolved path
keeps containment in one place.

#### Scenario: no source resolves a mutable ref
- **Key:** `model-provisioning:immutable-pins:no-source-resolves-a-mutable-ref`
- **Layers:** unit
- **WHEN** the manifest's sources are examined
- **THEN** every one addresses an immutable revision
- **AND** a source naming a branch rather than a revision fails the check

#### Scenario: every entry carries a digest
- **Key:** `model-provisioning:immutable-pins:every-entry-carries-a-digest`
- **Layers:** unit
- **WHEN** the manifest's entries are examined
- **THEN** each declares a SHA-256 digest of the file's full contents
- **AND** an entry with a missing or malformed digest fails the check

#### Scenario: an artifact with no first-party source carries an alternate
- **Key:** `model-provisioning:immutable-pins:third-party-artifact-carries-an-alternate`
- **Layers:** unit
- **WHEN** an entry's primary source is a third-party mirror rather than the publisher
- **THEN** the entry declares at least one additional source for the same digest
- **AND** every source is accepted only by that digest

#### Scenario: an artifact its publisher does not host is pinned to the publisher's stated digest
- **Key:** `model-provisioning:immutable-pins:mirrored-artifact-pins-the-published-digest`
- **Layers:** unit
- **WHEN** an entry is served only by mirrors, none of them the publisher
- **THEN** its declared digest equals the one the publisher states for that artifact, checked offline in the suite
- **AND** that digest is read from the publisher's own machine-readable record when the manifest is derived, not
  transcribed by hand

#### Scenario: a destination that escapes the models root is refused
- **Key:** `model-provisioning:immutable-pins:an-escaping-destination-is-refused`
- **Layers:** unit
- **WHEN** an entry names a destination that is absolute, or that resolves outside the models root
- **THEN** provisioning refuses before any transfer, naming the entry and the destination
- **AND** the destination handed to the transfer is the already-resolved path

#### Scenario: a source that is not a pinned URL is refused at the point of use
- **Key:** `model-provisioning:immutable-pins:a-malformed-source-is-refused-at-runtime`
- **Layers:** unit
- **WHEN** an entry declares a source that is not a pinned URL, or that contains whitespace
- **THEN** provisioning refuses before any transfer, naming the entry and the source
- **AND** the transfer receives the sources as a list rather than as a string it must split

#### Scenario: an entry declaring no sources is refused
- **Key:** `model-provisioning:immutable-pins:an-entry-with-no-sources-is-refused`
- **Layers:** unit
- **WHEN** an entry declares an empty list of sources
- **THEN** provisioning refuses with a message saying that no source was declared for that destination
- **AND** it does not report that every source was rejected

### Requirement: Bytes are verified before they are trusted

Provisioning SHALL compute each file's digest and compare it to the manifest before that file is
usable, whether it was just downloaded or was already on the volume.

Verification only on the download path leaves a warm volume unchecked for good, and that is the case the digest
exists for.

#### Scenario: contents that do not match the declared digest are rejected
- **Key:** `model-provisioning:byte-verification:mismatched-bytes-are-rejected`
- **Layers:** unit
- **WHEN** a file's computed digest differs from the digest declared for it
- **THEN** verification fails and provisioning stops with a non-zero exit
- **AND** the failure names the file, the expected digest and the computed one

#### Scenario: a file already present is verified rather than skipped
- **Key:** `model-provisioning:byte-verification:a-present-file-is-verified-not-skipped`
- **Layers:** unit
- **WHEN** provisioning encounters a file that already exists at its destination
- **THEN** its digest is computed and compared before it is treated as present
- **AND** a file whose bytes were replaced out of band is caught rather than accepted by name

#### Scenario: a failed download never lands under its final name
- **Key:** `model-provisioning:byte-verification:a-failed-download-never-lands`
- **Layers:** unit
- **WHEN** a download is interrupted or its bytes fail verification
- **THEN** nothing appears at the destination filename
- **AND** a later run sees the file as absent

#### Scenario: an existing file that fails verification is left on disk
- **Key:** `model-provisioning:byte-verification:a-present-file-that-fails-is-not-deleted`
- **Layers:** unit
- **WHEN** a file that was already present fails verification
- **THEN** provisioning stops without removing it
- **AND** the file survives for inspection

### Requirement: A source is checked before a large transfer begins

Where a source publishes the digest of what it will serve, provisioning SHALL compare that published
digest against the manifest before transferring the file.

A multi-gigabyte download that ends in a mismatch costs the same as one that ends in success.

#### Scenario: a published digest that disagrees with the manifest aborts before transfer
- **Key:** `model-provisioning:preflight:published-digest-mismatch-aborts-before-transfer`
- **Layers:** unit
- **WHEN** a source advertises a digest for the file it would serve, and that digest differs from
  the manifest's
- **THEN** provisioning rejects the source without transferring the file
- **AND** the next declared source for that entry is tried

#### Scenario: the published digest is read from the source's answer
- **Key:** `model-provisioning:preflight:the-published-digest-is-read-from-the-sources-answer`
- **Layers:** unit
- **WHEN** a source answers the check with a redirect that carries the digest of the file it would serve
- **THEN** that digest is the one compared with the manifest's
- **AND** a source that publishes none, or one that is not a digest, is verified after the transfer instead

### Requirement: A transfer that fails advances to the next declared source

Provisioning SHALL try an entry's sources in the manifest's order and abort only when every one of them has
failed. It SHALL try a transfer that breaks off again from the same source, three attempts in all. A source has
failed when its third attempt breaks off, at once when it answers with a client error, or at once when the bytes it
served fail verification.

An alternate that is never reached buys no availability: a mirror that has gone away is the failure it exists for.
A dropped connection is transient, and an entry with one source has no alternate to fall to. A client error — a
file gone, a request refused — and bytes that do not verify would fail the same way again
([D21](../../../docs/decisions.md#d21--retries-follow-what-can-fail)).

```
source ──▶ transfer ── breaks off, attempts left ──▶ wait ──▶ transfer again
              │
              ├── breaks off a third time ─┐
              ├── answers a client error ──┤
              ├── bytes do not verify ─────┴──▶ next source ── none left ──▶ abort
              └── bytes verify ──▶ land
```

#### Scenario: the plan carries every source that survives the pre-flight
- **Key:** `model-provisioning:source-fallback:the-plan-carries-every-surviving-source`
- **Layers:** unit
- **WHEN** an entry is absent and more than one of its sources survives the pre-flight
- **THEN** provisioning offers all of them, in the manifest's order
- **AND** a source the pre-flight rejected is not among them

#### Scenario: a failed transfer advances to the next source
- **Key:** `model-provisioning:source-fallback:a-failed-transfer-advances-to-the-next-source`
- **Layers:** unit
- **WHEN** a source has failed
- **THEN** provisioning moves on to the next source for that entry
- **AND** the run aborts only once every source for the entry has failed

#### Scenario: a broken transfer is tried again from the same source
- **Key:** `model-provisioning:source-fallback:a-broken-transfer-is-tried-again`
- **Layers:** unit
- **WHEN** a transfer breaks off before its source's third attempt
- **THEN** provisioning waits and transfers from the same source again
- **AND** the entry lands when a later attempt serves bytes that verify

#### Scenario: a source that answers a client error is not tried again
- **Key:** `model-provisioning:source-fallback:a-refusing-source-is-not-tried-again`
- **Layers:** unit
- **WHEN** a source answers a transfer with a client error, as a 404
- **THEN** provisioning moves on to the next source without waiting
- **AND** that source is asked once

### Requirement: A provisioning failure leaves the pod reachable

When provisioning aborts — preparing the models namespace or fetching into it — the pod SHALL stay up with its
SSH daemon running rather than terminating. The hold SHALL be bounded, shorter than the session's spending ceiling
allows, SHALL end in the pod stopping itself, and the failure SHALL be legible from outside the container's log.

```
provisioning fails ──▶ hold: SSH up, inference server not started, marker written off the volume
                          │
                          └── window ends ──▶ the pod stops itself
```

The abort policy leaves a mismatched file on disk for a person to inspect, which holds only if they can get in: an
entrypoint that exits takes its daemon with it and dies again on every boot. A pod holding open reports as running
and healthy while it bills, so an unbounded hold outlasts the spending ceiling; a hold whose end did not stop the
pod would restart with the container and hold again. Its exit is what stops it: gpunit's boot stops the pod when its
command ends.

#### Scenario: a provisioning abort holds the pod open instead of stopping it
- **Key:** `model-provisioning:reachability:a-provisioning-abort-holds-the-pod-open`
- **Layers:** unit
- **WHEN** the pod entrypoint's provisioning step exits non-zero
- **THEN** the entrypoint reports the failure and holds in the foreground with the SSH daemon alive
- **AND** the inference server is not started, and nothing on the volume is removed

#### Scenario: preparing the namespace is held open the same way fetching is
- **Key:** `model-provisioning:reachability:namespace-setup-is-held-open-too`
- **Layers:** unit
- **WHEN** preparing the models namespace fails before any artifact is fetched
- **THEN** the entrypoint reports the failure and holds the pod open exactly as a fetch failure does
- **AND** no step of preparing the namespace can terminate the entrypoint

#### Scenario: the hold is bounded and leaves a marker outside the log
- **Key:** `model-provisioning:reachability:the-hold-is-bounded-and-marked`
- **Layers:** unit
- **WHEN** the entrypoint holds the pod open after a provisioning failure
- **THEN** the hold ends by the entrypoint exiting, which stops the pod, within a stated window shorter than the
  session's spending ceiling allows
- **AND** a marker recording the failure is written where the failure cannot have made it unwritable
- **AND** the marker is not written onto the volume

#### Scenario: the pod refuses to provision onto anything but its network volume
- **Key:** `model-provisioning:reachability:provisioning-requires-the-network-volume`
- **Layers:** unit
- **WHEN** the pod is created without the network volume it expects, or the models namespace would be prepared
  somewhere that is not that volume
- **THEN** no session is opened unless the session's spec declares a window volume, by its size and its ceiling
- **AND** the entrypoint refuses before preparing the namespace if what it finds is not that volume
- **AND** the entrypoint is told which volume to expect, as `GPUNIT_VOLUME_ID`, rather than inferring it

#### Scenario: the window volume clears the capacity floor
- **Key:** `model-provisioning:reachability:the-window-volume-clears-the-floor`
- **Layers:** unit
- **WHEN** the session's spec is read
- **THEN** its window volume's size, in decimal bytes, is at least the entrypoint's capacity floor

### Requirement: Model artifacts resolve inside the project's own namespace

Every artifact this project provisions SHALL resolve within a directory tree belonging to this
project, including artifacts a custom node downloads for itself. A node that fetches its own models SHALL be
bound to the manifest by name rather than by a naming convention.

Files written outside that tree land on storage that does not survive the pod, so they are re-fetched during
metered renders and never verified against the manifest. A rule matching how a class is spelled binds the nodes
spelled that way and silently passes the rest.

#### Scenario: annotator checkpoints resolve onto the project's models tree
- **Key:** `model-provisioning:namespace:annotator-checkpoints-resolve-onto-the-models-tree`
- **Layers:** unit
- **WHEN** the pod's configuration is examined
- **THEN** the preprocessor pack's checkpoint directory is set to a path inside the project's models
  tree
- **AND** a configuration that leaves it at the pack's own default fails the check

#### Scenario: every self-fetching node in the graph is bound to the manifest by name
- **Key:** `model-provisioning:namespace:self-fetching-nodes-are-bound-by-name`
- **Layers:** unit
- **WHEN** the shipped graph is examined against the set of node classes known to fetch their own
  models
- **THEN** every such class present in the graph has its artifacts declared in the manifest, and a
  class in the graph that is absent from that set fails the check
- **AND** membership is by name, not by how a class is spelled

### Requirement: Manifest derivation is shared and each manifest stays byte-identical

The system SHALL derive every manifest through one shared module carrying the entry types and both
digest strategies — reading a published digest where the artifact is stored as a large file, and
hashing the bytes where it is small enough to fetch — and each deriver SHALL continue to produce output
that is byte-identical on a re-run. A deriver that hashes fetched bytes SHALL digest the artifact
itself and nothing else: it SHALL refuse a response whose body is shorter than the length that response
declares, and SHALL require the identity content coding.

One module means no two entry shapes share a name. The byte-identical rule makes any change to a deriver
checkable: re-run it, and any difference is the change's. A digest of whatever arrived is a real SHA-256, written
to a tracked file, that later refuses the correct artifact. A dropped connection returns a truncated body without
complaint, which the length check catches; a request naming no coding may be answered compressed, which only the
identity coding prevents, because a coded response declares its coded length.

#### Scenario: the entry type is declared once
- **Key:** `model-provisioning:derivation:entry-type-has-one-definition`
- **Layers:** unit
- **WHEN** the derivers are loaded
- **THEN** each takes its manifest entry type from the shared module
- **AND** no deriver declares a competing type under the same name

#### Scenario: both digest strategies are available to every deriver
- **Key:** `model-provisioning:derivation:both-digest-strategies-are-shared`
- **Layers:** unit
- **WHEN** an artifact is not stored as a large file and so publishes no digest to read
- **THEN** its digest is obtained by fetching and hashing the bytes
- **AND** that strategy is the same one every deriver reaches for

#### Scenario: re-deriving leaves every manifest unchanged
- **Key:** `model-provisioning:derivation:rerun-is-byte-identical`
- **Layers:** unit
- **WHEN** a deriver is re-run against unchanged upstream state
- **THEN** its manifest file is byte-identical to the committed one
- **AND** any difference is surfaced as a change to be reviewed rather than applied silently

#### Scenario: a truncated response is refused rather than digested
- **Key:** `model-provisioning:derivation:a-truncated-fetch-is-refused`
- **Layers:** unit
- **WHEN** a deriver fetches an artifact and the body it receives is shorter than the declared length
- **THEN** the derivation fails naming the shortfall
- **AND** no digest is computed over the partial body

#### Scenario: a fetched digest is of the artifact and not of a transfer encoding
- **Key:** `model-provisioning:derivation:fetched-digest-demands-identity-encoding`
- **Layers:** unit
- **WHEN** a deriver digests an artifact by fetching and hashing its bytes
- **THEN** the request declares that only the identity coding is acceptable
- **AND** a compressed response is never hashed in place of the artifact

### Requirement: The tag vocabulary and the model it indexes are provisioned from one manifest

The system SHALL declare the tag list the pipeline fills sheets from as a pinned, digested artifact in
its own manifest, and SHALL provision and verify it exactly as every other model artifact is. Where a
build loads the model that tag list is the output layer of, the manifest SHALL pin that model beside
it, at the same revision, and a consumer SHALL verify both before its first use.

A pinned tag list lets a fresh clone fill a sheet, and swapping the vocabulary means pointing one manifest
elsewhere, not changing code. The list and the tagger are one artifact in two files: row N of the list names output
N of the model, so a pair from two revisions mislabels every tag, silently
([D7](../../../docs/decisions.md#d7--wd14-is-one-artifact-in-two-files)). The model is pinned only where a build
loads it, because a vocabulary no loaded model indexes outlives any particular tagger.

#### Scenario: the vocabulary has a pinned, digested entry
- **Key:** `model-provisioning:vocabulary:entry-is-pinned-and-digested`
- **Layers:** unit
- **WHEN** the vocabulary manifest is read
- **THEN** every entry carries a destination, a digest, a byte count and at least one source
- **AND** no source resolves a mutable reference

#### Scenario: the vocabulary manifest is separate from the graph's and the scorer's
- **Key:** `model-provisioning:vocabulary:manifest-is-its-own-file`
- **Layers:** unit
- **WHEN** every provisioning manifest is read
- **THEN** no destination the vocabulary manifest declares appears in any other
- **AND** each manifest continues to answer one question about one consumer

#### Scenario: the label index and the model it indexes are pinned to one revision
- **Key:** `model-provisioning:vocabulary:label-index-and-model-share-a-revision`
- **Layers:** unit
- **WHEN** the vocabulary manifest declares both the tag list and the model it is the output layer of
- **THEN** both entries resolve the same immutable revision of the same publisher's repository
- **AND** a pair naming two revisions fails the check rather than being provisioned

#### Scenario: the shipped driver fetches the vocabulary from its own manifest
- **Key:** `model-provisioning:vocabulary:driver-provisions-the-manifest`
- **Layers:** unit
- **WHEN** `fetch` is pointed at the vocabulary manifest
- **THEN** it lands every entry that manifest declares
- **AND** it does so through the same command every other artifact is provisioned by

#### Scenario: an unprovisioned vocabulary refuses naming that command
- **Key:** `model-provisioning:vocabulary:absent-vocabulary-names-the-command`
- **Layers:** unit
- **WHEN** a stage reads the vocabulary and the artifact has not been provisioned
- **THEN** the read is refused rather than raising a file error
- **AND** the message names the command that would provision it

#### Scenario: an artifact the manifest does not declare is refused
- **Key:** `model-provisioning:vocabulary:an-undeclared-artifact-is-refused`
- **Layers:** unit
- **WHEN** a caller asks a manifest for an artifact it does not declare
- **THEN** the command refuses naming the artifact and the manifest it searched

### Requirement: The reader's files are provisioned from their own manifest, keyed by the model the caption config names

The system SHALL declare the reader's model and projector files as pinned, digested entries in a manifest
of their own, derived like every other manifest, and SHALL name, for each model the caption config may name, which
entry is its model file and which its projector. Provisioning SHALL fetch and verify that manifest's entries
exactly as it does every other's.

A manifest makes the reader's files fetchable by the same command as every other artifact, and gives the pre-call
check one place to read the pins from
([D6](../../../docs/decisions.md#d6--ollama-at-a-fixed-local-address-on-a-checked-model)).

#### Scenario: the reader's manifest pins both files of each model
- **Key:** `model-provisioning:reader:each-model-names-its-model-and-projector`
- **Layers:** unit
- **WHEN** the reader's manifest is read
- **THEN** every entry carries a destination, a digest, a byte count and a source at an immutable revision
- **AND** every model it names points at exactly one model file and one projector file among its entries

#### Scenario: the model the caption config names is pinned
- **Key:** `model-provisioning:reader:the-caption-model-is-pinned`
- **Layers:** unit
- **WHEN** the suite runs
- **THEN** the model the caption config names has an entry in the reader's manifest

#### Scenario: the shipped driver provisions the reader's manifest
- **Key:** `model-provisioning:reader:driver-provisions-the-manifest`
- **Layers:** unit
- **WHEN** `fetch` is pointed at the reader's manifest
- **THEN** it lands every entry that manifest declares, verified by digest

### Requirement: A zip entry's members are unpacked and each verified

The system SHALL let a manifest entry declare `unpack`, a list of members, each with its name in the archive, its
destination, its digest and its size. It SHALL verify the archive against its digest before it reads a member, and SHALL
write each member to its declared destination alone, never to a name the archive supplies, through a `.partial` that
is renamed only once the member's digest verifies. It SHALL read no more bytes of a member than its declared size.
It SHALL keep the archive, so that a member gone from the models directory is unpacked again with no transfer, and
SHALL refuse a member the archive lacks and a destination that does not resolve inside the models directory. It SHALL
resolve a member's destination only against the member's own digest.

The archive's names are the publisher's, and a name such as `../x` must never decide where a byte lands. A digest of
the archive says the members are the pinned ones, and a digest of each member says the unpacked file is still the one.

#### Scenario: a verified archive lands its members
- **Key:** `model-provisioning:unpack:a-verified-archive-lands-its-members`
- **Layers:** unit
- **WHEN** an entry for a zip with two declared members is fetched through a fake source
- **THEN** the archive and each member are at their destinations, each hashing to its declared digest

#### Scenario: the archive names no destination
- **Key:** `model-provisioning:unpack:the-archive-names-no-destination`
- **Layers:** unit
- **WHEN** a zip holds a member named `../escape.onnx` beside the declared one
- **THEN** only the declared destinations are written, and no file lies outside the models directory

#### Scenario: a member that does not verify is removed and refused
- **Key:** `model-provisioning:unpack:a-member-that-does-not-verify-is-removed-and-refused`
- **Layers:** unit
- **WHEN** a member's bytes differ from its declared digest
- **THEN** the unpack is refused naming the member and both digests
- **AND** neither the `.partial` nor the destination remains

#### Scenario: a member past its size is refused
- **Key:** `model-provisioning:unpack:a-member-past-its-size-is-refused`
- **Layers:** unit
- **WHEN** a member holds more bytes than its declared size
- **THEN** the unpack is refused, and no more than the declared size plus one byte was read

#### Scenario: a gone member is unpacked with no transfer
- **Key:** `model-provisioning:unpack:a-gone-member-is-unpacked-with-no-transfer`
- **Layers:** unit
- **WHEN** the archive is present and verified and one member's file is gone
- **THEN** a fetch writes that member from the archive and makes no transfer

#### Scenario: a member the archive lacks is refused
- **Key:** `model-provisioning:unpack:a-member-the-archive-lacks-is-refused`
- **Layers:** unit
- **WHEN** an entry declares a member the zip does not hold
- **THEN** the fetch is refused naming that member

#### Scenario: a present member with other bytes stops the fetch before a transfer
- **Key:** `model-provisioning:unpack:a-present-member-with-other-bytes-stops-the-fetch`
- **Layers:** unit
- **WHEN** a member's destination holds a file that does not hash to its digest
- **THEN** the fetch stops before any transfer, naming the file, and leaves it where it is

#### Scenario: a member resolves only when its digest verifies
- **Key:** `model-provisioning:unpack:a-member-resolves-only-when-its-digest-verifies`
- **Layers:** unit
- **WHEN** a member's destination is resolved, and then its file is changed
- **THEN** the first resolves to its path, and the second is refused by the digest check

### Requirement: The placement models are one manifest, fetched by setup

The repository SHALL keep the models that propose a placement's pairs in `config/placement.json`: the pose detector,
the pose estimator and the segmenter's archive, each at an immutable revision with its digest and size, and the
archive's encoder and decoder as its members. `make setup` SHALL fetch it and `make drift` SHALL re-derive it. The
pose detector SHALL be the file `config/models.json` already pins for the pod, byte for byte. CI SHALL declare these
models absent by `ISEKAI_PLACEMENT=absent`, a check that reads them SHALL skip under that declaration alone, and
anywhere else SHALL fail naming the fetch.

The tagger's vocabulary is the precedent: one manifest for one question, fetched by setup, and the gate never fetches.

#### Scenario: every source is pinned and every entry digested
- **Key:** `model-provisioning:placement:every-source-is-pinned-and-every-entry-digested`
- **Layers:** unit
- **WHEN** the placement manifest is read
- **THEN** each source addresses a 40-hex revision, each entry has a 64-hex digest and a size, and each member has both

#### Scenario: the detector is the pod's pin
- **Key:** `model-provisioning:placement:the-detector-is-the-pods-pin`
- **Layers:** unit
- **WHEN** the placement manifest's detector and the render manifest's `yolox_l.onnx` are compared
- **THEN** their digests, sizes and primary sources are equal

#### Scenario: the archive declares its encoder and decoder
- **Key:** `model-provisioning:placement:the-archive-declares-its-encoder-and-decoder`
- **Layers:** unit
- **WHEN** the segmenter's entry is read
- **THEN** its members land at `sam2/encoder.onnx` and `sam2/decoder.onnx`, inside the models directory

#### Scenario: a check that reads the models skips only under the declaration
- **Key:** `model-provisioning:placement:a-check-that-reads-the-models-skips-only-under-the-declaration`
- **Layers:** unit
- **WHEN** a model file is absent, with `ISEKAI_PLACEMENT=absent` and then without it
- **THEN** the first skips and the second fails naming the fetch

#### Scenario: setup and drift carry the manifest
- **Key:** `model-provisioning:placement:setup-and-drift-carry-the-manifest`
- **Layers:** unit
- **WHEN** the Makefile is read
- **THEN** `setup` fetches `config/placement.json`, `drift` runs its deriver, and `gate` names neither

### Requirement: The manifest declares every model a flow's choices name, and the fetcher classifies the loader

The system SHALL declare in the models manifest each checkpoint and LoRA that a flow's model choices name and that is
not a Civitai file, each with two pinned sources and its digest, and SHALL classify the `LoraLoader` node, as a node
that names its file in its own inputs, among the node classes the fetcher knows. A graph holding a node class that is
not classified SHALL fail the suite.

A choice's file is named by the manifest of the flow and not by its graph, so a gate that read the graph alone would
pass a flow whose second choice has nothing to load. A LoRA names its file in its own inputs, as a checkpoint does, so
the classification holds it without an extra file. A Civitai file is declared in its own manifest, which a pod reads at
session time and not at boot
([D80](../../../docs/decisions.md#d80--a-civitai-file-lands-at-session-time-by-a-link-that-grants-one-file)).

#### Scenario: the loader is classified
- **Key:** `model-provisioning:loras:the-loader-is-classified`
- **Layers:** unit
- **WHEN** a graph holding a `LoraLoader` node is checked against the fetcher's classification
- **THEN** no node class is unclassified
- **AND** the file the node names is checked against the manifest

#### Scenario: a LoRA a choice names has two sources
- **Key:** `model-provisioning:loras:a-lora-a-choice-names-has-two-sources`
- **Layers:** unit
- **WHEN** the models manifest's entries for the LoRAs the flows' choices name, but the Civitai files, are read
- **THEN** each holds two sources at pinned revisions and a digest

#### Scenario: every file a choice names is in the manifest
- **Key:** `model-provisioning:loras:every-file-a-choice-names-is-in-the-manifest`
- **Layers:** unit
- **WHEN** a tracked flow's choices are read
- **THEN** each checkpoint and LoRA a choice names has an entry in the models manifest or the Civitai manifest
- **AND** its digest equals the flow's own for that file

### Requirement: A checkpoint a choice names has two pinned sources and its digest

The system SHALL declare in the models manifest the checkpoint of each flow's model choice that names one beyond the
base's, each with two sources at pinned revisions, its digest and its size. A source that is not at a pinned revision,
or an entry with fewer than two sources, SHALL fail the suite, and a checkpoint beyond the base that no flow's choice
names SHALL fail it too.

A choice's checkpoint is fetched by the pod at boot from this manifest and from no other place, so an entry with one
source is a render that fails when that mirror goes. The digest is the one the checkpoint's publisher lists, read from
each mirror, so either source yields the same bytes. The deriver's own entry is written to match, and the weekly drift
run is what holds the two equal
([D8](../../../docs/decisions.md#d8--the-base)).

#### Scenario: the pixel checkpoint has two sources and its digest
- **Key:** `model-provisioning:checkpoints:a-checkpoint-a-choice-names-has-two-sources`
- **Layers:** unit
- **WHEN** the manifest's entry for the pixel flow's checkpoint is read
- **THEN** it holds two sources, each at a revision of forty hex digits
- **AND** it holds the digest and the size the checkpoint's publisher lists

#### Scenario: a checkpoint no flow names is refused
- **Key:** `model-provisioning:checkpoints:a-checkpoint-no-flow-names-is-refused`
- **Layers:** unit
- **WHEN** the manifest declares a checkpoint beyond the base that no tracked flow's model choice names
- **THEN** the suite fails naming the checkpoint

### Requirement: A Civitai file is declared with its digest and size, and held to the flows that name it

The system SHALL declare in `config/civitai_models.json` each file a flow's model choice names that comes from Civitai,
with its destination, digest, size, and Civitai's version and file ids, SHALL refuse at load an entry it cannot read,
and SHALL hold every checkpoint and LoRA a tracked flow's choices name to the models manifest or to this one, never
both, and to the flow's own `models` by digest.

A Civitai link lives for hours, so it cannot sit in a manifest the image carries; the pinned entry is what the pod
checks the bytes against when the file lands
([D80](../../../docs/decisions.md#d80--a-civitai-file-lands-at-session-time-by-a-link-that-grants-one-file)).
A file in both manifests would be fetched at boot from one and landed at session time from the other, so the gate
refuses it.

#### Scenario: the manifest is read
- **Key:** `model-provisioning:civitai:the-manifest-is-read`
- **Layers:** unit
- **WHEN** `config/civitai_models.json` is loaded
- **THEN** each entry holds a destination, a digest of sixty-four hex digits, a size, a version id and a file id

#### Scenario: an entry that cannot be read is refused
- **Key:** `model-provisioning:civitai:an-entry-that-cannot-be-read-is-refused`
- **Layers:** unit
- **WHEN** an entry lacks a key, carries a key the build does not read, repeats a destination, or holds a destination
  outside `loras/` and `checkpoints/`, a digest that is not hex or a size that is not a whole number
- **THEN** loading is refused naming the file and the entry

#### Scenario: a file a choice names is held to a manifest and to its flow
- **Key:** `model-provisioning:civitai:a-file-a-choice-names-is-held-to-a-manifest-and-its-flow`
- **Layers:** unit
- **WHEN** a tracked flow's choices and graph are read
- **THEN** each checkpoint and LoRA they name is declared by the models manifest or the Civitai manifest
- **AND** the flow's `models` hold it with the digest that manifest declares

#### Scenario: no file is declared in both manifests
- **Key:** `model-provisioning:civitai:no-file-is-declared-in-both-manifests`
- **Layers:** unit
- **WHEN** the models manifest and the Civitai manifest are read
- **THEN** no destination is in both

### Requirement: A Civitai file lands on the pod at session time by a link that grants one file

The system SHALL, for each Civitai file a render session's queued choices name, ask Civitai from this machine for a
download link with the key `CIVITAI_API_KEY` names, take the redirect's address without following it, and refuse a link
that is not https, that holds the key or that points at civitai.com itself; SHALL send the pod over the session's SSH,
on standard input, a script of the standard library and a line a file of destination, digest, size and link; and SHALL
have the pod skip a file it holds with that digest, else download it beside its place, hash it and move it in only
when the digest matches. It SHALL
send the key to no pod, command line or log, SHALL try the landing three times when a try fails in transfer and once
when a try ends as a digest or size mismatch, print the pod's lines in printable characters alone and no link, and end
the session before any render when no try lands the files.

```
this machine   key ─▶ Civitai ─▶ link for one file ──── SSH, standard input ────▶ pod
pod            link ─▶ <dest>.partial ─▶ sha256 ─▶ <dest>
```

A link is a grant for one file and not a credential, so only links cross to a machine whose operator can read its memory
([D80](../../../docs/decisions.md#d80--a-civitai-file-lands-at-session-time-by-a-link-that-grants-one-file)).
The digest is checked on the pod, so a withdrawn or swapped file lands nothing. A try that ends as a mismatch is not
tried again, since the same bytes would fail the same way; a body that ends short of its size is a failed transfer, and
is tried again. A link that points at Civitai's own pages and not at storage is no grant, so a key Civitai sends to its
login page is refused before a pod is rented.

#### Scenario: a link is asked with the key and not followed
- **Key:** `model-provisioning:landing:a-link-is-asked-with-the-key-and-not-followed`
- **Layers:** unit
- **WHEN** a link is asked for a Civitai file
- **THEN** Civitai's download address for the file's version is asked once, with the key
- **AND** the redirect's address is the link and no second request is made

#### Scenario: a link that is no grant is refused
- **Key:** `model-provisioning:landing:a-link-that-is-no-grant-is-refused`
- **Layers:** unit
- **WHEN** the answer holds no redirect, or a link that is not https, holds the key or points at civitai.com itself
- **THEN** the ask is refused naming the file, and the refusal holds no key

#### Scenario: a refused key or a withdrawn file is refused naming the file
- **Key:** `model-provisioning:landing:a-refused-key-or-a-withdrawn-file-is-refused-naming-the-file`
- **Layers:** unit
- **WHEN** Civitai answers a file's ask with a status for a refused key, a missing file or any other failure
- **THEN** the ask is refused naming the file and the status
- **AND** the refusal holds no key

#### Scenario: the pod is sent links and never the key
- **Key:** `model-provisioning:landing:the-pod-is-sent-links-and-never-the-key`
- **Layers:** unit
- **WHEN** Civitai files are landed over the session's SSH
- **THEN** standard input holds the script and a line a file with its destination, digest, size and link
- **AND** the command line holds no link, and neither it nor the input holds the key

#### Scenario: a file the pod holds is skipped
- **Key:** `model-provisioning:landing:a-file-the-pod-holds-is-skipped`
- **Layers:** unit
- **WHEN** the script runs with a file already at its destination under the line's digest
- **THEN** nothing is downloaded for it

#### Scenario: a file is landed beside its place and moved in by its digest
- **Key:** `model-provisioning:landing:a-file-is-landed-beside-its-place-and-moved-in`
- **Layers:** unit
- **WHEN** the script runs with a file the destination lacks
- **THEN** it is downloaded to a partial file beside the destination and hashed
- **AND** it is moved in when its digest equals the line's

#### Scenario: a digest that does not match lands nothing
- **Key:** `model-provisioning:landing:a-digest-that-does-not-match-lands-nothing`
- **Layers:** unit
- **WHEN** the script downloads bytes whose digest differs from the line's
- **THEN** no file is at the destination and no partial file is left
- **AND** the script exits non-zero

#### Scenario: a failed try is tried again and three end the session
- **Key:** `model-provisioning:landing:a-failed-try-is-tried-again-and-three-end-the-session`
- **Layers:** unit
- **WHEN** a try of the landing fails in transfer, exiting non-zero but not as a digest or size mismatch
- **THEN** it is tried again, and after three failed tries the landing is refused
- **AND** the refusal names no link

#### Scenario: bytes that are not the manifest's end the landing on the first try
- **Key:** `model-provisioning:landing:bytes-that-are-not-the-manifests-end-the-landing-at-once`
- **Layers:** unit
- **WHEN** a try of the landing exits as a digest or size mismatch
- **THEN** it is not tried again
- **AND** the landing is refused at once, with a refusal naming `config/civitai_models.json`
- **AND** the refusal names no link

#### Scenario: the pod's lines are printed in printable characters and hide the link
- **Key:** `model-provisioning:landing:the-pods-lines-are-printable-and-hide-the-link`
- **Layers:** unit
- **WHEN** the pod writes a line holding control characters or a link
- **THEN** the line is said with its printable characters alone
- **AND** the link in it is said as `<link>`

#### Scenario: the download names its client
- **Key:** `model-provisioning:landing:the-download-names-its-client`
- **Layers:** unit
- **WHEN** the script downloads a file from a storage that refuses a request naming no client of its own
- **THEN** the request carries the client name this machine's ask sends
- **AND** the file is landed
