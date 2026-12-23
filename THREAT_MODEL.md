# Threat model

What isekai protects, whom it trusts, where work enters, and what it leaves to others. Security review reads this
first. The rules are [`docs/principles.md`](docs/principles.md#privacy)'s privacy principles and `AGENTS.md`'s
guardrails; a link here names the decision in force.

## Worth protecting

| what | why | held by |
|---|---|---|
| The photographs and the likeness in them | every run copies one, and a render is of that person | ignored roots ([D18](docs/decisions.md#d18--runs-stay-out-of-what-git-tracks)), a source with no metadata ([D43](docs/decisions.md#d43--a-source-holds-pixels-and-orientation-only)) |
| `.env` and the RunPod key | the key can create and delete what bills | `.env` is gitignored; `.env.example` declares shape alone |
| The Civitai key | it reads what the account may download | `.env` is gitignored; the key stays on this machine, is stripped from the environment handed to gpunit, and only a link for one file crosses to the pod ([D80](docs/decisions.md#d80--a-civitai-file-lands-at-session-time-by-a-link-that-grants-one-file)) |
| The money a pod or a volume bills | the GPU and its volume are what costs here, for the render and for the video | a quoted limit and price ([D26](docs/decisions.md#d26--renders-run-on-a-rented-gpu)), the session's bounds ([D36](docs/decisions.md#d36--a-render-session-is-isekai-render)), a person's go |
| `main` | a release lands there, and the public repository is what is read | the gate, and a ruleset refusing a force-push and a deletion |

## Trust boundaries

```
 this machine ───── SSH tunnel ─────▶ rented pod ◀── its host's operator
  │  photographs · .env                memory holds photograph and render
  ├─ loopback ─▶ Ollama · review UI
  └─ fetches ──▶ npm · PyPI · weight mirrors · Civitai · GHCR
```

- **This machine and the pod.** A photograph crosses to be rendered, as its pixels and orientation. The tunnel checks
  the pod's host key first. Renders stay on a pod ([D34](docs/decisions.md#d34--renders-stay-on-a-pod)).
- **This machine and the video pod.** `render --videos` uploads each video's still, a render or an edit's image, with
  its metadata stripped, and its prompt. The video's model manifest goes over the session's SSH to the image's own
  fetcher, which verifies each file it lands; the lines the pod writes back are printed with their printable
  characters alone. The video pod and its volume are apart from the render's.
- **This machine, Civitai and the pod.** A render whose choice names a Civitai file has this machine ask Civitai for
  a link with the key, and take the redirect's address without following it: the link grants that one file and holds
  no key. The links go over the session's SSH, and the pod fetches each file from Civitai's storage and keeps it only
  under its pinned digest. A link is a grant for one file, so whoever holds it, the pod's operator included, can
  read that file and nothing more ([D80](docs/decisions.md#d80--a-civitai-file-lands-at-session-time-by-a-link-that-grants-one-file)).
- **The pod's bytes and `ffmpeg`.** A clip is a rented machine's bytes, and this machine's `ffmpeg` decodes it. It is
  read as an MP4 file over the `file` protocol alone: its form is never guessed, since a guessed form can name other
  files on this machine. A flaw in the decoder itself is the installed `ffmpeg`'s.
- **The pod and its operator.** Whoever runs the machine can read its memory during a render. This is accepted
  knowingly ([D35](docs/decisions.md#d35--the-pods-operator-is-a-trust-boundary-accepted-knowingly)).
- **This process and Ollama.** The address is fixed and loopback, and ignores a proxy. Whatever holds that port receives
  the photograph ([D6](docs/decisions.md#d6--ollama-at-a-fixed-local-address-on-a-checked-model)).
- **The browser and the UI.** Other sites open in the browser are outside the boundary
  ([D24](docs/decisions.md#d24--the-review-ui-serves-only-this-machine)).
- **What is fetched.** Packages are pinned exactly ([D22](docs/decisions.md#d22--dependencies-are-declared-and-pinned)), a system
  dependency refuses when missing ([D23](docs/decisions.md#d23--system-dependencies-refuse-rather-than-being-assumed)), and the image
  is pinned by digest ([D28](docs/decisions.md#d28--the-image-carries-code-the-volume-carries-weights)).

## Entry points

- **A worker's reach.** A coding agent runs in a worktree that holds tracked files and what `make setup` fetched. The
  primary checkout beside it holds `.env`, `.inputs/` and `.data/`. A worker spends nothing without a phase marked
  metered or a person's go, and commits no secret, pod id or real path.
- **`isekai render` and `gpunit`.** The one act that makes a pod, and it hands `.env` to gpunit without the Civitai key. Free work runs first, and it
  holds the ask for each link a queued choice needs, so a missing key or a withdrawn file refuses before anything is
  rented.
  The app's Render runs it as a child after its quote ([D4](docs/decisions.md#d4--the-ui-runs-stages-only-as-the-clis-children)).
  `render --videos` makes the video pod from `video/gpunit.toml`; the app starts it in its video slot, after the video
  dialog's quote.
- **An upload.** A file imported into the library is a source: it is stripped and verified before it is kept, or left
  out unless the operator imports it as it is. The upload to the pod carries what decodes the image and its orientation.
- **A tattoo's removal.** `DELETE /api/tattoos/{name}` deletes one folder of the library's `.tattoos/`, found from a
  checked name and a checked digest and never from a path in the request, behind the guard every route has, and the
  page asks in a dialog first
  ([D52](docs/decisions.md#d52--the-tattoo-library-is-kept-whole-until-a-tattoo-is-removed)).
- **A pod.** It boots the pinned digest with telemetry off and keeps the photograph and render in memory. It stops
  itself at the session's limit, so a lost laptop does not bill past it.
- **The review UI.** It answers on loopback, checks `Host` and `Origin`, and takes `ISEKAI_WIRING` from the environment
  alone, after the runs-root check ([D41](docs/decisions.md#d41--the-test-seam-is-a-factory-named-in-the-environment)).

## Out of scope

- Reading a pod's memory or its host's swap during a render: only rendering locally removes it.
- A compromised operator machine: it holds the photographs and the key already.
- A weight mirror publishing bad weights under a pinned digest's name: a pin freezes bytes, not intent
  ([D27](docs/decisions.md#d27--the-models-live-on-a-network-volume)).
- What the operator chooses to render ([D33](docs/decisions.md#d33--the-operator-decides-what-is-rendered)).
- What deleting a render takes with it: its approval, each older approval with no render (one queued for the next
  render session too), its failure records with it, and the newest's waiting draft, edited or not; and, with no
  approval left, every file under the flow's `sheets/`, `review/`, `prompts/` and `sources/`, and under its own
  `wd14/`, `tags/` and `captions/` where `photo/` holds that kind, every numbered list of it, an own caption older
  than the newest, which `isekai migrate` never copied, included. The operator asked for it, and the confirm stays
  *Delete this render?*
  ([D50](docs/decisions.md#d50--the-last-render-takes-its-approval-and-a-flow-holds-only-its-own-files)).
- A hosted service, other users and access control: the UI serves one operator on one machine.
