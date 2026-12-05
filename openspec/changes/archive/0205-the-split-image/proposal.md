---
bump: patch
version: v0.88.15
---

# The split image

The pod image's 5 GB Python layer becomes a layer per dependency group and one for the rest, slimmed and pulled in
parallel; gpunit's `boot.py` replaces `boot.sh`.

Reading map: [design](design.md) holds the groups, the layers and the boot script; [tasks](tasks.md) has the groups
phase and the image phase.

## Why

A cold RunPod host pulls the image at about 1–2 MB/s a layer, and the environment is one 5,074.8 MB layer: one stream
carries it, and a dropped pull loses all of it. On 2026-12-05 a pod was still pulling 137 s after its create; a pull
had already outrun 420 s, so `gpunit.toml`'s `timeout` is 900 s.

The image also carries 468.7 MB of ComfyUI's workflow templates, which a headless pod never serves, and a `boot.sh`
from a gpunit tag older than gpunit's `boot.py`.

## What Changes

- **The groups:** `tools/derive_image_project.py` drops `comfyui-workflow-templates` and emits the dependency groups
  `cuda-a`, `cuda-b`, `cuda-c` and `torch`; `image/pyproject.toml` and `image/uv.lock` are re-derived.
- **The layers:** the `Dockerfile` installs each group on its own `uv sync --locked --no-cache --inexact --only-group`
  line, in order, then the rest with `uv sync --locked --no-cache`.
- **The boot script:** the `Dockerfile` adds gpunit's `boot.py` at its own pinned tag, with its checksum, and the
  entrypoint is `python3` running it, then `--`.
- **Requirement "The image is built only on request, from inputs pinned by digest and a locked environment":** gains
  the scenario `pod-image:build:the-environment-is-layered`.
- **Requirement "A pod makes its own host key and prints its fingerprint":** the scenario
  `pod-image:host-key:each-boot-makes-and-prints-one` reads that the entrypoint is `python3` running gpunit's boot
  script.
- `config/image.json`'s `files`, `README.md` and `docs/pins.md` follow.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pod-image`: the environment is installed in layers; the entrypoint is `python3` running gpunit's boot script.

## Impact

- `tools/derive_image_project.py`, `image/pyproject.toml`, `image/uv.lock`, `Dockerfile`, `config/image.json`,
  `tests/test_infra.py`, `README.md`, `docs/pins.md`.
- The image's files change, so the image needs a rebuild and a proof on a pod before it merges, per
  [D28](../../../docs/decisions.md#d28--the-image-carries-code-the-volume-carries-weights). The person does both
  after converge; no task does ([D7](design.md#d7)).
- Same pixels from the same inputs: no flow, model, prompt or format moves.

## Not in this change

- Registry auth: the package is public, and gpunit sends no credential.
- The environment on the network volume.
- Dropping torchaudio: ComfyUI imports it at startup.
- Lowering `gpunit.toml`'s `timeout`: one pull is too little evidence.
- An image size metric.
