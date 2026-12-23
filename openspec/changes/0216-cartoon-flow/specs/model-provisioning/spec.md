## MODIFIED Requirements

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

## ADDED Requirements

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
