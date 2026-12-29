# the Civitai download names its client · a patch · hard · 2026-12-29

**The pod's download of a Civitai file sends a named client, so Civitai's storage serves it and the cartoon flow and the pixel flow's `core` model render.**

At f1f7075d, 2026-12-29.

## Facts

- The pod's script opens a link with `urllib.request.urlopen(link, timeout=60)` and sets no header, so the request carries the standard library's own client name (`isekai/boundary/civitai.py:155-157` at `f1f7075d`)
- This machine's ask for a link already names its client: `CLIENT` is `isekai`, sent as `User-Agent` beside the key (`isekai/boundary/civitai.py:25`, `isekai/boundary/civitai.py:75-78` at `f1f7075d`)
- Measured on 2026-12-29 from this machine, with a fresh link for each of the two files and a request for sixteen bytes: Civitai's storage answers the standard library's client name with 403 from Cloudflare, and `isekai` or `curl` with 206 and the manifest's size; the script's request is the first of these (`isekai/boundary/civitai.py:157`, `config/civitai_models.json:4-18` at `f1f7075d`)
- Any exception in the script's fetch ends the try with exit 1 and the exception's type name, and the session tries three times before it ends with nothing rendered (`isekai/boundary/civitai.py:180-192`, `isekai/boundary/gpu.py:199-221`, `isekai/boundary/gpu.py:280-285` at `f1f7075d`)
- `landing_input` writes the pod's standard input: `ROOT`, `FILES`, then the script (`isekai/boundary/civitai.py:196-208` at `f1f7075d`)
- The script's tests run it in a child Python on links to local files, so no test sends a request a server could refuse by its headers (`tests/test_civitai.py:387-405` at `f1f7075d`)
- The living spec has the requirement the fix serves, "A Civitai file lands on the pod at session time by a link that grants one file", with the scenario `model-provisioning:landing:a-file-is-landed-beside-its-place-and-moved-in` (`openspec/specs/model-provisioning/spec.md:629-639`, `openspec/specs/model-provisioning/spec.md:686-692` at `f1f7075d`)
- A patch delivers no feature: a behaviour fix is required by an existing requirement, under which a scenario may be added (`./CONTRIBUTING.md:57-65` at `f1f7075d`)
- The threat model says the pod fetches each file from Civitai's storage by a link that grants one file (`./THREAT_MODEL.md:32-36` at `f1f7075d`)
- The script reaches the pod over the session's SSH at session time, so it is not one of the files frozen into the image (`isekai/boundary/gpu.py:50-51`, `./AGENTS.md:106-110` at `f1f7075d`)
- The debt pool holds 21 cards; none has this fix as its trigger: `0216-S1` and `0216-S3` wait on a transfer cut short and on a manifest size past the served file (`.factory/debt/0216-S1.md:11`, `.factory/debt/0216-S3.md:11` at `f1f7075d`)

## Decisions

| # | decision | the reason that settled it |
|---|---|---|
| Q1 | This is a patch, `civitai-client`, cut from `main` with nothing before it | Mine, recommended: the fix is required by the existing landing requirement, moves no format version and changes no image for a landing that succeeds |
| Q2 | The pod's request for a file sends `User-Agent: isekai`, the name this machine's ask sends. The name is declared once, as `CLIENT`: `landing_input` writes it into the pod's standard input beside `ROOT` and `FILES`, and the script builds its request with it | Mine, recommended: measured, Civitai's storage serves that name and refuses the standard library's; one declaration keeps the two requests from drifting apart |
| Q3 | The landing requirement gains one scenario, `model-provisioning:landing:the-download-names-its-client`: the script's request carries the client name. Its test runs the script with a stand-in for Civitai's storage put before it on standard input: a handler for a scheme of its own, which serves the bytes to a request naming `CLIENT` and answers any other with 403; it expects the file landed | Mine, recommended: a link to a local file cannot fail on a header, which is how this reached a pod. Revised at the cut from a loopback server: no test of the gate binds a socket |
| Q4 | Nothing else in the script moves: the timeout, the partial file, the digest and size checks, the exit codes and the printed lines stay as they are | Mine, recommended: the fix is one request header |
| Q5 | The threat model keeps its text: the same parties, the same link, the same bytes; a client name is no secret and this machine already sends it to Civitai | Mine, recommended: no surface is added or changed |
| Q6 | The changelog entry says what failed and what now holds: a Civitai file's download was refused by Civitai's storage, so `summon-cartoon-ill` and the pixel flow's `core` model ended their session with nothing rendered | Mine, recommended: an operator who met the refusal finds its fix by name |
| Q7 | No proof on a pod inside the version: its evidence is the measurement above and, at the build, the edited script landing both files from Civitai into a scratch folder on this machine, each kept by its digest; the first render after the release is the person's | Mine, recommended: a pod is the person's spend, and a step of the person comes after the release |
| Q8 | The fix goes before a paydown version, though the pool is past ten cards | Mine, recommended: two shipped choices cannot render until it lands |
| Q9 | The version is cut, built and released by hand in the operator's session, with no converge | The person's, 2026-12-29: "Build it by hand", the line's skills being unlinked on this machine |

## Dependencies

None.

## Phases

1  the landing's request names its client: `CLIENT` in the pod's input, the header, the loopback test, the scenario, the changelog · moderate

## Not in this

- The pod's last line kept in the session record, so a failed landing names its cause in the app.
- The debt cards `0216-S1`, `0216-S2` and `0216-S3`.
- A paydown version.
- A render on a pod: the person's, after the release.
- The image's rebuild and re-pin for the gothic models and Nova Pixels: the person's.

## For the cut

1. **civitai-client** · patch · after: none · beside: none · debt: none · decide: recommended
   - models: build claude-sonnet-5-5 high · converge claude-sonnet-5-5 high · release claude-sonnet-5-5 high · cut claude-sonnet-5-5 high · build-moderate claude-sonnet-5-5 high · build-close claude-sonnet-5-5 high · conformance claude-sonnet-5-5 high · adversarial claude-sonnet-5-5 high · fix claude-sonnet-5-5 medium
   - **Acceptance:** `make gate` exits 0 and `openspec validate <id> --strict` passes; `uv run pytest tests/test_civitai.py -k client` passes; `git diff --exit-code main -- Dockerfile image config/image.json config/models.json config/civitai_models.json isekai/boundary/pod_start.py isekai/boundary/provision.py` exits 0.

Cut 2026-12-29 as 0217-civitai-client at f1f7075d, by hand.
