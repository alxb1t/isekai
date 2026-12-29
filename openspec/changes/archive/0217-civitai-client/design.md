# The Civitai download names its client — design

The pod's script sends `User-Agent` with the client name `ask_link` sends, `landing_input` writes that name into the pod's input, and one case holds it. Verdict: feasible, in the one phase of [tasks](tasks.md).

## Context

The script opens a link with `urllib.request.urlopen(link, timeout=60)` and no header (`isekai/boundary/civitai.py:155-157` at the cut). The standard library then names itself as the client. Measured on 2026-12-29 from this machine, with a fresh link for each of the two files of `config/civitai_models.json` and a request for sixteen bytes: Civitai's storage answers that name with 403, and `isekai` or `curl` with 206 and the manifest's size.

Any exception in the fetch ends a try with exit 1 and the exception's type name (`isekai/boundary/civitai.py:180-192`), and `land_civitai` tries three times before it ends the session (`isekai/boundary/gpu.py:199-221`, `isekai/boundary/gpu.py:280-285`). So every session that named a Civitai file ended with nothing rendered.

This machine's ask already names its client: `CLIENT` is `isekai`, sent beside the key (`isekai/boundary/civitai.py:25`, `isekai/boundary/civitai.py:75-78`).

The script's tests run it in a child Python on links to local files (`tests/test_civitai.py:387-405`). A local file is read whatever the request's headers are, so no test could fail on a refused client.

A patch meets each condition of [CONTRIBUTING](../../../CONTRIBUTING.md): no format version moves; the fix is required by the existing landing requirement, so a scenario is added under it and no requirement; no verb or flag is deprecated; no sheet field, prompt or image changes for the same inputs, since only a landing that failed now succeeds.

The script reaches the pod over the session's SSH at session time. It is not one of the files frozen into the image, so no rebuild follows.

## Goals / Non-Goals

- **Goals:** the pod's request names its client, by the name this machine's ask sends; the name is declared once; a case fails first and holds it.
- **Non-Goals:** a change to the timeout, the partial file, the digest and size checks, the exit codes or the printed lines; the pod's lines in the session record; a new decision in `docs/decisions.md`; a change to the threat model.

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | The script builds a `urllib.request.Request` for the link with `User-Agent` set to `CLIENT`, and opens that | Q2: Civitai's storage serves that name and refuses the standard library's | a browser's client name, which claims to be what the request is not; `curl` on the pod, which needs a program the image may lack |
| [D2](#d2) | `CLIENT` stays declared once, in `isekai/boundary/civitai.py`; `landing_input` writes it into the pod's standard input as a line after `FILES` | Q2: one declaration keeps the two requests from drifting apart, and a line after `FILES` leaves the bytes the sender's test holds as they are | a second literal inside the script, which a test would have to hold equal |
| [D3](#d3) | The case puts a stand-in for Civitai's storage before the script on standard input: a handler for a scheme of its own that serves the bytes to a request naming `CLIENT` and answers any other with 403 | Q3: the pod's Python runs its input from the top, so the stand-in is what the script's request reaches, with no socket | a loopback server, the brief's first form: no test of the gate binds a socket; a link to a local file, which no header can fail |
| [D4](#d4) | The spec delta is a MODIFIED block holding the requirement's text as it stands, its existing scenarios and one more | CONTRIBUTING: a patch may add a scenario under an existing requirement and may not add a requirement | an ADDED requirement for the client name |
| [D5](#d5) | The threat model keeps its text | Q5: the same parties, the same link and the same bytes; a client name is no secret, and this machine already sends it to Civitai | a new line for the header, which names no surface |
| [D6](#d6) | The fix, its case, the module table and the changelog entry are one phase | a case that fails first leaves the gate red until the fix, so they cannot be green apart | a separate case phase, which ends on a red gate |

### D1

In the script's `fetched`:

```python
    named = urllib.request.Request(link, headers={"User-Agent": CLIENT})
    with urllib.request.urlopen(named, timeout=60) as answer:
```

Nothing else in the script moves.

### D2

`landing_input` returns `ROOT`, `FILES` a line a file, the closing `]`, then `CLIENT = "isekai"` written by `json.dumps`, then the script. The sender's test holds that the input starts with `ROOT` and `FILES` and that the closing `]` ends a line, and both still hold.

### D3

The stand-in is a `urllib.request.BaseHandler` whose `storage_open` reads the request's `User-agent` header. A request the script builds with no header carries none there, as the standard library adds its own name only on its HTTP path; the stand-in answers it with `HTTPError` 403, which is what Civitai's storage answers that name. The case expects exit 0 and the file landed, and holds that the input carries the `CLIENT` line.

Before the fix the script ends as `refused: HTTPError` with exit 1, the line and the exit a pod gave.

### D4

The delta repeats the requirement's paragraph, its diagram and its existing scenarios word for word. Its new scenario carries the key `model-provisioning:landing:the-download-names-its-client`, which the case binds. The release folds the scenario into `openspec/specs/model-provisioning/spec.md`.

### D5

`THREAT_MODEL.md` says the pod fetches each file from Civitai's storage by a link that grants one file. That stays true word for word.

### D6

The phase's commit carries the red run of the case before the fix, the mutation runs before and after the edit, and the run of the edited script against Civitai.

## Tests

The change adds one unit test and removes none. No end-to-end run is added ([T1](../../../CODING_STANDARDS.md#baseline): the lowest layer that can fail).

| layer | tests before and after | command |
|---|---|---|
| unit, `tests/test_civitai.py` | the count rises by the one case | `uv run pytest tests/test_civitai.py -k client -q` passes one test after the build, and selects none at the cut |

No test is deleted or merged, so there is no `I16` table.

The pre-flight of [CONTRIBUTING](../../../CONTRIBUTING.md) runs `tools.mutate` over the lines from `LANDING_SCRIPT` to the end of `landing_input`, before the edit and after it, on `tests/test_civitai.py`.

## Dependencies

None.

## Risks / Trade-offs

- **Civitai's storage later refuses `isekai` too** → the landing fails as it did, three tries and a refusal; the name is one constant to move.
- **The stand-in is not Civitai** → the build also runs the edited script against Civitai from this machine, into a scratch folder, and the commit records it; the first render on a pod is the person's.
- **The case passes before the fix** → the premise is false: a **HALT CHECK** stops the build.

## Verdict

Feasible, in the one phase of [tasks](tasks.md).
