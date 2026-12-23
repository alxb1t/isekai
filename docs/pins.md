# Pins — why we pin, and how each pin is moved

Every input that shapes an output is fixed by a digest, a commit or an exact version, and it moves only by a
commit. The rule and its reason are [the pinning principle](principles.md#everything-that-shapes-an-output-is-pinned);
what each artifact records is [the records principle](principles.md#every-artifact-records-what-shaped-it). This
page is how the pins are held, and how each one is moved.

```
upstream release ──▶ nothing arrives by itself
                        │
        a change re-pins it on purpose ──▶ the gate, and a proof ──▶ commit
                                                                       │
                          every artifact records what shaped it ◀──────┘
```

## What pins buy

Each gain, and where it stops.

| gain | what it means here | where it stops |
|---|---|---|
| **identity** | every pod runs the same image bytes; every machine installs the same packages and model files | not the same pixels: the GPU, its driver and the host are not pinned, and [a seed reproduces the graph, not the pixels](decisions.md#d13--the-seed-reproduces-the-graph-not-the-pixels) |
| **integrity** | a file whose bytes differ from its pinned digest is refused | a digest proves the bytes are the pinned ones, not that they are benign; GGUF, safetensors and ONNX carry no code, which is what keeps a model inert |
| **supply chain** | a new or re-published release never arrives unasked; a moved action tag cannot run new code | a release compromised before it was pinned stays pinned |
| **comparable figures** | a figure names the configuration that produced it, and a later run can use the same one | only for runs recorded after the pins |
| **attribution** | each artifact records the files, options, floor, flow and image that shaped it | what is not pinned is recorded, not held; a render outside `isekai render` records no image and declares itself unpinned |
| **no silent drift** | every move is a commit — a new digest, a re-lock, a re-pin — so `git log` and `git bisect` find when an output changed | |
| **rollback** | an old image digest boots again | while the registry keeps it |
| **fail before paying** | a wrong or missing model is refused before a call or a paid render | |

**The price:** an update arrives only when someone re-pins it, builds break where a moving input would have
drifted, and verification costs time at provisioning and at boot.

## The inventory

Each pin: what fixes it, where it is declared, and when it is checked.

| pin | pinned by | declared in | checked |
|---|---|---|---|
| the pod image | digest | `gpunit.toml` and `video/gpunit.toml`, and `config/image.json` beside them | gpunit boots only that digest; `tests/test_infra.py` holds `gpunit.toml`'s equal to the record, `tests/test_video_session.py` holds `video/gpunit.toml`'s |
| gpunit's boot script | sha256, at a gpunit tag pinned on its own | `Dockerfile` | at build; `tests/test_infra.py` holds it to a gpunit tag, with a checksum |
| the image's base and uv | digest | `Dockerfile` | at build |
| the image's Python environment | a lock with every installed package's hash; Python by patch; the sdist builds' tools by hash | `image/pyproject.toml`, `image/uv.lock`, `image/.python-version` | `uv sync --locked` at build |
| ComfyUI and its custom nodes | git commit | `Dockerfile` | at build; `tests/test_infra.py` holds each clone to a commit |
| isekai's Python dependencies | a lock with every hash | `pyproject.toml`, `uv.lock` | `uv sync --locked`, the gate's first command |
| uv | exact version | `pyproject.toml`, `image/pyproject.toml`, `.github/workflows/ci.yml` and `drift.yml`, `Dockerfile` | every `uv` command |
| CI's actions, runner and Node | commit SHA; runner and Node by version | `.github/workflows/` | every run |
| the render models | sha256 at an immutable revision | `config/models.json` | on landing, and on every boot |
| the Civitai models | sha256 and size, as Civitai publishes them for the file | `config/civitai_models.json` | the gate: `tests/test_flow.py` holds each file a flow's choices name to this manifest or `config/models.json`, never both; on the pod, a file is kept only under its digest ([D80](decisions.md#d80--a-civitai-file-lands-at-session-time-by-a-link-that-grants-one-file)) |
| the tag vocabulary and WD14 | sha256, one revision for both | `config/vocabulary.json` | on landing, and when the tagger opens |
| the reader's files | sha256 at an immutable revision | `config/reader.json` | on landing, and the Ollama alias's layers before its first call ([D6](decisions.md#d6--ollama-at-a-fixed-local-address-on-a-checked-model)) |
| the placement models | sha256 at an immutable revision; the archive's members by sha256 and size | `config/placement.json` | on landing, on unpacking, and when the pose or the segmenter opens |
| the caption briefing | git, and its sha256 in every caption | `config/caption.briefing.md` | the gate: `tests/golden/caption.json` holds its sha256 |
| the evaluator's models | sha256 at an immutable revision | `evaluation/eval_models.json` | when the evaluator resolves them |
| each flow | a digest of every file in it | `tests/test_flow.py` | the gate |
| the video's models | sha256 at an immutable revision | `config/video_models.json` | the gate: `tests/test_video.py` holds its files to the ones each recipe's graph names |
| each video recipe | a digest of its files, `motions.json` left out | `tests/test_flow.py`, `VIDEO_PINNED` | the gate |

## Re-pinning

One recipe per pin. Each is a commit inside a change, and each change says what moved and why.

`make drift` re-runs every deriver that fetches and fails on a diff: a pinned source moved. `drift.yml` runs it
weekly. `make derive` runs the field map's deriver and then the same recipe, so it fails on a diff too — the
diff is what to review.

- **The pod image.** An edit to a file the image copies turns `tests/test_infra.py` red until
  `config/image.json`'s `files` is re-derived with `uv run python -m tools.image_record`. That says the record
  matches the tree, not that an image holds it, so the edit needs a rebuild, then a re-record: push the branch,
  run `gh workflow run build-image.yml --ref <branch> -f tag=<vX.Y-rcN>`, check the summary's build record
  equals `files`, copy the tag and digest from it into `config/image.json`, and the digest into the `image` of
  `gpunit.toml` and of `video/gpunit.toml`; `tests/test_infra.py` and `tests/test_video_session.py` hold them
  equal to the record. A new digest is proved on a pod, in a metered phase,
  before it merges ([D28](decisions.md#d28--the-image-carries-code-the-volume-carries-weights)).
- **gpunit.** Move its tag in `pyproject.toml` and run `uv lock`. The boot script keeps its own tag in the
  `Dockerfile`, pinned on its own, and moves only with an image rebuild: the image adds gpunit's `boot.py`, which
  gpunit ships from `v0.8.0` on.
- **The base or uv.** Resolve the new reference with `docker buildx imagetools inspect <ref>`, write it with its
  digest into the `Dockerfile`, then rebuild the image.
- **The image's Python environment.** `make derive` runs `tools/derive_image_project.py`, which re-reads the
  upstream requirement lists at the commits the `Dockerfile` pins and re-locks `image/`. Its `GROUPS` are the
  environment's layers: the `Dockerfile` installs each on its own line, in their order, then the rest. Review the
  diff of `image/uv.lock`, then rebuild the image.
- **ComfyUI or a custom node.** Move its commit in the `Dockerfile`, then `make derive` and rebuild. A new core
  changes output, so the change carries a render comparison.
- **isekai's dependencies.** `uv lock --upgrade-package <name>`, and review the diff of `uv.lock`.
- **uv.** Move `required-version` in `pyproject.toml`, `version:` in each workflow that sets up uv, and the
  `COPY --from` reference with its digest in the `Dockerfile`, then `make derive` carries it into
  `image/pyproject.toml`. `tests/test_infra.py` fails while any of them disagrees.
- **An action.** Replace its SHA and the release in its comment; `gh api repos/<owner>/<repo>/git/ref/tags/<tag>`
  resolves one.
- **A model manifest.** Move the revision constant in its deriver — `tools/derive_manifest.py`,
  `tools/derive_vocabulary.py`, `tools/derive_reader.py`, `tools/derive_placement.py`,
  `tools/derive_video_models.py`, `tools/derive_eval_manifest.py` — run `make derive`, and
  review the diff under `config/` and `evaluation/eval_models.json`. For the reader, then run
  `uv run python -m isekai.boundary.provision fetch config/reader.json` and
  `ollama create joycaption-beta-one-q4k -f config/joycaption.Modelfile`. For the placement models, then run
  `uv run python -m isekai.boundary.unpack fetch config/placement.json`, which also unpacks the archive.
- **A Civitai model.** `config/civitai_models.json` has no deriver and no fetch: declare each entry by hand from
  Civitai's record of the file, its digest, its size and its version and file ids. A wrong digest shows at the first
  landing, as a refusal naming the file before any render, so the person's first render of the file is its proof.
- **A flow.** A model added to a flow is a re-pin of that flow, and another look is a new flow; an abandoned
  configuration is re-pinned — update `PINNED` in `tests/test_flow.py` and name the new digest in `CHANGELOG.md`
  ([D14](decisions.md#d14--a-flow-is-one-flat-directory)).
- **A video recipe.** Update `VIDEO_PINNED` in `tests/test_flow.py` and name the new digest in `CHANGELOG.md`
  ([D78](decisions.md#d78--a-video-is-requested-free-and-lives-and-dies-with-its-render)). Its `motions.json` is
  outside the digest, so retuning a motion re-pins nothing: a record keeps the whole prompt it was queued with.
  Both recipes, `loop-wan` and `oneway-wan`, name in `video.json` the roles that set a graph's length for a video of
  2 to 10 s, `kept` and `loop` and, for `loop-wan`, `unseamed`, so a role moved is a re-pin of that recipe.

## Not pinned

What stays open, and what stands in for it.

| input | why not | what stands in |
|---|---|---|
| apt packages in the image | versions leave the Ubuntu archive, so a pinned version breaks a later build | the image digest freezes them inside each image |
| the Ollama runtime | the operator installs it, outside the repository | the alias's model and projector layers are checked, and the caption and the hosted tags record both file digests |
| the pod's GPU, driver and host | RunPod assigns them | each render records the ComfyUI, Python and PyTorch versions the pod reports, and the name of the first device it lists |
| macOS and Metal on the operator's machine | outside the repository | nothing yet |
| the requirements a build backend adds while it builds | uv fetches what the backend asks for at build time, outside the constraints | the map of each source-only package's declared tools, checked against the lock |
| the reader alias's template, system prompt and parameters | the check compares the model and projector layers alone, and changing the rest needs write access to the operator's Ollama store | `config/joycaption.Modelfile`, from which the alias is built |

**A rebuild is not byte-identical**: apt is open, and insightface compiles from source. What reproduces exactly
is booting the same digest.

## When to re-pin

- **An advisory names a pinned version.** Re-pin to the fixed release, and prove it as its row above says.
- **A deliberate upgrade** — a model, ComfyUI, a dependency — for a reason the change states.
- **Never as routine.** Each re-pin is a change with its own proof: a render comparison for anything that
  shapes an image, and a metered phase for a new image digest.
