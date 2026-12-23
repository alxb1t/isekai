# Capability: `cli`

## Purpose

The command-line surface: one entry point whose stage verbs report every refusal a batch produced together, beside
the inspection verb `show`, the serving verb `ui` and the page verb `compare`. `--seed` and `--count` are
range-checked at parse time, so a bad one fails before a pod is touched; a flow's dials live in its manifest, and no
flag reaches them.

## Requirements

### Requirement: The pipeline surface is the only entry point, and its verbs are subcommands

The system SHALL expose the staged pipeline as subcommands of a module entry point, and that entry
point SHALL be the only command-line surface the system offers.

A pipeline that stops for a human needs verbs. Subcommands under one parser keep argument handling in one place,
and the entry point's import guard to one target
([D20](../../../docs/decisions.md#d20--the-entry-point-loads-no-third-party-package)).

#### Scenario: the pipeline verbs are reachable as subcommands
- **Key:** `cli:pipeline-surface:verbs-are-subcommands`
- **Layers:** unit
- **WHEN** the pipeline entry point is invoked with a subcommand
- **THEN** that stage runs

#### Scenario: the pipeline entry point needs no third-party import
- **Key:** `cli:pipeline-surface:entry-point-is-stdlib-only`
- **Layers:** unit
- **WHEN** the pipeline entry point is imported with third-party packages unavailable
- **THEN** the import succeeds
- **AND** the guard proving that condition is genuinely unavailable still holds

#### Scenario: an unknown subcommand is refused at parse time
- **Key:** `cli:pipeline-surface:unknown-verb-is-refused`
- **Layers:** unit
- **WHEN** an unrecognised subcommand is given
- **THEN** the invocation is refused before any work begins
- **AND** the available subcommands are listed

### Requirement: The rendering verb takes many photographs and either a count or explicit seeds

The system SHALL accept several run identifiers in one rendering invocation, SHALL accept either a
count of renders per photograph or an explicit list of seeds but not both, and SHALL default to the
count each photograph's newest approval states, one where it states none.

Rendering is where the money is, and a boot costs more than a render, so one photograph per invocation is mostly
overhead. Many identifiers let one boot serve a batch. With nothing asked for, the approval says how many, because
that is the number a person agreed to; one is the default where it says nothing, because the cheap option is what
happens then.

#### Scenario: several photographs render in one invocation
- **Key:** `cli:generate-signature:accepts-many-identifiers`
- **Layers:** unit
- **WHEN** several run identifiers are given
- **THEN** all of them are prepared and rendered in one invocation
- **AND** the endpoint is acquired once

#### Scenario: the count defaults to one
- **Key:** `cli:generate-signature:count-defaults-to-one`
- **Layers:** unit
- **WHEN** no count and no seed is given for a photograph whose approval states no count
- **THEN** one render is produced for it per approved flow
- **AND** its seed is drawn rather than fixed

#### Scenario: the count defaults to the approval's
- **Key:** `cli:generate-signature:count-defaults-to-the-approvals`
- **Layers:** unit
- **WHEN** no count and no seed is given for a photograph whose approval states a count of three
- **THEN** three renders are produced for it
- **AND** their seeds are drawn rather than fixed

#### Scenario: a count and explicit seeds cannot be combined
- **Key:** `cli:generate-signature:count-and-seed-are-exclusive`
- **Layers:** unit
- **WHEN** both a count and one or more seeds are given
- **THEN** the invocation is refused at parse time
- **AND** the message states that the two are alternatives

#### Scenario: a count or a seed out of range is refused at parse time
- **Key:** `cli:generate-signature:a-count-or-seed-out-of-range-is-refused`
- **Layers:** unit
- **WHEN** a count below one, a seed outside the sampler's unsigned 64-bit range,
  or a count or seed that is no integer is given
- **THEN** the invocation is refused at parse time
- **AND** the message says what is out of range

### Requirement: A new artifact version is requested explicitly

The system SHALL do nothing when a stage's artifact already exists, and SHALL require an explicit flag
to produce a new version. The flag SHALL produce the next version of every artifact its own verb writes,
and of no artifact another verb writes.

Deciding automatically would make an invocation that sometimes spends and sometimes does not, decided by a field
the operator did not look at; a flag puts the spend in the command line that caused it. Each verb writes only its
own artifacts, so its flag asks for exactly those
([D1](../../../docs/decisions.md#d1--stage--is-two-independent-verbs)).

#### Scenario: a repeat invocation does nothing
- **Key:** `cli:explicit-versions:repeat-invocation-is-a-no-op`
- **Layers:** unit
- **WHEN** a stage's command is invoked and its artifact exists
- **THEN** nothing is written and nothing is called
- **AND** the command reports that the stage is already complete

#### Scenario: the flag produces the next version
- **Key:** `cli:explicit-versions:flag-writes-the-next-version`
- **Layers:** unit
- **WHEN** the explicit flag is given
- **THEN** the next numbered artifact is written
- **AND** the previous one is unchanged

#### Scenario: the caption verb's flag writes the next prose and no tag list
- **Key:** `cli:explicit-versions:the-caption-flag-writes-prose-only`
- **Layers:** unit
- **WHEN** `caption` is given the flag for a run that holds prose and both tag lists
- **THEN** the next prose is written
- **AND** neither tag list gains a version

#### Scenario: the tag verb's flag writes both tag lists and no prose
- **Key:** `cli:explicit-versions:the-tag-flag-writes-both-lists`
- **Layers:** unit
- **WHEN** `tag` is given the flag for a run that holds prose and both tag lists
- **THEN** the next version of each tag list is written
- **AND** the prose gains no version

### Requirement: Re-running every command is the whole of resume

The system SHALL make running the pipeline's commands a second time, with the same arguments, change
no byte of the run directory and make no external call.

There is no state machine, so there is nothing to corrupt and nothing to repair. A crashed process, a
closed laptop and a week-long pause are the same event, and the answer to all three is the same
invocation. This is also the only assertion that can prove the state model works, and it needs no GPU
and no network.

#### Scenario: a second full pass changes nothing and calls nothing
- **Key:** `cli:resume:second-pass-is-inert`
- **Layers:** unit
- **WHEN** every pipeline command is run against a complete run, and then run again
- **THEN** not one byte of the run directory differs
- **AND** not one external call is made

### Requirement: Inspection prints the run directory with its provenance

The system SHALL provide a command that prints a run's artifacts, which version is active for each
stage, and what produced each one, listing the photograph's description under `photo/` once, before the flows. It
SHALL list every failure record under the stage or render group that holds it, and SHALL name every file or directory
below `photo/` or a flow's directory that it does not read, a caption or tag list left under a flow among them. It
SHALL read a run whose description sits under its flows as it reads any other.

A filename carries only what resume decides on, which leaves a directory that is precise and unreadable.
This command is what a person reads instead — and it is also the answer to "where is this run", which is
why no progress file is needed before something other than a human is watching. It reads a run in any
state, so a failure it hides, or a name it skips, is a run it describes as other than it is.

#### Scenario: inspection names the active version for each stage
- **Key:** `cli:show:active-version-is-marked`
- **Layers:** unit
- **WHEN** a run is inspected
- **THEN** each stage's versions are listed and the active one is marked
- **AND** approval is shown where the concept applies

#### Scenario: inspection reports what produced each artifact
- **Key:** `cli:show:producers-are-reported`
- **Layers:** unit
- **WHEN** a run is inspected
- **THEN** each artifact's producer is shown
- **AND** artifacts produced by different implementations are distinguishable in the output

#### Scenario: a frame it cannot read is marked
- **Key:** `cli:show:an-unreadable-frame-is-marked`
- **Layers:** unit
- **WHEN** a run's frame is unreadable, declares an unknown version, or lacks its photograph
- **THEN** the report marks the frame with its refusal in place of the photograph line
- **AND** it lists the run's flows and artifacts as it would otherwise

#### Scenario: failure records are listed under their stage
- **Key:** `cli:show:failure-records-are-listed`
- **Layers:** unit
- **WHEN** a stage or a render group holds failure records
- **THEN** each record is listed under it with its version, its attempt and its kind
- **AND** a stage whose only content is failure records is not reported as empty

#### Scenario: a name it does not read is named
- **Key:** `cli:show:an-unread-name-is-named`
- **Layers:** unit
- **WHEN** a flow's directory, a stage directory or the render outputs hold a file or directory the report does not read
- **THEN** the report names it as not read
- **AND** it lists the run's artifacts as it would otherwise

#### Scenario: the description is listed once, before the flows
- **Key:** `cli:show:the-description-is-listed-once`
- **Layers:** unit
- **WHEN** a run holding a description and two flows is inspected
- **THEN** `photo/`'s caption and tag lists are listed once, before either flow's stages
- **AND** a caption left under a flow is named as not read

### Requirement: Every refusal names the action that would resolve it

The system SHALL end every refusal with the action the operator can take, and SHALL NOT name an action
this build cannot perform.

This generalises the posture the evaluator already takes for a missing optional dependency: the failure
states the command that fixes it. A refusal that names a remedy the build does not have is worse than
one that names none, because it sends the operator looking for something that is not there.

#### Scenario: a refusal states a remedy
- **Key:** `cli:refusals:refusal-names-the-remedy`
- **Layers:** unit
- **WHEN** any pipeline command refuses
- **THEN** the message names the action that would resolve it
- **AND** that action is available in this build

#### Scenario: a refusal exits with a failure status
- **Key:** `cli:refusals:refusal-exits-non-zero`
- **Layers:** unit
- **WHEN** any pipeline command refuses
- **THEN** the process exits with a failure status
- **AND** the reason is written to the error stream

### Requirement: A flow manifest is refused at load when its declarations do not resolve

The system SHALL refuse a flow manifest that names a node role whose id is absent from that flow's own
graph, and SHALL refuse one that omits a dial the roles it declares require. Both refusals SHALL happen
at load, before any endpoint is contacted and before any input is transferred.

A manifest not checked at load is checked by a render, which spends a rented GPU and an uploaded photograph on a
typo and fails as a bare lookup error no refusal collects. The dial check follows the roles a flow declares, not a
fixed list: a flow with no identity leg declares none of that leg's dials.

#### Scenario: a role naming a node the graph does not carry is refused
- **Key:** `cli:manifest:a-dangling-node-id-is-refused-at-load`
- **Layers:** unit
- **WHEN** a flow manifest names a node role whose id is absent from that flow's graph
- **THEN** loading it is refused naming the role and the id
- **AND** no endpoint is contacted and no input is transferred

#### Scenario: every role a tracked flow names resolves in its own graph
- **Key:** `cli:manifest:every-tracked-role-resolves`
- **Layers:** unit
- **WHEN** each tracked flow is loaded
- **THEN** every node id its roles name is present in that flow's graph

#### Scenario: every dial a tracked flow declares is one its roles read
- **Key:** `cli:manifest:every-tracked-dial-is-read`
- **Layers:** unit
- **WHEN** each tracked flow is loaded
- **THEN** every dial the roles it declares require is present in its manifest

### Requirement: A comparison page shows every run's photograph beside its renders

The system SHALL offer a verb that, given a collection directory holding a `runs/` directory, writes one HTML page into
that collection directory showing, for each run, the run's photograph and every render of each flow's latest approval,
each render labelled by its flow and seed and carrying the positive prompt it came from, with the photograph's one
caption, naming no flow, and a run without a render marked. The page SHALL link every image by a path relative to
itself and SHALL embed none. The verb SHALL print only the page's path, and SHALL refuse, naming the directory, a
collection directory that holds no `runs/`.

A batch ends in a question a person answers by eye: which flow kept whom. The page answers it without an agent
reading the run directories. Linking keeps the page small and every image where the run put it; printing only the
path lets an agent hand the page over unread.

#### Scenario: the page links each photograph to its renders
- **Key:** `cli:compare:the-page-links-photographs-to-renders`
- **Layers:** unit
- **WHEN** the verb is run on a collection whose runs hold renders from more than one flow
- **THEN** the page holds one entry per run, with its photograph and each flow's renders labelled by flow and seed
- **AND** every image is linked by a relative path and none is embedded

#### Scenario: a run with no render is marked
- **Key:** `cli:compare:a-run-without-a-render-is-marked`
- **Layers:** unit
- **WHEN** a run in the collection has no render for a flow
- **THEN** its entry says so for that flow
- **AND** the page is still written

#### Scenario: the verb prints only the page's path
- **Key:** `cli:compare:only-the-path-is-printed`
- **Layers:** unit
- **WHEN** the verb writes the page
- **THEN** its standard output is the page's path and nothing else

#### Scenario: a batch with no runs is refused
- **Key:** `cli:compare:a-batch-without-runs-is-refused`
- **Layers:** unit
- **WHEN** the verb is given a directory that holds no `runs/`
- **THEN** it refuses naming the directory
- **AND** nothing is written

### Requirement: Assigning a flow writes its run and the flow's empty directory, and nothing else

The system SHALL offer a verb that, for each named flow and source, creates the source's run when absent and that
flow's empty directory in it, calls no model and writes no other file, and does nothing for a flow already
assigned. With `--remove` it SHALL delete a flow's directory only while it is empty, and SHALL refuse, naming the
run and the flow, when it is not.

A tick is the operator's choice, written as the layout's own fact: a run holding a flow's directory is assigned to
it. Unticking may not delete work, so only an empty directory goes.

#### Scenario: assigning creates the run and the flow's directory
- **Key:** `cli:assign:assigning-creates-the-run-and-the-flow`
- **Layers:** unit
- **WHEN** a flow is assigned to a source with no run
- **THEN** the run exists with the flow's directory, empty
- **AND** no other file is written and no model is called

#### Scenario: assigning an assigned flow writes nothing
- **Key:** `cli:assign:assigning-again-writes-nothing`
- **Layers:** unit
- **WHEN** a flow already assigned is assigned again
- **THEN** no file changes

#### Scenario: removing an empty assignment deletes its directory
- **Key:** `cli:assign:removing-an-empty-flow-deletes-it`
- **Layers:** unit
- **WHEN** an assigned flow whose directory is empty is removed
- **THEN** that directory is gone

#### Scenario: removing a prepared flow is refused
- **Key:** `cli:assign:removing-a-prepared-flow-is-refused`
- **Layers:** unit
- **WHEN** a flow whose directory holds a file is removed
- **THEN** the invocation is refused naming the run and the flow
- **AND** no file changes

### Requirement: A stage verb reports its progress as JSON lines when asked

The system SHALL, when `tag`, `caption` or `sheet` is given `--progress json`, print one JSON object per line on
standard output for each item's start, completion and refusal, naming the run, the stage, the state, the flow for
`sheet`, and, for a refusal, its message; it SHALL print its human lines on standard error instead. Without the flag,
its output SHALL be unchanged.

A program reading a stage's progress reads a format meant for it, never sentences meant for a person. A caption and
a tag list are the photograph's, so their lines name no flow.

```
{"run": "0d4b7e6fb2a8_portrait", "stage": "caption", "state": "start"}
{"run": "0d4b7e6fb2a8_portrait", "stage": "caption", "state": "done"}
{"run": "0d4b7e6fb2a8_portrait", "flow": "summon-anime-wai", "stage": "sheet", "state": "done"}
```

#### Scenario: each item reports its start and its end
- **Key:** `cli:progress:each-item-reports-start-and-end`
- **Layers:** unit
- **WHEN** a stage verb runs over a run with `--progress json`
- **THEN** standard output holds a `start` line and a `done` line for that run, each one JSON object
- **AND** the human lines are on standard error

#### Scenario: a refusal is a line with its message
- **Key:** `cli:progress:a-refusal-is-a-line`
- **Layers:** unit
- **WHEN** an item refuses under `--progress json`
- **THEN** a `refused` line carries its message
- **AND** the other items still report

#### Scenario: without the flag the output is unchanged
- **Key:** `cli:progress:without-the-flag-nothing-changes`
- **Layers:** unit
- **WHEN** a stage verb runs without `--progress`
- **THEN** standard output holds its human lines

#### Scenario: a photograph's line names no flow
- **Key:** `cli:progress:a-photographs-line-names-no-flow`
- **Layers:** unit
- **WHEN** `tag` or `caption` runs over a run with `--progress json`
- **THEN** its lines carry no flow
- **AND** a `sheet` line names its flow

### Requirement: A render with no request renders every approval short of its count

The system SHALL, when the rendering verb names one or more collections' runs roots, no request and no `--videos`,
render in one session, collection after collection in the order named, for every run of each and every flow its
directory holds whose newest approval holds fewer images than its count; SHALL skip a run that has no directory for a
flow; and SHALL leave out a flow a run holds without an approval, naming the run and the flow on standard error. A
request `<flow>=<count|source>` SHALL keep its meaning beside one runs root, and SHALL be refused beside a second. Each
`--without <runs>/<run-id>/<flow>` SHALL take that run's flow out of what renders, and a damaged approval it names SHALL
be refused all the same; a `--without` under no runs root the verb names, one naming no run's flow, and one beside a
request SHALL be refused before anything is rented. The command the session's limit names for the rest SHALL carry
each `--without`.

The operator approves what to render, so the verb renders what is approved and not yet made. A source may hold only some
flows, and a draft still being corrected waits for its approval rather than holding up the rest. One boot serves every
collection named, so a second collection costs its images and no second pod. A photograph taken out of a session is the
operator's choice for that session alone, so it is a flag and not an edit of the approval; the Render dialog's removal
is this flag ([D3](../../../docs/decisions.md#d3--the-hand-path-stays)).

#### Scenario: what is short is rendered
- **Key:** `cli:render-short:what-is-short-is-rendered`
- **Layers:** unit
- **WHEN** a runs root holds an approval of count two with one image and another with its two
- **THEN** one image is rendered, for the first
- **AND** nothing is rendered for the second

#### Scenario: a run without the flow is skipped
- **Key:** `cli:render-short:a-run-without-the-flow-is-skipped`
- **Layers:** unit
- **WHEN** a run holds no directory for a flow another run is approved in
- **THEN** that run is not rendered for the flow and is not refused

#### Scenario: an unapproved flow is left out
- **Key:** `cli:render-short:an-unapproved-flow-is-left-out`
- **Layers:** unit
- **WHEN** a run holds a flow's directory and no approval for it, and another run's approval is short
- **THEN** the other run is rendered and the first is not
- **AND** standard error names the run and the flow left out

#### Scenario: many collections render in one session
- **Key:** `cli:render-short:many-collections-render-in-one-session`
- **Layers:** unit
- **WHEN** the verb names two collections' runs roots, each short of an image
- **THEN** one session renders both, the first collection's lines before the second's
- **AND** a request beside the two runs roots is refused before anything is rented

#### Scenario: a flow named by --without is not rendered
- **Key:** `cli:render-short:a-flow-named-without-is-not-rendered`
- **Layers:** unit
- **WHEN** two runs' approvals are short and `--without` names the second's flow
- **THEN** the first is rendered and the second is not
- **AND** the quote over the runs root counts the first's images alone

#### Scenario: a --without naming nothing in the session is refused
- **Key:** `cli:render-short:a-without-naming-nothing-is-refused`
- **Layers:** unit
- **WHEN** a `--without` sits under a runs root the verb does not name, or names no run's flow
- **THEN** the verb is refused, naming the `--without`
- **AND** nothing is rented

#### Scenario: a --without beside a request is refused
- **Key:** `cli:render-short:a-without-beside-a-request-is-refused`
- **Layers:** unit
- **WHEN** the verb names a request and a `--without`
- **THEN** the verb is refused before anything is rented

#### Scenario: a damaged approval taken out is still refused
- **Key:** `cli:render-short:a-damaged-approval-taken-out-is-refused`
- **Layers:** unit
- **WHEN** a `--without` names a run's flow whose approval holds a count no render takes
- **THEN** the session is refused, naming the approval
- **AND** nothing is rented

#### Scenario: the retry the limit names keeps each --without
- **Key:** `cli:render-short:the-retry-keeps-without`
- **Layers:** unit
- **WHEN** a session given a `--without` reaches its limit
- **THEN** the command it names for the rest carries the same `--without`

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

### Requirement: A render session reports its steps as JSON lines when asked

The system SHALL, when the rendering verb is given `--progress json`, print one JSON object per line on standard
output as the session opens its pod, renders each image and tears its pod down, each naming its step, its state and,
for an image, its number of the total, and SHALL report the teardown of a session that ends in a refusal; it SHALL
print its human lines on standard error instead.

The surface shows a session as the verb reports it, so a session that never reported its teardown would read as one
still billing.

#### Scenario: a session reports each image of the total
- **Key:** `cli:render-progress:each-image-of-the-total`
- **Layers:** unit
- **WHEN** a session renders two images with `--progress json`
- **THEN** standard output holds a line for image one of two and image two of two
- **AND** a line for the teardown's end

#### Scenario: a refused session reports its teardown
- **Key:** `cli:render-progress:a-refused-session-reports-its-teardown`
- **Layers:** unit
- **WHEN** a session's endpoint never answers, with `--progress json`
- **THEN** its last line on standard output is the teardown's end

### Requirement: The approve verb cancels an approval with `--cancel`

The system SHALL take `--cancel` on `isekai approve`, cancelling each named run's approval in each named flow through
the review stage, SHALL answer each run on its own so one refusal stops no other, SHALL refuse a run whose runs root a
render session holds, cancelling nothing in it, as the app's cancel does, and SHALL refuse `--cancel` beside `--from`.

A cancel is the review stage's act and decides nothing about a render, so the verb asks for one before it calls the
stage; a collection is many runs, and one refused run must not cost the rest.

#### Scenario: each run is cancelled on its own
- **Key:** `cli:approve-cancel:each-run-on-its-own`
- **Layers:** unit
- **WHEN** `approve --cancel` names a cancellable run and a run with a prompt
- **THEN** the first is a draft again and the second is refused naming its prompt

#### Scenario: cancel beside from is refused
- **Key:** `cli:approve-cancel:not-beside-from`
- **Layers:** unit
- **WHEN** `approve` is given `--cancel` and `--from`
- **THEN** it is refused before any run is read

#### Scenario: a running render refuses the cancel of its runs root
- **Key:** `cli:approve-cancel:a-running-render-refuses-it`
- **Layers:** unit
- **WHEN** `approve --cancel` names a cancellable run under a runs root a render session holds,
  and one under another root
- **THEN** the first is refused, saying a render session is running, and its approval stays
- **AND** the second is a draft again

### Requirement: A render session writes its record into the collection, from its start to its end

The system SHALL, once a render session asks for a pod, write a record to each collection's `sessions/` folder it
renders, beside its log, every record holding the session's id and naming the other collections in `collections`, named
by the session's id — the id `--session` gives, else the start in UTC as `20261024T091200Z` — and SHALL replace a record
whole as each of its collection's images lands and as the session ends, the pod's and the teardown's steps in every
record; the session's log lines SHALL go to every collection's log, and every record SHALL name the complete
traversal in `collection_order`, including its own collection. The record SHALL hold the id, the start, the end,
the limit, what each flow was asked to render and what it plans for each photograph, the pod's and the teardown's steps,
each image as its run digest, flow, version and seed in order, and the outcome — running, done, stopped or failed, with
its message — and no price. A session refused before anything is rented SHALL write no record. An existing id SHALL be
refused without replacing its record or asking for a pod, including when concurrent starts choose the same id.
A session gpunit refuses after it asks for a pod, rented or not, SHALL end its record failed with gpunit's reason,
and SHALL exit with gpunit's code.

The state of a session lives on disk, so a page, a second tab, a restarted surface and a render started in the
terminal all read the same truth; no price follows the quote. gpunit's code says its refusal's kind, so a caller tells
no card in stock from no card that fits without reading the log.

```
free checks ─▶ claim id + lifetime lock ─▶ running record ─▶ images ─▶ ended record ─▶ release lock
                    └ occupied ─▶ refuse without asking for a pod
```

#### Scenario: a session writes its record
- **Key:** `cli:render-session:a-session-writes-its-record`
- **Layers:** unit
- **WHEN** a session renders two images
- **THEN** its record names both images in order and the outcome done
- **AND** it holds no price

#### Scenario: the record follows each image
- **Key:** `cli:render-session:the-record-follows-each-image`
- **Layers:** unit
- **WHEN** a session has rendered its first of two images
- **THEN** its record reads running, with that one image

#### Scenario: the given id names the record
- **Key:** `cli:render-session:the-given-id-names-the-record`
- **Layers:** unit
- **WHEN** a session is run with `--session 20261024T091200Z`
- **THEN** its record is `sessions/20261024T091200Z.json`

#### Scenario: a refusal before renting writes no record
- **Key:** `cli:render-session:a-refusal-before-renting-writes-none`
- **Layers:** unit
- **WHEN** a session is refused before it asks for a pod
- **THEN** no record is written

#### Scenario: an owned id is refused
- **Key:** `cli:render-session:an-owned-id-is-refused`
- **Layers:** unit
- **WHEN** another session chooses an id whose record already exists, explicitly or automatically
- **THEN** it refuses before asking for a pod and leaves the existing record unchanged

#### Scenario: concurrent starts reserve one record
- **Key:** `cli:render-session:concurrent-starts-reserve-one-record`
- **Layers:** unit
- **WHEN** concurrent starts choose the same unused id
- **THEN** exactly one owns the complete record and the other refuses

#### Scenario: the record plans each photograph
- **Key:** `cli:render-session:the-record-plans-each-photograph`
- **Layers:** unit
- **WHEN** a session is asked for two images of one run and one of another
- **THEN** its record plans each run and flow with its number of images

#### Scenario: each collection holds its record
- **Key:** `cli:render-session:each-collection-holds-its-record`
- **Layers:** unit
- **WHEN** a session renders two collections
- **THEN** each collection's record holds the shared id, its own images and plan, and the complete collection order
- **AND** both records hold the pod's and the teardown's steps, and both logs the session's lines

#### Scenario: a refused session exits with gpunit's code
- **Key:** `cli:render-session:a-refused-session-exits-with-gpunits-code`
- **Layers:** unit
- **WHEN** gpunit refuses a session for no card in stock
- **THEN** the verb exits 4
- **AND** its record ends failed with gpunit's reason

### Requirement: The draft verb drafts a flow from image paths, and writes every draft or none

The system SHALL offer `isekai draft --flow FLOW <image>…`, which reads from each image path its run, flow, approval and
seed, checks every image before writing anything — the image exists, its approval can be read, the target holds no
waiting draft with edits of its own, and no two images share a run and target — and then writes, through the review
stage, a revision where `FLOW` is the image's own flow and a draft from its approval where it is another, assigning a
target with no sheet and filling its sheet from the photograph's tags, and copying another flow's image into the
target's sources; when any check fails it SHALL write nothing and name every image that failed, with its reason. It
SHALL tell two images' runs apart by the identity of their directories, never by the text of their paths.

An image's path names everything a draft needs but its target, so the verb takes nothing else. A selection is drafted
whole or not at all, so a retry after a fix does not meet the drafts the first try wrote. A target with no sheet needs
no Prepare: the photograph's tags are every flow's.

#### Scenario: every image is revised
- **Key:** `cli:revise:every-image-is-revised`
- **Layers:** unit
- **WHEN** the verb is given two images from different runs and their own flow
- **THEN** each run's flow gains a revision of its image

#### Scenario: one refusal writes nothing
- **Key:** `cli:revise:one-refusal-writes-nothing`
- **Layers:** unit
- **WHEN** one image given has its target's edited draft waiting, an unreadable approval, or another's run and target
- **THEN** no draft is written for any image
- **AND** the refusal names that image and its reason

#### Scenario: a target with no sheet is assigned and filled first
- **Key:** `cli:review-from:a-target-with-no-sheet-is-filled-first`
- **Layers:** unit
- **WHEN** `draft --flow` names a target an image's run is not assigned to
- **THEN** the target is assigned, its sheet filled from the photograph's tag list, and its draft written
- **AND** no caption or tag list is written for the target

#### Scenario: another flow is drafted from the image
- **Key:** `cli:draft:another-flow-is-drafted-from-the-image`
- **Layers:** unit
- **WHEN** the verb is given a summon image and another flow
- **THEN** the target's draft holds the image's approval's shared fields and its seed, and records no image
- **AND** the target's sources hold a copy of the image under the draft's number

### Requirement: A stage verb on a flow requires the flows it acts on, and the photograph's verbs take none

The system SHALL require a flow selection on every stage verb that acts on a flow — filling a sheet, reviewing,
approving and rendering — SHALL accept the selection more than once in a single invocation, and SHALL refuse an
invocation that names none, naming the flows that are tracked. It SHALL NOT fall back to every tracked flow. It SHALL
refuse a flow that is not tracked, at the point of selection, naming the flows that are. The tagging and reading verbs
act on the photograph: they SHALL take no flow, and SHALL refuse an invocation naming one before any artifact is
written, naming the command without it.

The flow supplies what a stage reads — its schema, its graph and its dials — so a stage on a flow cannot act without
one, and every tracked flow is an unbounded default that spends at the last verb. The selection repeats because flows
batch: every flow named in one rendering invocation shares one boot. A photograph's caption and tag lists are every
flow's, so a flow named to them selects nothing, and a stale command is refused rather than passed silently. The
serving verb is not a stage verb: it serves the flows its configuration offers, of every collection, and its page
selects one.

#### Scenario: a stage verb without a flow is refused
- **Key:** `cli:flow-selection:a-stage-verb-requires-a-flow`
- **Layers:** unit
- **WHEN** a stage verb that acts on a flow is invoked with no flow named
- **THEN** the invocation is refused
- **AND** the message lists the tracked flows

#### Scenario: the selection repeats
- **Key:** `cli:flow-selection:the-flag-is-repeatable`
- **Layers:** unit
- **WHEN** a stage verb is given more than one flow
- **THEN** every named flow is acted on in that one invocation
- **AND** no named flow is silently dropped

#### Scenario: every stage verb on a flow accepts it
- **Key:** `cli:flow-selection:every-stage-verb-accepts-it`
- **Layers:** unit
- **WHEN** each stage verb on a flow — `sheet`, `review`, `approve` and `generate` — is invoked with a flow named
- **THEN** none of them rejects the flag as unrecognised
- **AND** `tag`, `caption` and the inspection verb are the ones that refuse it

#### Scenario: the photograph's verbs refuse a flow
- **Key:** `cli:flow-selection:the-photographs-verbs-refuse-a-flow`
- **Layers:** unit
- **WHEN** `tag` or `caption` is given a flow
- **THEN** the invocation is refused, naming the command without it
- **AND** nothing is written

#### Scenario: an untracked flow is refused at selection
- **Key:** `cli:flow-selection:an-untracked-flow-is-refused`
- **Layers:** unit
- **WHEN** a stage verb names a flow that is not tracked
- **THEN** the invocation is refused naming that flow
- **AND** the message lists the flows that are tracked

#### Scenario: one flow's refusal leaves the input's other flows
- **Key:** `cli:flow-selection:one-flows-refusal-leaves-the-others`
- **Layers:** unit
- **WHEN** a stage verb names more than one flow, and one of them refuses for an input
- **THEN** the input's other named flows are still acted on
- **AND** every refusal is reported together at the end

### Requirement: Every seam is resolved with no flow, on the configured model, and constructs nothing until it is asked

The system SHALL resolve every seam a stage reaches — the reader and each tagger — with no flow, SHALL run the reader
and the hosted tagger on the one model the caption config names, and SHALL construct nothing until a verb asks for a
seam. A front end that serves no hosted-model stage SHALL remain able to compose a wiring with none of them at all, and
SHALL refuse naming the seam if a verb that needs one is then invoked through it.

The reader and the taggers read the photograph, never a flow, so nothing a flow holds could select one. Which model
answers is a claim the library makes once, in its caption config
([D6](../../../docs/decisions.md#d6--ollama-at-a-fixed-local-address-on-a-checked-model)); a seam reading a file this
build pins makes no such claim, and no manifest names its files. A front end that only reviews sheets composes no seam
rather than fabricating doubles.

#### Scenario: a wiring composed without a hosted-model seam still refuses by name
- **Key:** `cli:resolution:uncomposed-seam-refuses-by-name`
- **Layers:** unit
- **WHEN** a verb that reaches a hosted model is invoked through a wiring composed without one
- **THEN** it refuses naming the seam and what that seam does
- **AND** no double is substituted for it

#### Scenario: the pinned tagger resolves with no flow
- **Key:** `cli:resolution:the-pinned-tagger-needs-no-flow`
- **Layers:** unit
- **WHEN** the tag verb runs
- **THEN** the local tagger is resolved and runs
- **AND** no flow's manifest names any of the local tagger's files

#### Scenario: the reader and the hosted tagger run the configured model
- **Key:** `cli:resolution:one-command-one-model`
- **Layers:** unit
- **WHEN** the reader and the hosted tagger are resolved
- **THEN** each runs the model the caption config names

### Requirement: The migrate verb copies each run's description into photo/ once, and leaves the old files

The system SHALL offer `isekai migrate`, which walks the default runs root and every collection's runs root in the
library, or the one runs root `--runs` names, and for each run copies into `photo/`, byte for byte, each kind of
description its flows hold that `photo/` lacks — the caption, the WD14 list and the hosted tags — printing one line per
run. A tag list's kind SHALL be copied only where every flow holding it holds the same numbered lists with the same
tags, under the same numbers; the caption SHALL be the newest any flow holds. A run whose flows' lists differ SHALL be
refused by name, naming the kind and the flows, and nothing of it copied. It SHALL leave every file it copies from in
place, SHALL copy each kind whole or not at all, and run a second time SHALL change nothing.

```
runs/<id>/summon-anime-wai/wd14/001.json ─┐ equal lists ──▶ runs/<id>/photo/wd14/001.json
runs/<id>/control-anime-wai/wd14/001.json ┘ else the run is refused, nothing copied
runs/<id>/<flow>/captions/<newest>       ──────────────▶ runs/<id>/photo/captions/001.json
```

The tag lists come from one pinned model, one floor and one prompt at temperature 0, so lists that differ mean
something changed between two tagging passes, and the operator decides which holds. Each flow was captioned on its own,
so two captions may differ in wording; the newest is the latest reading. A list keeps its number, so a sheet's record
of the list it was filled from names the same list under `photo/`. The old files stay, so nothing is lost until the
operator deletes them.

#### Scenario: a second run changes nothing
- **Key:** `cli:migrate:a-second-run-changes-nothing`
- **Layers:** unit
- **WHEN** `isekai migrate` runs twice over a library
- **THEN** the second run changes no byte
- **AND** it reports each run already migrated

#### Scenario: the old files stay
- **Key:** `cli:migrate:the-old-files-stay`
- **Layers:** unit
- **WHEN** a run is migrated
- **THEN** every caption and tag list under its flows is unchanged
- **AND** `photo/` holds a copy of each kind they hold

#### Scenario: lists that differ refuse the run
- **Key:** `cli:migrate:differing-lists-refuse-the-run`
- **Layers:** unit
- **WHEN** two flows of a run hold different WD14 lists
- **THEN** the run is refused, naming the kind and the flows
- **AND** nothing is copied for it

#### Scenario: the newest caption is kept
- **Key:** `cli:migrate:the-newest-caption-is-kept`
- **Layers:** unit
- **WHEN** two flows of a run hold captions written at different times
- **THEN** `photo/captions/` holds the newer, byte for byte

#### Scenario: a list keeps its number
- **Key:** `cli:migrate:a-list-keeps-its-number`
- **Layers:** unit
- **WHEN** a run's flows hold WD14 lists numbered 001 and 002
- **THEN** `photo/wd14/` holds both, under the same numbers

#### Scenario: every collection is walked
- **Key:** `cli:migrate:every-collection-is-walked`
- **Layers:** unit
- **WHEN** the library holds two collections with runs to migrate
- **THEN** one line is printed for each run of each
- **AND** `--runs` walks the one runs root it names instead

#### Scenario: a kind is copied whole or not at all
- **Key:** `cli:migrate:a-kind-is-copied-whole`
- **Layers:** unit
- **WHEN** a run holds a partial copy a stopped migration left
- **THEN** the next run replaces it with the whole kind

### Requirement: The discard verb deletes a render named by its image path

The system SHALL offer `isekai discard <image>`, which reads the run, flow, approval and seed from the image's path,
deletes the image's own thumbnail from the cache of the library whose collection holds the run, discards the render
through the render stage, then, where that removed an approval's group, deletes that approval and what goes with it,
as the render stage's discard says — older approvals with no render, the newest's waiting draft and, once no approval
is left, the flow's sheets — writing no draft; it prints each path it deleted, a run's file from its runs root and a
thumbnail from its library. A render's edits and videos go with it, a path that is an edit's image SHALL discard that
edit, every edit made from it and their videos, as the edit stage's discard says, and a path that is a video's SHALL
discard that video alone; each discards nothing else. A path that names no render, edit or video SHALL be refused,
naming the form each one's path takes, the verb exiting 1 and deleting nothing; so SHALL a discard while a render
session holds the image's runs root, a collection's or not, as the app's delete is for a collection.

The hand path stays ([D3](../../../docs/decisions.md#d3--the-hand-path-stays)): the page's Delete is this verb's act,
run in the server's process. An image's path names everything a discard needs, so the verb takes nothing else.

#### Scenario: the render and its thumbnail are deleted
- **Key:** `cli:discard:the-render-and-its-thumbnail-are-deleted`
- **Layers:** unit
- **WHEN** the verb is given the path of a render in a collection's run whose thumbnail is cached
- **THEN** the image, its record and the thumbnail are deleted
- **AND** each deleted path is printed, and the verb exits 0

#### Scenario: the last render takes its approval with it
- **Key:** `cli:discard:the-last-render-takes-its-approval`
- **Layers:** unit
- **WHEN** the verb is given the path of the only render of the flow's only approval, its prompt assembled
- **THEN** the group, the prompt, the approval, the sheet and the emptied directories are deleted, each printed
- **AND** no draft is written, and the flow's directory is left empty
- **AND** another collection's thumbnail of the same photograph and seed stays

#### Scenario: a running render refuses it
- **Key:** `cli:discard:a-running-render-refuses-it`
- **Layers:** unit
- **WHEN** the verb is given the path of a render in a collection whose render session holds its record's lock
- **THEN** it exits 1, saying a render session is running
- **AND** the image, its record and its thumbnail are not deleted

#### Scenario: a running render beside a plain runs root refuses it
- **Key:** `cli:discard:a-session-beside-a-plain-runs-root-refuses-it`
- **Layers:** unit
- **WHEN** the verb is given the path of a render under a runs root no collection holds, a render session holding the
  lock of its record beside that root
- **THEN** it exits 1, saying a render session is running
- **AND** the image and its record are not deleted

#### Scenario: a path naming no render is refused
- **Key:** `cli:discard:a-path-naming-no-render-is-refused`
- **Layers:** unit
- **WHEN** the verb is given a path that is no render, edit or video
- **THEN** it exits 1, naming the path and the forms a render's, an edit's and a video's path take
- **AND** no file is deleted

#### Scenario: an edit's path discards the edit
- **Key:** `cli:discard:an-edits-path-discards-the-edit`
- **Layers:** unit
- **WHEN** the verb is given the path of an edit's image beside its render
- **THEN** the edit's image, record and composite are deleted, each printed, and the verb exits 0
- **AND** the render and its approval stay

#### Scenario: a render takes its edits with it
- **Key:** `cli:discard:a-render-takes-its-edits-with-it`
- **Layers:** unit
- **WHEN** the verb is given the path of a render that has an edit
- **THEN** the edit's image, record and composite are deleted with the render, each printed

#### Scenario: a render takes its edits' thumbnails with it
- **Key:** `cli:discard:a-render-takes-its-edits-thumbnails-with-it`
- **Layers:** unit
- **WHEN** the verb is given the path of a render with two edits, the thumbnails of the render and each edit cached
- **THEN** each of those thumbnails is deleted and printed after the run's files, the render's first
- **AND** another collection's thumbnails of the same images stay

#### Scenario: an edit takes its own thumbnail and its chain's
- **Key:** `cli:discard:an-edit-takes-its-own-thumbnail-and-its-chains`
- **Layers:** unit
- **WHEN** the verb is given the path of an edit that another edit was made from, the thumbnails of both cached
- **THEN** both thumbnails are deleted and printed after the run's files, in the edits' order
- **AND** the render's thumbnail stays

#### Scenario: a video's path discards the video
- **Key:** `cli:discard:a-videos-path-discards-the-video`
- **Layers:** unit
- **WHEN** the verb is given the path of a queued video beside its render, the clip not yet made
- **THEN** the video's record is deleted and printed, and the verb exits 0
- **AND** the render and its approval stay

### Requirement: The prepare verb takes each photograph through tagging, reading and its cells' sheets in turn

The system SHALL offer a `prepare` verb over cells, each named `<run-id>/<flow>`, that takes each photograph, in the
order its first cell is named, through tagging — only when one of its cells' flows declares the tagger — then
reading, then the sheet of each of its cells in the order named, before it starts the next photograph. It SHALL tag
and read a photograph once however many of its cells are named, and SHALL open the local tagger at most once per
invocation. It SHALL refuse the whole invocation, before any run is opened, when a cell is not `<run-id>/<flow>`, names
a flow that is not tracked, naming the tracked flows, or names no run under the runs root. A cell whose flow directory
is absent when its sheet's turn comes SHALL refuse, naming the command that assigns it, and nothing SHALL be written
for that cell. Each refusal SHALL cost only its own step, and every refusal SHALL be reported together at the end.
With `--progress json` it SHALL print the lines `tag`, `caption` and `sheet` print, a photograph's naming no flow and a
sheet's naming its flow.

A photograph's sheet is ready as soon as that photograph is, so review can begin on the first while the rest prepare.
One local model reads every photograph, so they go one after another. The tagger's load hashes and reads a large
graph, so it is paid once. A cell is named whole because each photograph's assigned flows differ, and a cell unticked
since it was named is the operator's choice, never one to undo by making its directory again.

```
prepare r1/summon r2/summon r2/conjure
  r1  tag ─▶ caption ─▶ sheet summon
  r2  tag ─▶ caption ─▶ sheet summon ─▶ sheet conjure
```

#### Scenario: each photograph is prepared before the next is tagged
- **Key:** `cli:prepare:each-photograph-in-turn`
- **Layers:** unit
- **WHEN** `prepare` runs over cells of two photographs with `--progress json`
- **THEN** the first photograph's `tag`, `caption` and `sheet` lines all come before the second photograph's first
  line
- **AND** each photograph's lines come in the order tag, caption, sheet

#### Scenario: a photograph is tagged and read once for all its cells
- **Key:** `cli:prepare:a-photograph-is-described-once`
- **Layers:** unit
- **WHEN** two cells of one photograph are named
- **THEN** its `tag` and `caption` lines report once each, naming no flow
- **AND** each cell's `sheet` lines name its flow

#### Scenario: the local tagger opens once
- **Key:** `cli:prepare:the-tagger-opens-once`
- **Layers:** unit
- **WHEN** `prepare` tags two photographs
- **THEN** the local tagger is opened once

#### Scenario: a photograph no cell's flow tags is not tagged
- **Key:** `cli:prepare:no-tagger-no-tag-step`
- **Layers:** unit
- **WHEN** `prepare` runs over a photograph whose named cells' flows all declare no tagger, and another photograph with
  one that does
- **THEN** the first photograph has no `tag` line and no tag list, and its caption and sheet run
- **AND** the second photograph is tagged, and the local tagger is opened once

#### Scenario: a caption refusal leaves the photograph's sheets to run
- **Key:** `cli:prepare:a-caption-refusal-leaves-the-sheets`
- **Layers:** unit
- **WHEN** the reader refuses a photograph's caption
- **THEN** the refusal is reported at the end and the invocation exits 1
- **AND** the photograph's sheets still run, and so does the next photograph's caption

#### Scenario: a cell no longer assigned refuses its sheet
- **Key:** `cli:prepare:an-unassigned-cell-refuses`
- **Layers:** unit
- **WHEN** a named cell's flow directory is absent when its sheet's turn comes
- **THEN** its `sheet` line is `refused`, its message naming `assign`, and the flow's directory is still absent
- **AND** the photograph's other cells are still sheeted, and the invocation exits 1

#### Scenario: a bad cell is refused before any run is opened
- **Key:** `cli:prepare:a-bad-cell-is-refused`
- **Layers:** unit
- **WHEN** a cell names a flow that is not tracked, holds no `/`, or names no run under the runs root
- **THEN** the invocation is refused, naming the flows that are tracked for a flow that is not, and the cell otherwise
- **AND** no run is opened and nothing is written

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
