---
bump: patch
version: v0.99.1
after: []
---

# The Civitai download names its client

The pod's download of a Civitai file sends a named client, so Civitai's storage serves it.

Reading map: [design](design.md) holds the header, where its name is declared and the test, [tasks](tasks.md) its one phase.

## Why

The script a session sends to the pod opens each link with `urllib.request.urlopen` and sets no header, so the request carries the standard library's own client name. Civitai's storage answers that name with 403. Every landing of a Civitai file therefore failed three times and ended its session with nothing rendered, for `summon-cartoon-ill` and for the pixel flow's `core` model, though [the landing requirement](../../specs/model-provisioning/spec.md) says the pod downloads the file.

No test caught it: the script's tests read links to local files, which no header can fail.

## What Changes

- The script's request for a file sends `User-Agent` with the client name this machine's ask already sends.
- `landing_input` in `isekai/boundary/civitai.py` writes that name, `CLIENT`, into the pod's standard input after `FILES`.
- A case in `tests/test_civitai.py` runs the script against a stand-in for Civitai's storage that refuses a request naming no client, and fails before the fix.
- Requirement *A Civitai file lands on the pod at session time by a link that grants one file* (`model-provisioning`): gains one scenario, its text unchanged.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `model-provisioning`: one scenario under *A Civitai file lands on the pod at session time by a link that grants one file*.

## Impact

- Code: `isekai/boundary/civitai.py`.
- Tests: `tests/test_civitai.py`.
- Docs: `isekai/boundary/README.md`, `CHANGELOG.md`.
- No format version moves, no verb or flag changes, and the product is the same for the same inputs.

## Not in this change

- The pod's last line kept in the session record, so a failed landing names its cause in the app.
- The debt cards `0216-S1`, `0216-S2` and `0216-S3`.
- The threat model: the same parties, the same link and the same bytes.
- Any image-frozen file, `config/civitai_models.json`, and any file under `ui/`, `tools/` or `evaluation/`.
- A render on a pod, which is the person's, after the release.
