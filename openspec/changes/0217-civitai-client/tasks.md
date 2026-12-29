# The Civitai download names its client — tasks

The case and the fix land together, with the module table and the changelog entry ([D6](design.md#d6)).

## Progress

- [x] 1 — The landing's request names its client · moderate

## 1 — The landing's request names its client

- [x] 1.1 Before any edit, run `uv run python -m tools.mutate isekai/boundary/civitai.py:133-208 --tests tests/test_civitai.py`, the lines from `LANDING_SCRIPT` to the end of `landing_input`. Put its summary in the phase's commit body, each survivor listed as the baseline ([Tests](design.md#tests)).
  Verify: `uv run pytest tests/test_civitai.py -q` exits `0`.
- [x] 1.2 In `tests/test_civitai.py`, before the section on the landing sent over the session's SSH, add the stand-in `STORAGE` and `def test_the_download_names_its_client`, bound to `model-provisioning:landing:the-download-names-its-client` ([D3](design.md#d3)).
  Verify: `git grep -q -F "def test_the_download_names_its_client" -- tests/test_civitai.py` exits `0`.
- [x] 1.3 **HALT CHECK** The case fails before the fix, the script ending as `refused: HTTPError` with exit 1. It passes: the defect is not where [Context](design.md#context) puts it. Put the red run in the phase's commit body.
  Verify: `git grep -q -F "refused: HTTPError" -- tests/test_civitai.py` exits `0`.
- [x] 1.4 In `isekai/boundary/civitai.py`, the script's `fetched` builds its request with `User-Agent` set to `CLIENT` ([D1](design.md#d1)), and `landing_input` writes the `CLIENT` line after `FILES` ([D2](design.md#d2)); its docstring and the comment above the script name the line.
  Verify: `git grep -q -F 'headers={"User-Agent": CLIENT}' -- isekai/boundary/civitai.py` exits `0`.
- [x] 1.5 In `isekai/boundary/README.md`, the row of `civitai.py` names `CLIENT` in what `landing_input` writes.
  Verify: `uv run pytest tests/test_docs.py -q` exits `0`.
- [x] 1.6 The case passes, and so do the tests the change reaches.
  Verify: `uv run pytest tests/test_civitai.py tests/test_render.py tests/test_gpu.py tests/test_layers.py tests/test_spec_bindings.py tests/test_spec_prose.py -q` exits `0`.
- [x] 1.7 Run task 1.1's command again over the new lines, `isekai/boundary/civitai.py:134-213`. A survivor the baseline does not list is killed by an assertion added to the case of task 1.2, or named equivalent in the commit body.
  Verify: `uv run pytest tests/test_civitai.py -k client -q` exits `0`.
- [x] 1.8 Run the edited script against Civitai from this machine: ask a link for each file the Civitai manifest declares and land them into a scratch folder outside the repository, then delete the folder. Put the script's lines in the commit body, with no link.
  Verify: `git diff --exit-code main -- config/civitai_models.json Dockerfile image config/image.json config/models.json isekai/boundary/pod_start.py isekai/boundary/provision.py` exits `0`.
- [x] 1.9 `CHANGELOG.md` gains one bullet under `## [Unreleased]`, ending `(0217 D1, D2)`.
  Verify: `uv run pytest tests/test_changelog.py -q` exits `0`.
