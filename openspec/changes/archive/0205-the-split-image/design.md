# The split image — design

How the image's environment becomes ordered layers, what leaves it, and how the boot script moves to `boot.py`.
Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

- **One layer holds the environment:** `Dockerfile:47` runs `RUN uv sync --locked --project /opt/isekai/image`, with no
  `--no-cache`. Its layer is 5,074.8 MB compressed, of a 5.51 GB image.
- **The deriver writes the project:** `tools/derive_image_project.py` builds `image/pyproject.toml` from `PINS`, then
  ComfyUI's and controlnet_aux's `requirements.txt`, less `DROPPED`, and runs `uv lock`. `render()` (`:153-190`) emits
  no `[dependency-groups]`. `make drift` fails on a hand edit.
- **The wheels:** the 14 `nvidia-*-cu12` are 2.863 GB (cudnn 707 MB, cublas 594 MB, nccl 322 MB, cusparse 288 MB,
  cusparselt 287 MB, cusolver 268 MB, cufft 193 MB); triton 156 MB; torch 889 MB; the `comfyui-workflow-templates`
  family 468.7 MB. In `image/uv.lock` cudnn depends on cublas (`:1072-1076`), and torch on all 14 and triton (`:1776`).
- **The templates:** ComfyUI catches a missing `comfyui-workflow-templates` at import, logs an `ERROR` block and serves
  no `/templates` route. isekai calls only `/prompt`, `/history`, `/view` and `/system_stats`
  (`isekai/boundary/comfy/client.py:62-97`).
- **The boot script:** `Dockerfile:82-91` adds gpunit `v0.7.0`'s `boot.sh`. gpunit ships `boot.py` from `v0.8.0` on,
  and `boot.sh` no longer. `boot.py` at `v0.12.0` hashes
  `393349c15207ac257ae708eb516d2b92949354a10811c9688fcefd33cf71fd33`. It needs `python3` ≥ 3.10, `openssh-server`
  and `ca-certificates`. The image has no apt `python3`: `python3` on `PATH` is uv's venv, 3.12 (`Dockerfile:44-46`).
- **The gate:** `tests/test_infra.py:565-591` wants `--locked` on every `uv sync` line and the substring
  `uv sync --locked`; `:769-834` holds the boot script; `tools/image_record.py:23-30` reads only a plain `COPY` and a
  checksummed `ADD`; `tests/test_spec_prose.py` refuses a `v0.N` tag in a `Dockerfile` comment.

## Goals / Non-Goals

- **Goals:** no environment layer much above 1 GB; the least-changing layers first; the templates out; `boot.py` as
  the entrypoint; the gate holding the layers.
