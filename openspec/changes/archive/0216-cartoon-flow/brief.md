# the cartoon flow · a minor · hard · 2026-12-22

**The cartoon flow on Sakimichan cartoonish, and New Pixel Core as the pixel flow's second model, both fetched from Civitai at session time with the key kept on this machine.**

At ceefcbe9, 2026-12-22.

## Facts

- The image's fetcher takes a Hugging Face URL at a 40-hex revision alone, and sends no credential (`isekai/boundary/provision.py:58-60`, `isekai/boundary/provision.py:226-238` at `ceefcbe9`)
- The video session sends its models' manifest over the session's SSH on standard input, tries three times, and prints the pod's lines with their printable characters alone (`isekai/boundary/gpu.py:38-44`, `isekai/boundary/gpu.py:169-205` at `ceefcbe9`)
- A session's environment is this process's with the repository's `.env` over it, and a render session is refused before it rents when the RunPod key is absent (`isekai/boundary/gpu.py:295-306` at `ceefcbe9`)
- The render session does its free work first: every prompt assembled and every source checked before anything is rented (`isekai/interface/render.py:499-500` at `ceefcbe9`)
- `.env.example` declares the shape of one secret, the RunPod key (`./.env.example:4-6` at `ceefcbe9`)
- The threat model protects `.env` and the RunPod key, names weight mirrors as what is fetched, and says what crosses between this machine and the pod (`./THREAT_MODEL.md:12`, `./THREAT_MODEL.md:22`, `./THREAT_MODEL.md:25-26`, `./THREAT_MODEL.md:49` at `ceefcbe9`)
- Civitai's public record of a model version is already read with no key, as the trust root of the WAI checkpoint's digest (`tools/derive_manifest.py:287-295` at `ceefcbe9`)
- The gate holds every model file a flow's graph names to the models manifest and to the flow's `models` (`tests/test_flow.py:297-325` at `ceefcbe9`)
- A session's estimate takes its figures from `config/render.json` (`isekai/interface/plan.py:131-158`, `config/render.json:2-3` at `ceefcbe9`)

## Decisions

| # | decision | the reason that settled it |
|---|---|---|
| Q1 | This version comes after `0215-pixel-flow`, which with `0213-style-models` and `0214-model-pick` brings the manifest's `model_choices`, the app's side and the pixel flow | Mine, recommended: it needs all three |
| Q2 | The cartoon flow is `summon-cartoon-ill`: `summon-vivid-anime-wai`'s graph with a `LoraLoader` after the checkpoint, as the gothic flow has it, the hires pass kept, that flow's schema and dials with `ip_weight` 0.9, an empty `draft`. Its one choice is `sakimichan`, labelled `Sakimichan cartoonish`: the LoRA `Sakimi_Cartoon_Ill.safetensors` at 0.6, trailer `sakimicartoon, western cartoon, painterly, soft shading, detailed eyes, soft lighting`, negative `bad quality, worst quality, sketch, lens flare, light particles, dust, realistic, photorealistic, 3d, monochrome, greyscale, muted color, anime coloring, anime screencap, see-through, large breasts, signature, watermark, artist name`. `config/ui.json` offers it after `summon-pixel-ill` | Mine, recommended: the settings of the prototype renders the person kept |
| Q3 | The pixel flow offers both models, Nova Pixels first. Its second choice is `core`, labelled `New Pixel Core`: the checkpoint `waiIllustriousSDXL_v170.safetensors`, the LoRA `new_pixel_core-ILL.safetensors` at 0.8, prefix `masterpiece, best quality, amazing quality, newest`, trailer `newpixelcore, pixel, many details, pixel art`, negative `bad quality, worst quality, sketch, lens flare, light particles, dust, realistic, photorealistic, 3d, semi-realistic, monochrome, greyscale, muted color, anime screencap, blurry, jpeg artifacts`, dials `grid_cell` 4 and `grid_method` `nearest-exact`. The pixel graph gains a `LoraLoader` and the roles `checkpoint` and `lora`; the Nova choice names its checkpoint. The flow is re-pinned | The person's: "I need both Nova Pixels XL and New Pixel Core". The words are the prototype's |
| Q4 | A choice with no LoRA, in a flow whose graph has the `lora` role, renders with the loader bypassed: every input reading it reads what it read, and the node leaves the graph | Mine, recommended: Nova has no LoRA, and a loader at strength zero would still need a file to name |
| Q5 | The two files come from Civitai | The person's: "if it is on the civitai we can allow it". Civitai answers 401 without a login for both, no Hugging Face repository holds Sakimichan's bytes, and New Pixel Core has one public mirror where the manifest's rule wants two |
| Q6 | The Civitai key stays on this machine. `isekai render` reads `CIVITAI_API_KEY` from the session's environment, asks Civitai's download address for each file with it, and takes the redirect's address without following it: a link on `b2.civitai.com` that carries a download grant for that one file and not the key. Only the links cross to the pod. The key enters no pod's environment, no command line and no log | Mine, recommended: the person allowed Civitai; this is narrower than a key on a rented machine, whose operator can read its memory. Tried 2026-12-22: both files answer 307 to such a link, and the link serves the file with no credential |
| Q7 | The files land at session time. After ComfyUI answers and before the first render, the session sends over its SSH, on standard input, a short stdlib Python script and one line a file: dest, sha256, bytes, link. On the pod each file is skipped when present with that digest, else downloaded beside its place, hashed, and moved in only when the digest matches; a mismatch or a failed transfer ends the session before a render, tried three times as the video's models are. The pod's lines are printed with their printable characters alone, and a link is never printed | Mine, recommended: a link lives for hours, so it cannot sit in the image's manifest; the image's fetcher takes Hugging Face addresses alone, and this needs no image rebuild |
| Q8 | The files are declared in a new `config/civitai_models.json`: for each, dest, sha256, bytes, Civitai's version id and file id. `loras/Sakimi_Cartoon_Ill.safetensors`, sha256 `870c0c50ab576275ade22bcaa5bb04ad655c0b6e45bce9f575d262edb0e8d212`, 228454596 bytes, version 1549429, file 1449228. `loras/new_pixel_core-ILL.safetensors`, sha256 `228813350da10758a0ad3909bdff315de17e7d903148a1ce2f8c54fdb925ed17`, 228461428 bytes, version 2392525, file 2282688. The gate holds every model file a flow's choices name to `config/models.json` or to this manifest, and to the flow's `models` | Mine, recommended: one file a question, as the other manifests are; each digest is the one Civitai publishes for the file |
| Q9 | Free work first: a queue with a render whose choice names a Civitai file is refused before anything is rented when the key is absent, and the links are asked for before the pod is made, so a refused key or a withdrawn file costs nothing. A session with no such render asks Civitai nothing and needs no key | Mine, recommended: the session's own rule |
| Q10 | The estimate gains `style_models_s`, 120, from `config/render.json`, added when a queued render's choice names a Civitai file | Mine, recommended: two files of 228 MB on a pod's link; the quote is a bound |
| Q11 | `./THREAT_MODEL.md` says so: `.env` holds the Civitai key, which reads what the account may download; this machine asks Civitai for links; the pod fetches from Civitai's storage and keeps a file only by its pinned digest; a link is a grant for one file, sent over the session's SSH. `.env.example` declares the key's shape. New decision D80; D27 and D28 gain the sentence that a Civitai file lands at session time | The person's, in substance: they allowed Civitai. The text records the narrower way taken |
| Q12 | No dependency: the request and the script are the standard library's | Mine, recommended |
| Q13 | The version builds on claude-opus-5-5 high, its moderate phases and its close on claude-sonnet-5-5 high; converge on claude-sonnet-5-5 high with conformance on claude-sonnet-5-5 high, adversarial on claude-opus-5-5 high and the fixer on claude-sonnet-5-5 medium; release and cut on claude-sonnet-5-5 high. `decide: recommended` stands | Mine, recommended: a secret and a paid session are in its path |

