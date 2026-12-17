# The gate: this recipe is its one declaration. CI and the MinionsFactory skills
# run `make gate`; `make -n gate` prints what it runs.

.PHONY: gate e2e setup browsers drift derive mutants

gate:
# environment, from the tracked lock; not a quality axis, hence first
	uv sync --locked
# format, in check mode (a rewrite is not the check)
	uv run ruff format --check .
# lint
	uv run ruff check .
# strict types
	uv run ty check
# strict types, in the browser: `vue-tsc --noEmit` over `ui/`, wrapped so a
# missing `ui/node_modules/` refuses by name rather than exiting 127
	uv run python -m tools.typecheck_ui
# the browser's unit tests: `vitest run` over `ui/src/**/*.test.ts`, wrapped
# the same way
	uv run python -m tools.test_ui
# tests, but the browser's, as Chromium never starts in an unattended run's
# sandbox -- which `make e2e` runs apart, and CI runs both
	uv run pytest --ignore=tests/e2e

# The browser tests in `tests/e2e/`, on Chromium. Out of the gate while the
# sandbox cannot run them; CI runs it after the gate.
e2e:
	uv run pytest tests/e2e

# Restore what a fresh worktree lacks: the environment, the browser toolchain,
# Chromium, the vocabulary and the placement models. Not part of the gate, which never fetches.
setup:
	uv sync --locked
	npm ci --prefix ui
	$(MAKE) browsers
	uv run python -m isekai.boundary.provision fetch config/vocabulary.json
	uv run python -m isekai.boundary.unpack fetch config/placement.json

# Fetch the Chromium the browser tests in `tests/e2e/` drive. Not part of the
# gate, because it downloads a browser; CI runs it before the gate and `make e2e`.
browsers:
	uv run playwright install chromium

# Re-derive every fetched file and fail on a diff: a pinned source moved. Not part
# of the gate, because the manifests fetch from the network; `drift.yml` runs it
# weekly. `make` stops at, and names, the first command that fails.
drift:
	uv run python -m tools.derive_manifest
	uv run python -m tools.derive_eval_manifest
	uv run python -m tools.derive_vocabulary
	uv run python -m tools.derive_reader
	uv run python -m tools.derive_placement
	uv run python -m tools.derive_video_models
	uv run python -m tools.derive_image_project
	git diff --exit-code --stat -- config/ evaluation/eval_models.json image/

# Re-derive every derived file: the field map, which needs the provisioned
# vocabulary, the READMEs' importer tables, the page's wire, then the fetched ones.
derive:
	uv run python -m tools.derive_field_map
	uv run python -m tools.derive_imported_by
	uv run python -m tools.derive_wire
	$(MAKE) drift

# Replay the audit's mutants, each against the tests it names, and fail on a
# survivor. Not part of the gate, because a replay takes minutes.
mutants:
	uv run python -m tools.mutate --edits tests/mutants.json