- **Non-Goals:** the rebuild and the pod proof, which are the person's ([D7](#d7)); registry auth; dropping
  torchaudio, which ComfyUI imports at startup; the environment on the network volume.

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | every `uv sync` reads `uv sync --locked --no-cache …` | uv's cache stays out of the layers (Q10) | `UV_LINK_MODE` alone, which leaves the cache in the layer |
| [D2](#d2) | `comfyui-workflow-templates` joins `DROPPED` | ComfyUI tolerates its absence; isekai calls no template (Q11) | an override dropping only the `-media-*`, which `render()` would have to grow |
| [D3](#d3) | a `GROUPS` constant in the deriver; `render()` emits it as `[dependency-groups]` | the groups are derived like the rest of the project, and `make drift` holds them (Q12) | groups written by hand into `image/pyproject.toml`, which `make drift` refuses |
| [D4](#d4) | one `RUN` per group, in `GROUPS`' order, with `--inexact`; then the plain sync | parallel pulls; `--inexact` keeps the groups before it; the last sync checks the whole lock (Q12) | a builder stage copied in parts, which the digest rule and `image_record.py` refuse |
| [D5](#d5) | `boot.py` at its own pin `v0.12.0`, entrypoint `python3` | the rebuild is paid once; the tag stays pinned on its own (Q13) | tying the tag to `pyproject.toml`'s pin, which reverses the spec |
| [D6](#d6) | the host-key scenario amended; the layered scenario added, held by a test | the entrypoint is no longer the script; an untested split erodes (Q16) | no new scenario |
| [D7](#d7) | no task builds, re-pins or proves the image | a person's step is no phase; the person does it between converge and release (Q14, Q15) | a `**HUMAN**` phase |

### D1

`--no-cache` makes uv use a temporary cache and delete it, so no wheel or unpacked copy stays in a layer. `--locked`
stays straight after `sync`: `tests/test_infra.py:578` asserts the substring `uv sync --locked`.

### D2

`DROPPED = ("onnxruntime-gpu", "comfyui-workflow-templates")`, a comment above it saying why. ComfyUI's
`requirements.txt` names only the meta package, so its packages leave the lock with it. The cost is an `ERROR`
block in each pod log.

### D3

`GROUPS` sits under `TORCH_STACK`, a dict from group name to package names, in install order:

```
cuda-a  nvidia-cublas-cu12, nvidia-nccl-cu12                      ~0.92 GB
cuda-b  nvidia-cudnn-cu12, nvidia-cusparselt-cu12                 ~0.99 GB
cuda-c  the other ten nvidia-*-cu12, triton                       ~1.11 GB
torch   TORCH_STACK: torch, torchvision, torchaudio               ~0.90 GB
```

cuda-c is `nvidia-cuda-cupti-cu12`, `nvidia-cuda-nvrtc-cu12`, `nvidia-cuda-runtime-cu12`, `nvidia-cufft-cu12`,
`nvidia-cufile-cu12`, `nvidia-curand-cu12`, `nvidia-cusolver-cu12`, `nvidia-cusparse-cu12`, `nvidia-nvjitlink-cu12`,
`nvidia-nvtx-cu12` and `triton`. Names carry no version: the lock resolves each to the one torch needs, and the
`[tool.uv.sources]` index applies to `torch` in a group as in the project. `render()` writes the table after
`[project]`, one array a group, with the existing `array` helper. cudnn needs cublas, so cublas's group comes first.

### D4

```
RUN uv sync --locked --no-cache --inexact --only-group cuda-a --project /opt/isekai/image
RUN uv sync --locked --no-cache --inexact --only-group cuda-b --project /opt/isekai/image
RUN uv sync --locked --no-cache --inexact --only-group cuda-c --project /opt/isekai/image
RUN uv sync --locked --no-cache --inexact --only-group torch --project /opt/isekai/image
RUN uv sync --locked --no-cache --project /opt/isekai/image
```

Without `--inexact` each sync would uninstall what the groups before it installed. The last sync is exact and has no
group flag: it installs the project's remaining packages and removes nothing, since every group package is a
dependency of `torch`. The comment above the lines says why the layers exist, with no tag in it, and holds neither
`uv sync` nor `--only-group`: `unlocked_installs` reads comment lines too.

### D5

```
ADD --checksum=sha256:393349c15207ac257ae708eb516d2b92949354a10811c9688fcefd33cf71fd33 \
    https://raw.githubusercontent.com/alxb1t/gpunit/v0.12.0/boot/boot.py /opt/gpunit/boot.py
ENTRYPOINT ["python3", "/opt/gpunit/boot.py", "--"]
```

- **The `Dockerfile`:** no `chmod` line; the comment at `Dockerfile:82` says "at a gpunit tag pinned on its own", not
  the false "at the tag `pyproject.toml` pins".
- **The boot constants** in `tests/test_infra.py`: `BOOT_SCRIPT = "/opt/gpunit/boot.py"`; `BOOT_SOURCE` ends
  `boot\.py`; `BOOT_FLOOR = (0, 8, 0)`, the first tag with a `boot.py`.
- **The entrypoint check:** `boots_the_boot_script` wants `ENTRYPOINT ["python3", "{BOOT_SCRIPT}", "--"]`.
- **The fault texts:** "the boot script's gpunit tag is older than v0.8.0, which ships no boot.py" and "the entrypoint
  is not python3 running the boot script, then --". The twin's under-floor fixture is `v0.7.0`.
- **The Python:** `boot.py` runs under uv's Python 3.12; its CA check is read on the pod ([D7](#d7)).

### D6

The scenario `pod-image:host-key:each-boot-makes-and-prints-one` keeps its key; its THEN names `python3`. The scenario
`pod-image:build:the-environment-is-layered` is held by `test_the_environment_is_layered_in_the_derivers_groups`,
which reads `layer_faults(dockerfile, IMAGE_PROJECT.read_text(), GROUPS)`, its parameters `dockerfile`,
`project` and `groups`; it skips `#` lines, and the test sits below `IMAGE_PROJECT` (`tests/test_infra.py:595`):

- the `--only-group` names, in file order, equal `list(GROUPS)`;
- the group keys of `image/pyproject.toml`'s `[dependency-groups]`, in order, equal `list(GROUPS)`, so a stale
  project fails the gate and not only `make drift`;
- each `--only-group` line holds `--inexact` and `--no-cache`;
- exactly one `uv sync` line has no `--only-group`; it holds `--no-cache` and comes after the last group line.

Its twin `test_the_layered_check_catches_a_group_out_of_order` feeds a swapped order, a line without `--inexact`, a
plain sync before the groups, no plain sync, and project groups out of step with `GROUPS`. The requirement's SHALL text is unchanged; its rationale gains one sentence. The
scenario `pod-image:stop:armed-at-boot` says "gpunit's boot script" and still holds.

### D7

After converge and before `/mf-release`, the person pushes the branch, runs
`gh workflow run build-image.yml --ref 0205-the-split-image -f tag=v0.88-rc1`, checks the summary's record equals
`files`, copies the tag and digest into `config/image.json` and the digest into `gpunit.toml`, and renders one small
batch with `uv run python -m isekai render`. The proof reads the pull's duration and each layer's `Pull complete`
from the RunPod system log, `step: the ceiling` and no `no CA store` in the pod log, `host key verified` in the render's
log, and no `gpunit-isekai` pod after teardown. A failed CA check means apt's `python3` and another rebuild.

## Tests

The change adds unit tests to `tests/test_infra.py` and no end-to-end run.

| test | layer | change |
|---|---|---|
| `test_the_environment_is_layered_in_the_derivers_groups` | unit | added, `pod-image:build:the-environment-is-layered` |
| `test_the_layered_check_catches_a_group_out_of_order` | unit | added, its twin |
| `test_each_boot_runs_gpunits_boot_script_at_its_pin` | unit | kept; reads the new constants |
| `test_the_check_catches_a_boot_script_at_another_tag_or_unchecked` | unit | its fixtures name `boot.py`, the `python3` entrypoint and a `v0.7.0` tag under the floor |
| `test_the_build_record_agrees_with_the_tree` | unit | kept; `config/image.json` re-derived |

No test is deleted or merged.

## Dependencies

None.

## Risks / Trade-offs

- **`boot.py` under uv's Python** → its CA check never ran there. The proof reads it; the fallback is apt's `python3`.
- **The templates' `ERROR` block** → noise in each pod log, accepted for 468.7 MB.
- **A group name a later lock drops** → `uv sync --only-group` fails at build; the layered test holds the project's
  group keys to `GROUPS`, and `make drift` holds the rest of the project.
- **The lock moves** → `uv lock` may move unrelated packages' resolution only if upstream moved; the review reads the
  `image/uv.lock` diff, as `docs/pins.md` says.

## Verdict

Ready to build in the groups phase and the image phase; the rebuild and the proof are the person's, after converge.