## Dependencies

None.

## Phases

1  the Civitai manifest and its gate: `config/civitai_models.json`, a flow's files held to either manifest · moderate
2  the links: the key read from the environment, the redirect taken and not followed, the refusals before anything is rented · hard
3  the landing: the script over the session's SSH, the digest check, the three tries, the lines printed; `style_models_s` in the estimate · hard
4  the pixel flow's second choice: the roles, the bypass, the flow re-pinned · hard
5  the flow `summon-cartoon-ill`: graph, manifest, schema, its digest pinned and in the changelog, offered in the hub · moderate
6  the documents: the threat model, `.env.example`, D80, the amended decisions, the guide, the operator's pages · moderate

## Not in this

- The image's rebuild, its re-pin and its proof on a pod: the person's, for the files `0213-style-models` and `0215-pixel-flow` put in the image's manifest. This version needs no rebuild.
- Moving the Hugging Face style models to session time; a palette cut for the pixel flow.
- A render on a pod: the person's, after the release, with the key in `.env`.

## For the cut

1. **cartoon-flow** · minor · after: 0215-pixel-flow · beside: none · debt: none · decide: recommended
   - models: build claude-opus-5-5 high · converge claude-sonnet-5-5 high · release claude-sonnet-5-5 high · cut claude-sonnet-5-5 high · build-moderate claude-sonnet-5-5 high · build-close claude-sonnet-5-5 high · conformance claude-sonnet-5-5 high · adversarial claude-opus-5-5 high · fix claude-sonnet-5-5 medium
   - **Acceptance:** `make gate` exits 0 and `openspec validate <id> --strict` passes at every phase; phase 1 `test -f config/civitai_models.json` exits 0; phase 2 `uv run pytest tests/test_render.py -k civitai` passes; phase 5 `test -f flows/summon-cartoon-ill/graph.json` exits 0; phase 6 `git diff --exit-code main -- Dockerfile image config/image.json config/models.json isekai/boundary/pod_start.py isekai/boundary/provision.py gpunit.toml` exits 0, and `git grep -c CIVITAI_API_KEY -- .env.example` prints `.env.example:1`.
