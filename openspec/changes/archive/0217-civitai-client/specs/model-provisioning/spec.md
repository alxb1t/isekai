## MODIFIED Requirements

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
