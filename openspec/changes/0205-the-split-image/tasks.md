# The split image — tasks

The deriver's groups and the slimmed lock first, then the image's layers, the boot script, the tests and the docs.

## Progress

- [ ] 1 — The groups · moderate
- [ ] 2 — The image · moderate

## 1 — The groups

- [ ] 1.1 **HALT CHECK** — the `Dockerfile` installs the environment on one `uv sync` line.
  Verify: `grep -c 'uv sync' Dockerfile` prints `1` and exits `0`.
- [ ] 1.2 In `tools/derive_image_project.py` add `"comfyui-workflow-templates"` to `DROPPED`, with a comment saying
  ComfyUI serves no `/templates` without it and isekai calls none, per [D2](design.md#d2).
  Verify: `grep -c '"comfyui-workflow-templates"' tools/derive_image_project.py` prints `1`.
- [ ] 1.3 In `tools/derive_image_project.py` add `GROUPS = {…}`, unannotated, under `TORCH_STACK`, and have `render()`
  write it as `[dependency-groups]` after `[project]`, per [D3](design.md#d3).
  Verify: `grep -c '^GROUPS = ' tools/derive_image_project.py` prints `1`.
- [ ] 1.4 Run the deriver, `uv run python -m tools.derive_image_project`, which rewrites `image/pyproject.toml` and
  re-locks `image/uv.lock`.
  Verify: `grep -c '^\[dependency-groups\]' image/pyproject.toml` prints `1`.
- [ ] 1.5 Confirm the templates left the lock, per [D2](design.md#d2).
  Verify: `git grep -c comfyui-workflow-templates -- image/uv.lock` prints nothing.
- [ ] 1.6 Run `uv run python -m tools.image_record` and copy its values for `image/pyproject.toml` and `image/uv.lock`
  into `files` of `config/image.json`.
  Verify: `uv run pytest tests/test_infra.py -k record` exits `0`.

## 2 — The image

- [ ] 2.1 In `Dockerfile` write the lines of [D4](design.md#d4) where the `uv sync` line stands, and rewrite the
  comment above them as [D4](design.md#d4) says: why the layers exist, no tag, no `uv sync`, no `--only-group`.
  Verify: `grep -c 'uv sync --locked --no-cache --inexact --only-group' Dockerfile` prints `4`.
- [ ] 2.2 In `Dockerfile` write the `ADD` and the entrypoint of [D5](design.md#d5) where `boot.sh`'s stand, with
  no `chmod` line, and correct the comment above the `ADD`.
  Verify: `git grep -c boot.sh -- Dockerfile` prints nothing.
- [ ] 2.3 In `tests/test_infra.py` set the boot constants, `boots_the_boot_script`, `boot_script_faults`' texts and
  the fixtures of its twin to [D5](design.md#d5).
  Verify: `uv run pytest tests/test_infra.py -k boot` exits `0`.
- [ ] 2.4 In `tests/test_infra.py` import `GROUPS` beside `CLONE`, and add `layer_faults`,
  `test_the_environment_is_layered_in_the_derivers_groups` and its twin, per [D6](design.md#d6).
  Verify: `uv run pytest tests/test_infra.py -k layered` exits `0`.
- [ ] 2.5 In `README.md` name `boot.py` where it names `boot.sh`, and write the entrypoint step as
  `ENTRYPOINT python3 boot.py -- pod_start.py`.
  Verify: `git grep -c boot.sh -- README.md` prints nothing.
- [ ] 2.6 In `docs/pins.md` rewrite the gpunit bullet from "gpunit reads a `boot.sh`" on as "the image adds gpunit's
  `boot.py`, which gpunit ships from `v0.8.0` on", and name `GROUPS` as the layers in the Python-environment bullet.
  Verify: `git grep -c boot.sh -- docs/pins.md` prints nothing, and `grep -c GROUPS docs/pins.md` prints `1`.
- [ ] 2.7 Run `uv run python -m tools.image_record` and copy its value for `Dockerfile` into `files` of
  `config/image.json`.
  Verify: `uv run pytest tests/test_infra.py -k "record or locked or digest"` exits `0`.
