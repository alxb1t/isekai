## MODIFIED Requirements

### Requirement: A render session's limit is estimated from its work, at most the configured ceiling

The system SHALL bound a render session by a limit: the one `--limit` names, or else one boot plus the images it will
render, of every collection it names, each at the median duration of that flow's last recorded renders in that
collection or the configured time per image, whichever is higher, plus the configured time to land the Civitai files a
queued render's choice names when one does, plus teardown, times the configured factor,
and never below the pod's provisioning hold plus five minutes. It SHALL refuse a limit above the ceiling `gpunit.toml`
names, and SHALL give the same estimate the surface quotes.

A fixed limit caps a batch at what fits in it; a limit from the work fits the work, and the ceiling still bounds the
spend. A median recorded on a fast card says nothing of a slow one, and gpunit takes whichever card is in stock, so
the configured time per image is the slowest card's
([D26](../../../docs/decisions.md#d26--renders-run-on-a-rented-gpu)). A pod held for diagnosis must stop after its
hold ends, not before. A source request's images are the seeds its source holds when it runs, so a line chaining two
source requests would be estimated short of its work: it is refused before the pod, and the second request names the
first's source instead, which renders the same seeds.

#### Scenario: the estimate comes from recorded durations
- **Key:** `cli:render-limit:the-estimate-comes-from-durations`
- **Layers:** unit
- **WHEN** four images will render at a recorded median of ninety seconds, above the configured time per image
- **THEN** the limit is boot plus four times ninety seconds plus teardown, times the factor

#### Scenario: a median below the configured figure takes the figure
- **Key:** `cli:render-limit:a-fast-median-takes-the-figure`
- **Layers:** unit
- **WHEN** a flow's last renders took a median below the configured time per image
- **THEN** the estimate uses the configured time per image

#### Scenario: with nothing recorded the configured figure is used
- **Key:** `cli:render-limit:the-configured-figure-without-records`
- **Layers:** unit
- **WHEN** no render of a flow carries a duration
- **THEN** the estimate uses the configured time per image

#### Scenario: a short session's limit is the floor
- **Key:** `cli:render-limit:a-short-session-takes-the-floor`
- **Layers:** unit
- **WHEN** the estimate for one image is shorter than the hold plus five minutes
- **THEN** the limit is the hold plus five minutes

#### Scenario: a limit above the ceiling is refused
- **Key:** `cli:render-limit:above-the-ceiling-is-refused`
- **Layers:** unit
- **WHEN** a limit above `gpunit.toml`'s ceiling is given
- **THEN** the invocation is refused naming the ceiling
- **AND** no session is opened

#### Scenario: a limit below the floor is refused
- **Key:** `cli:render-limit:below-the-floor-is-refused`
- **Layers:** unit
- **WHEN** a limit of one second or more, but below the hold plus five minutes, is given
- **THEN** the invocation is refused naming the floor
- **AND** no session is opened

#### Scenario: a limit below one second is refused at parse time
- **Key:** `cli:render-limit:below-one-second-is-refused-at-parse-time`
- **Layers:** unit
- **WHEN** a limit below one second, or one that is no integer, is given
- **THEN** the invocation is refused at parse time
- **AND** no session is opened

#### Scenario: a given limit is the session's limit
- **Key:** `cli:render-limit:a-given-limit-is-the-sessions`
- **Layers:** unit
- **WHEN** a limit from the floor to the ceiling is given
- **THEN** the session opens with that limit, and not with the estimate
- **AND** the session states that limit

#### Scenario: one boot for many collections
- **Key:** `cli:render-limit:one-boot-for-many-collections`
- **Layers:** unit
- **WHEN** the limit is estimated for two collections
- **THEN** it holds one boot and one teardown, and both collections' images

#### Scenario: a chained source is refused before the pod
- **Key:** `cli:render-limit:a-chained-source-is-refused-before-the-pod`
- **Layers:** unit
- **WHEN** a session's line holds a source request whose source is the flow of another source request
- **THEN** the invocation is refused naming both requests and the source request that renders the same seeds
- **AND** no session is opened

#### Scenario: the landing of Civitai files is in the estimate when a choice names one
- **Key:** `cli:render-limit:the-landing-is-in-the-estimate-when-a-choice-names-a-civitai-file`
- **Layers:** unit
- **WHEN** the limit is estimated for a queue holding a render whose choice names a Civitai file, and for one
  holding none
- **THEN** the first estimate is the second's plus the configured time to land the files

## ADDED Requirements

### Requirement: A render whose choice names a Civitai file is refused before anything is rented when its key or its link is lacking

The system SHALL, before it opens a session, read the choice each queued render's approval names and, for a choice
naming a Civitai file, require the key `CIVITAI_API_KEY` names and ask for the file's link, refusing with nothing rented
when the key is absent or a link is refused; SHALL ask Civitai nothing and need no key for a queue naming no such file;
and SHALL land the files once the endpoint answers and before the first render, ending the session when they do
not land.

```
free pass ─▶ choices read ─▶ key ─▶ links asked ─▶ pod ─▶ endpoint answers ─▶ files land ─▶ renders ─▶ teardown
```

A key or a withdrawn file found after the pod is made has cost a boot, so both are found in the free pass
([D36](../../../docs/decisions.md#d36--a-render-session-is-isekai-render),
[D80](../../../docs/decisions.md#d80--a-civitai-file-lands-at-session-time-by-a-link-that-grants-one-file)). The key is
read where the session reads its environment, and gpunit is handed none of it.

#### Scenario: a queue naming a Civitai file needs the key
- **Key:** `cli:render-civitai:a-queue-naming-a-civitai-file-needs-the-key`
- **Layers:** unit
- **WHEN** a queue holds a render whose choice names a Civitai file and the environment holds no key
- **THEN** the session is refused naming the file and the key's name
- **AND** no session is opened

#### Scenario: a refused link ends the session before renting
- **Key:** `cli:render-civitai:a-refused-link-ends-the-session-before-renting`
- **Layers:** unit
- **WHEN** Civitai refuses the link of a file a queued choice names
- **THEN** the session is refused naming the file
- **AND** no session is opened

#### Scenario: a queue naming no Civitai file asks nothing
- **Key:** `cli:render-civitai:a-queue-naming-no-civitai-file-asks-nothing`
- **Layers:** unit
- **WHEN** no queued render's choice names a Civitai file and the environment holds no key
- **THEN** Civitai is not asked
- **AND** the session opens as it did

#### Scenario: the files land before the first render
- **Key:** `cli:render-civitai:the-files-land-before-the-first-render`
- **Layers:** unit
- **WHEN** a session renders a choice that names a Civitai file
- **THEN** the files land after the endpoint answers and before the first render
- **AND** a landing that fails ends the session with nothing rendered and the pod torn down

#### Scenario: the key reaches no session and no log
- **Key:** `cli:render-civitai:the-key-reaches-no-session-and-no-log`
- **Layers:** unit
- **WHEN** a session runs with the key in its environment
- **THEN** the environment handed to gpunit's session holds no key
- **AND** no line the session says holds it
