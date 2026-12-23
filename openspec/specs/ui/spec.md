# Capability: `ui`

## Purpose

The browser surface for stage ③: a local server started by a verb, which establishes a batch of inputs
for one flow, refuses everything it can refuse before it prints a URL, and serves a page on which a
draft sheet is corrected against the vocabulary and approved — never constructing an artifact itself.

## Requirements

### Requirement: The server never constructs an artifact body or an artifact filename

The system SHALL confine the construction of artifact envelopes and artifact filenames to the pipeline
functions that own them, and the review surface SHALL pass field values to those functions rather than
writing into a run directory itself.

Both front ends now call the stage functions in process, so the surface is no longer prevented from
writing its own artifact by the shape of the system — it is prevented by this rule. The consequence of
losing it is specific and silent: an approved artifact written around the one function that validates
would carry a tag outside the vocabulary into a prompt, and the first symptom would be a render that
looks wrong, minutes and money later. The same claim held elsewhere in this repository by habit alone
was false six times before two releases closed it.

#### Scenario: the surface's modules name no artifact-writing primitive
- **Key:** `ui:invariant:server-never-names-an-artifact`
- **Layers:** unit
- **WHEN** the review surface's own modules are read
- **THEN** none of them names the envelope, artifact-name or JSON-writing primitives
- **AND** every write reaching a run directory has passed through a pipeline function

### Requirement: Tag suggestions are answered by the pipeline's own search

The system SHALL answer a tag query from the surface by returning matches from the vocabulary the
pipeline itself searches, ranked as the pipeline ranks them, with each match's post count, and SHALL
NOT transfer the whole vocabulary to the client for ranking there. It SHALL open the list of matches below its input
when the room below, to the foot of the sheet, holds it; else above when the room above, to the sheet's top, holds it;
else on the side with more room. Above, its first match SHALL be nearest the input and its footer on top.

The post count is the reason this surface exists at all: it predicts how strongly a tag lands, and an
operator choosing between a tag with a million posts and one with nine hundred is making the decision
the render will act on. Ranking in one place keeps that decision identical however it is reached, and
the whole searchable corpus is 93.5 KiB over 8,106 tags — a query costs about 0.25 ms against a debounce
two orders of magnitude longer, so serving it deletes a quarter-megabyte transfer and a second copy of
the ranking rule and buys nothing but correctness. A list below an input near the sheet's foot hangs past it; above
it, mirrored, the best match stays next to the input.

#### Scenario: matches come back ranked by post count with their counts
- **Key:** `ui:vocabulary:matches-are-ranked-by-post-count`
- **Layers:** unit
- **WHEN** the surface is queried with a tag fragment
- **THEN** the matches are those the pipeline's own search returns, in its order
- **AND** each match carries the number of posts behind it

#### Scenario: a fragment matching nothing yields nothing to commit
- **Key:** `ui:vocabulary:an-unmatched-fragment-commits-nothing`
- **Layers:** unit
- **WHEN** the surface is queried with a fragment no tag contains
- **THEN** no matches are returned
- **AND** the surface offers nothing that could be committed as a tag

#### Scenario: near the sheet's foot the list opens above its input
- **Key:** `ui:vocabulary:the-list-opens-above-near-the-foot`
- **Layers:** unit
- **WHEN** a tag input's list fits above it and not below it, to the sheet's foot
- **THEN** the list opens above the input, its first match nearest the input and its footer on top
- **AND** with the room below, it opens below, and fitting neither side, it opens on the larger

### Requirement: An approved input is read-only on the surface until it is re-opened

The system SHALL present an input whose flow has an approved artifact and no later draft as not editable,
SHALL refuse a draft update against such an input, and SHALL state on the page that the input is approved
and when, naming no file. Where a draft numbered above the approved artifact's `approved_from`
exists, the system SHALL present the input as **re-opened**: editable, its approval still
stated.

`review --flow F --new-version` writes a new numbered draft from the approved copy, and the surface shows that
state as its own rather than as something it is not: re-opened is a third status, and the approved artifact is
never edited in place in either case. The library counts every approval the run directories hold; Review's rail
holds the sheets not yet rendered and the one open, and its footer counts the approved among them.

#### Scenario: a draft update against an approved input is refused
- **Key:** `ui:approval:approved-input-refuses-a-draft-update`
- **Layers:** unit
- **WHEN** a draft update is submitted for an input whose flow is approved and holds no later draft
- **THEN** it is refused
- **AND** no file in the run directory is created, changed or removed

#### Scenario: an input approved in an earlier sitting opens read-only
- **Key:** `ui:approval:approved-input-opens-read-only`
- **Layers:** unit
- **WHEN** the surface serves an input whose flow has an approved artifact and no draft
- **THEN** the sheet it shows is the approved artifact's
- **AND** the input is presented as not editable

#### Scenario: an input re-opened with a new version is editable again
- **Key:** `ui:approval:a-re-opened-input-is-editable`
- **Layers:** unit
- **WHEN** the surface serves an input whose flow has an approved artifact and a draft numbered above the
  version that artifact records as its origin
- **THEN** the sheet it shows is the draft's
- **AND** the input is presented as editable
- **AND** a draft update against it is accepted

#### Scenario: a re-opened input is not counted as approved
- **Key:** `ui:approval:a-re-opened-input-is-not-counted-approved`
- **Layers:** unit
- **WHEN** the collection is read while one of its inputs is re-opened
- **THEN** that input's reported status is neither approved nor a plain draft
- **AND** the collection's approved count agrees with what the run directories hold
- **AND** Review's footer counts the approved among the rail's sheets, the re-opened one included

#### Scenario: a stale lower draft does not re-open an approved input
- **Key:** `ui:approval:a-stale-lower-draft-does-not-reopen`
- **Layers:** unit
- **WHEN** the surface serves an input whose flow has an approved artifact and a draft numbered below it
- **THEN** the sheet it shows is the approved artifact's
- **AND** the input is presented as not editable, naming no draft

#### Scenario: an update that overlaps an approval is refused
- **Key:** `ui:approval:an-update-overlapping-an-approval-is-refused`
- **Layers:** unit
- **WHEN** a draft update is in flight while the same input is approved
- **THEN** the update is refused once the approval has written
- **AND** the approved artifact is the one the approval wrote

### Requirement: The browser bundle is generated, never committed, and its toolchain refuses by name

The system SHALL build the surface's browser bundle from tracked source when it is absent, SHALL NOT
track the built bundle or its fetched dependencies in version control, and SHALL refuse with the command
that would resolve it when the toolchain needed to build is unavailable.

A built bundle carries content-hashed filenames, so committing it churns version control on every build
for no reading a human does. The build itself is local and free and may run implicitly; fetching
dependencies is not, because it pulls arbitrary third-party packages, so a verb that did it silently
would be the surprise that every other network-touching default in this system avoids. The refusal names
the command for the same reason every refusal here does — a missing toolchain is fixable in one line by
whoever hit it.

#### Scenario: a missing bundle is built before the surface serves
- **Key:** `ui:bundle:a-missing-bundle-is-built`
- **Layers:** unit
- **WHEN** the review surface starts and no built bundle exists
- **THEN** it is built before the address is printed

#### Scenario: missing fetched dependencies refuse rather than fetch
- **Key:** `ui:bundle:missing-dependencies-refuse-by-name`
- **Layers:** unit
- **WHEN** the review surface starts and the bundle's fetched dependencies are absent
- **THEN** the invocation is refused
- **AND** the message names the command that would install them

### Requirement: The source pane shows the caption one sentence to a block

The system SHALL render a caption's prose as one block per sentence rather than as paragraphs, and SHALL
derive that division in the browser from the prose it already holds, without a request and without a
second copy of the rule.

The complaint this answers is specific: *"I read the paragraph, go to the sheet, add a tag, come back —
and I have lost where I was reading."* A block boundary at every sentence gives the eye something to
return to, and it costs nothing, because the prose is already in the browser and the surface already
owns one rule for how a caption is divided. Putting the second rule beside the first is what stops the
two drifting; putting it on the server would send prose across a socket to be split and sent back.

Splitting on sentence-ending punctuation is naive against abbreviations and decimals. That is accepted
as a known edge rather than an unknown one: the prose is constrained by briefing to plain description of
a person, and the acceptance looks for it specifically.

#### Scenario: a caption is shown as sentences, not paragraphs
- **Key:** `ui:source:the-caption-is-shown-one-sentence-to-a-block`
- **Layers:** unit
- **WHEN** an input whose caption is a multi-sentence paragraph is opened
- **THEN** each sentence is rendered as its own block
- **AND** the prose's own text is unchanged, with nothing added, dropped or re-ordered

### Requirement: Vocabulary membership is decided by the server, not by the browser

The system SHALL resolve, for each hosted tag, whether the flow's pinned vocabulary contains it and what
its post count is; SHALL use that to decide which of them reach the page; and SHALL deliver the count
with the input's own payload rather than through a per-tag query.

Membership is what makes the hosted list worth showing at all. Unfiltered it was measured at roughly
one usable tag in ten, and an operator reading nine unusable ones to find the tenth is spending
attention on the busiest pane in the surface. The count travels with each tag that survives, because a
number is what distinguishes a suggestion Danbooru can actually render from one a model merely said.

The tag search endpoint answers a **fragment query** and has no membership form, so deciding this in
the browser would be one round trip per tag. The vocabulary is already resolved at startup and already
held by the process that assembles this payload; the decision costs one dictionary lookup per tag and
no request at all.

#### Scenario: the server decides which hosted tags reach the page, and sends their counts
- **Key:** `ui:source:vocabulary-membership-is-marked-by-the-server`
- **Layers:** unit
- **WHEN** an input with a hosted tag artifact is requested
- **THEN** the payload carries only the tags the vocabulary contains, each with its post count
- **AND** the surface makes no additional request to resolve any of them

### Requirement: A tag artifact that is absent is silent

The system SHALL render the source pane without a tag list when its artifact does not exist, SHALL NOT
refuse to open the surface for the absence, and SHALL NOT display a message explaining it.

One is legitimately missing when the run was captioned before the stage existed, or when a tagger call
failed — and neither is a reason a sheet cannot be reviewed. The tag lists are an aid; a surface that
refuses to open because an aid is missing has confused an aid for an input, and the startup refusals
exist for what review genuinely cannot proceed without: the flow, the run, the draft, the photograph's
dimensions, the vocabulary and the bundle.

No message either. A line explaining an absence the operator caused by not running something is chrome
on the pane they spend the most time reading, and it would appear beside every input whose list is
missing.

#### Scenario: an input with no tag artifacts still opens
- **Key:** `ui:source:an-absent-tag-artifact-is-silent`
- **Layers:** unit
- **WHEN** an input whose run holds no tag artifacts is opened
- **THEN** the surface serves it and the payload reports the lists as absent
- **AND** no refusal is raised and no explanatory message is rendered

### Requirement: The surface can show every candidate tag for every criterion the flow declares

The system SHALL answer, in one response, the tags each field the acting flow declares can be filled with,
SHALL include a field the table holds no tags for as an empty group rather than omitting it, SHALL order the
tags within each group by post count, and SHALL NOT serve the list of tags no criterion can hold.

The measured gap this closes is not ranking and not speed: the operator looks at a photograph, goes to type
a tag, and does not know what Danbooru calls the thing he is looking at. The autocomplete cannot help because
it needs a fragment he already has, and a fragment that matches nothing commits nothing — so the failure is a
dead end rather than a bad tag. Answering in one response is what makes browsing free: the whole table is
tens of kilobytes, a surface that has it can filter without a round trip per keystroke, and a surface that
never opens the reference pays nothing because the response is not on the page's own payload.

Ordering by post count is deliberate and is the design's standing rule rather than a default. A group is a
**filter** and the ordering inside it is the same global count every other tag surface uses, so no second
ranking enters the system — which is the decision a per-field ranking would have forced, and it is deferred
rather than taken quietly. A post-count **cutoff** was measured against the operator's own approved sheets
and refused: any cutoff aggressive enough to shorten the largest group hides tags he actually uses, and the
tags he reaches for are in the tail.

An empty group is present because the alternative is silent. A criterion the vocabulary cannot express — four
tags in total for one of them, none at all for another — is a fact worth showing, and a missing row is
indistinguishable from a criterion nobody has authored yet. The excluded list is withheld for the mirror
reason: it is an assertion about the table, and showing the operator the tags that are never an answer is
the opposite of what he opened the reference for.

#### Scenario: every declared criterion is answered with its candidates
- **Key:** `ui:cheatsheet:every-declared-criterion-is-answered`
- **Layers:** unit
- **WHEN** the candidates are requested for a flow
- **THEN** the response carries one group per field that flow's schema declares
- **AND** it carries no group for a field the flow does not declare

#### Scenario: a criterion with no candidates is present and empty
- **Key:** `ui:cheatsheet:an-empty-group-is-present`
- **Layers:** unit
- **WHEN** the table holds no tags for a declared field
- **THEN** that field is present in the response with an empty group
- **AND** the request is not refused for it

#### Scenario: candidates are ordered by post count
- **Key:** `ui:cheatsheet:candidates-are-ordered-by-post-count`
- **Layers:** unit
- **WHEN** a group carries more than one tag
- **THEN** the tags are ordered by descending post count
- **AND** each tag carries the count the pinned vocabulary records for it

#### Scenario: the excluded list is never served
- **Key:** `ui:cheatsheet:the-excluded-list-is-not-served`
- **Layers:** unit
- **WHEN** the candidates are requested
- **THEN** no tag from the excluded list appears in any group
- **AND** the excluded list is not carried in the response

### Requirement: The surface answers only requests addressed to the address it bound

The system SHALL refuse a request whose `Host` header names an address other than the loopback address
and port the surface bound, SHALL refuse a request whose `Origin` header names a different origin, and SHALL refuse
a request without `Origin` unless its `Sec-Fetch-Site` header is `same-origin` or `none`, or it carries no
`Sec-Fetch-Site` either. The refusal SHALL NOT depend on the browser honouring any policy the surface states.

An unauthenticated API on a loopback port is reachable by any page the operator's browser happens to
load: DNS rebinding resolves an attacker's hostname to `127.0.0.1` and the browser then sends requests
the surface would otherwise answer, including the one that returns a photograph. Checking the header the
browser is obliged to send is what makes the address, rather than the network, the boundary.

A browser marks every request with `Sec-Fetch-Site`, so a request from another site that omits `Origin` — an image
tag probing for a photograph — is still refused. A client that is not a browser sends neither header, and is
answered.

#### Scenario: a request addressed to the bound address is answered
- **Key:** `ui:address:a-request-to-the-bound-address-is-answered`
- **Layers:** unit
- **WHEN** a request carries the `Host` the surface bound
- **THEN** it is answered normally

#### Scenario: a request carrying another host is refused
- **Key:** `ui:address:another-host-is-refused`
- **Layers:** unit
- **WHEN** a request carries a `Host` naming any other address
- **THEN** it is refused
- **AND** no artifact is read and none is written

#### Scenario: a write carrying another page's origin is refused
- **Key:** `ui:address:another-origin-is-refused`
- **Layers:** unit
- **WHEN** a state-changing request carries an `Origin` naming a different origin
- **THEN** it is refused

#### Scenario: every loopback spelling of the bound port is answered
- **Key:** `ui:address:every-loopback-spelling-is-answered`
- **Layers:** unit
- **WHEN** a request carries a `Host` that is a different spelling of the same loopback address and port
- **THEN** it is answered normally

#### Scenario: a cross-site request without an origin is refused
- **Key:** `ui:address:a-cross-site-request-without-origin-is-refused`
- **Layers:** unit
- **WHEN** a request carries no `Origin` and a `Sec-Fetch-Site` of `cross-site`
- **THEN** it is refused
- **AND** no photograph is read

### Requirement: A draft update states the version of the draft it replaces

The system SHALL refuse a draft update, an approval or a discard whose stated precondition does not match the draft
on disk, and SHALL accept an update that states no precondition.

The surface autosaves on a debounce, so two updates can be in flight at once, and the server runs them
in a threadpool — which leaves the order they commit in decided by whichever finishes first rather than
by which keystroke came last. A precondition makes that order observable instead of silent: the loser is
told, rather than the winner's text being replaced by older text and the receipt describing a save that
is not on disk. A discard deletes, so a page deletes only the draft it last read.

An update stating no precondition is accepted because the artifact carries no revision of its own to
state, and a client that cannot read one must still be able to write.

#### Scenario: an update against a stale draft is refused
- **Key:** `ui:draft-update:a-stale-precondition-is-refused`
- **Layers:** unit
- **WHEN** a draft update states a precondition that does not match the draft on disk
- **THEN** it is refused
- **AND** the draft on disk is unchanged

#### Scenario: an update stating no precondition is accepted
- **Key:** `ui:draft-update:no-precondition-is-accepted`
- **Layers:** unit
- **WHEN** a draft update states no precondition
- **THEN** it is accepted

#### Scenario: overlapping updates cannot both commit
- **Key:** `ui:draft-update:overlapping-updates-cannot-both-commit`
- **Layers:** unit
- **WHEN** two draft updates stating the same precondition are in flight at once
- **THEN** one is accepted and the other is refused
- **AND** the draft on disk is the accepted update's

#### Scenario: an approval against a stale draft is refused
- **Key:** `ui:draft-update:a-stale-approval-is-refused`
- **Layers:** unit
- **WHEN** an approval states a precondition that does not match the draft on disk
- **THEN** it is refused
- **AND** nothing is approved

#### Scenario: a discard against a stale draft is refused
- **Key:** `ui:draft-update:a-stale-discard-is-refused`
- **Layers:** unit
- **WHEN** a discard states a precondition that does not match the draft on disk
- **THEN** it is refused
- **AND** the draft on disk is not deleted

### Requirement: The bundle is rebuilt when anything it is built from has moved

The system SHALL treat a built bundle as stale when any tracked input to the build has changed since it
was written — its source, its entry document, or the build's own configuration and declared dependencies
— and SHALL bound the build so that one that does not finish is stopped and named rather than waited on.

Comparing only the source leaves the build configuration and the dependency manifest uncounted, so a
dependency bump or a config change serves a bundle built from neither. Nothing in the gate can catch it:
the type check compiles source while the surface reads the build.

A fetched dependency tree is not source. It is derived from the manifest that declares it, so watching
the manifest is what detects a change; watching the tree would make every install look like an edit.

#### Scenario: a build config edited after the build makes the bundle stale
- **Key:** `ui:bundle:a-changed-build-input-makes-the-bundle-stale`
- **Layers:** unit
- **WHEN** the build's configuration or its declared dependencies change after the bundle was written
- **THEN** the bundle is rebuilt before the surface serves

#### Scenario: a fetched dependency tree is not an input
- **Key:** `ui:bundle:a-fetched-tree-is-not-an-input`
- **Layers:** unit
- **WHEN** only the fetched dependency tree has changed
- **THEN** the bundle is not rebuilt for that reason alone

#### Scenario: a build that does not finish is stopped and named
- **Key:** `ui:bundle:an-unfinished-build-is-stopped-and-named`
- **Layers:** unit
- **WHEN** the build does not finish within the time the surface allows it
- **THEN** it is stopped
- **AND** the refusal names the build as what did not finish

### Requirement: Each tag the panel offers is shown once

The system SHALL send each hosted tag to the surface at most once, and SHALL send every row the local
tagger scored.

The two lists are not symmetric and must not be made so. The hosted tagger returns free text split on a
separator and can repeat itself; a repeated tag carries nothing, because the count beside it is a
property of the tag rather than of the occurrence. The local tagger emits one row per label with the
score that label was given, so two rows bearing one name would differ in the number that matters and
dropping either would hide a reading.

Narrowing the panel is not narrowing the artifact. What the tagger returned is stored whole, which is the
tagging capability's own rule and is untouched here.

#### Scenario: the hosted panel shows each tag once and the local one shows every row
- **Key:** `ui:source:each-hosted-tag-is-offered-once`
- **Layers:** unit
- **WHEN** the hosted tag artifact repeats a tag and the local artifact holds rows sharing a name
- **THEN** the hosted list the surface renders carries that tag once
- **AND** every row the local tagger scored is present in it
- **AND** both artifacts on disk are unchanged

### Requirement: A damaged run file or a malformed draft update is refused, never failed

The system SHALL answer a request that reads a run file lacking a key it needs, or holding one in the wrong shape,
with a refusal naming the file and its fix: the command that rewrites it, naming the runs root the surface serves
when that is not the default, or -- for an approved sheet, which no command rewrites -- the file to restore. It SHALL
refuse a draft update whose fields are not an object of lists of strings, naming the field, and SHALL NOT store a value
it did not accept. It SHALL NOT answer either with a server error.

The stages already refuse the same damage by name. A server error names nothing and offers no remedy, and a string
saved as its letters corrupts a draft without a word.

#### Scenario: a damaged file is refused by name
- **Key:** `ui:damage:a-damaged-file-is-refused-by-name`
- **Layers:** unit
- **WHEN** a draft, an approved sheet, a caption or a tag list the surface reads lacks a key it needs or holds it in
  the wrong shape
- **THEN** the request is refused naming the file and the command that rewrites it under the surface's runs root, or
  for an approved sheet the file to restore
- **AND** the surface keeps serving

#### Scenario: a malformed draft update is refused naming the field
- **Key:** `ui:damage:a-malformed-update-is-refused-naming-the-field`
- **Layers:** unit
- **WHEN** a draft update sends a field whose value is not a list of strings
- **THEN** the update is refused naming the field
- **AND** the draft on disk is unchanged

#### Scenario: a body of the wrong shape is refused naming what it lacks
- **Key:** `ui:damage:a-body-of-the-wrong-shape-is-refused-naming-what-it-lacks`
- **Layers:** unit
- **WHEN** a request to a route that reads a body sends one of the wrong shape, as a name that is no list or a
  count that is no object
- **THEN** it is refused naming what the body lacks, and not answered with a server error
- **AND** nothing is written or started for it

### Requirement: The surface serves one library, from a verb that takes no arguments

The system SHALL serve the browser surface from a subcommand that takes no flow, no input and no runs root, over one
library directory named by `ISEKAI_LIBRARY` and defaulting to `~/isekai`, creating it when absent. It SHALL refuse,
before binding a port, a library inside the repository's working tree that is not under the ignored data root, and a
library it cannot create, naming the remedy.

The library is where the app keeps every collection, so the operator never types a path. Its collections hold copies of
photographs, so the rule that keeps a runs root out of what git tracks holds for the library too
([D18](../../../docs/decisions.md#d18--runs-stay-out-of-what-git-tracks)).

```
~/isekai/                      the library
  <collection>/ sources/ runs/ log.txt
  .staging/                    a dot-folder: never listed
```

#### Scenario: the verb takes no arguments
- **Key:** `ui:library:the-verb-takes-no-arguments`
- **Layers:** unit
- **WHEN** the surface's subcommand is given a flow, an input or a runs root
- **THEN** the invocation is refused at parse time

#### Scenario: an absent library is created
- **Key:** `ui:library:an-absent-library-is-created`
- **Layers:** unit
- **WHEN** the surface starts and the library directory does not exist
- **THEN** it is created before the address is printed

#### Scenario: a library git can reach is refused
- **Key:** `ui:library:a-library-git-can-reach-is-refused`
- **Layers:** unit
- **WHEN** the library resolves inside the working tree and outside the ignored data root
- **THEN** the surface refuses before binding a port
- **AND** the message names the variable that moves it

### Requirement: The page's save state is true to the requests in flight, and a pending edit is sent on leaving

The system SHALL report a draft as saving exactly while a save it started is unanswered, whatever order saves and
input switches answer in, and SHALL send a pending edit when the page leaves the sheet — to another sheet, another
screen, or by closing — by a request the browser keeps alive past the page. A save SHALL wait for the sheet's save in
flight and state the draft it wrote, and a page closing while an edit waits behind a save in flight SHALL ask before
it goes. An approval SHALL wait for a save in flight, and state the draft that save wrote.

The saved receipt is the only thing on the page that speaks about saving, so a counter one stale answer can drive
below zero silences it for the rest of the input. An edit typed inside the debounce is the operator's work, and
closing the tab is an ordinary way to leave. An edit or an approval pressed inside a save's round trip is the
operator's own, not another tab's, and a closing page never reads the receipt it would have to state. A save waiting
behind another carries the whole draft, so a later edit replaces its payload instead of queueing a second request, and
a failed save leaves the draft pending only when no later save of the sheet waits. Of two reads of one sheet in
flight, only the newest SHALL land, so an older read answering late never replaces the operator's edits.

#### Scenario: a stale save cannot clear the saving state
- **Key:** `ui:save:a-stale-save-cannot-clear-saving`
- **Layers:** unit
- **WHEN** an input switch answers before the save it interrupted
- **THEN** the saving state clears only when that save answers
- **AND** the saved receipt returns

#### Scenario: a pending edit is sent on leaving
- **Key:** `ui:save:a-pending-edit-is-sent-on-leaving`
- **Layers:** unit
- **WHEN** the page leaves a sheet inside the debounce
- **THEN** the pending edit is sent with a request kept alive past the page
- **AND** a page closing while an edit waits behind an unanswered save asks before it goes

#### Scenario: an approval waits for a save in flight
- **Key:** `ui:save:an-approval-waits-for-a-save-in-flight`
- **Layers:** unit
- **WHEN** Approve is pressed while a save is unanswered
- **THEN** the approval is sent once that save answers, stating the draft it wrote

#### Scenario: edits inside one slow save are sent as one request
- **Key:** `ui:save:edits-inside-a-slow-save-are-sent-as-one-request`
- **Layers:** unit
- **WHEN** several edits each pause past the debounce while one save is unanswered
- **THEN** one further save is sent once it answers, holding every edit

#### Scenario: a failed save leaves nothing to send again
- **Key:** `ui:save:a-failed-save-leaves-nothing-to-send-again`
- **Layers:** unit
- **WHEN** a save fails while a later save of the sheet waits behind it
- **THEN** the later save holds every edit
- **AND** nothing is sent again once it answers

#### Scenario: a lone failed save is sent again
- **Key:** `ui:save:a-lone-failed-save-is-sent-again`
- **Layers:** unit
- **WHEN** a save fails and no later save of the sheet waits behind it
- **THEN** the edit is pending again
- **AND** the next flush sends it, holding that edit

#### Scenario: a burst of edits is one save
- **Key:** `ui:save:a-burst-of-edits-is-one-save`
- **Layers:** unit
- **WHEN** edits are typed less than the debounce apart
- **THEN** nothing is sent until the debounce has passed since the last
- **AND** one save then holds every edit

#### Scenario: the newest read of a sheet is the one that lands
- **Key:** `ui:save:the-newest-read-of-a-sheet-is-the-one-that-lands`
- **Layers:** unit
- **WHEN** two reads of one sheet are in flight and the older answers first
- **THEN** the sheet stays loading until the newest read answers
- **AND** an edit made after that is saved with the edit in it

#### Scenario: an approval waits for a save held at the network
- **Key:** `ui:save:an-approval-waits-for-a-save-held-at-the-network`
- **Layers:** e2e
- **WHEN** Approve is pressed while the draft's save is held at the network
- **THEN** no approval is sent until the save answers
- **AND** the approval then holds the edit that save wrote

#### Scenario: a refused save is sent again by the next approval
- **Key:** `ui:save:a-refused-save-is-sent-again-by-the-next-approval`
- **Layers:** e2e
- **WHEN** the draft's only save is refused and Approve is pressed
- **THEN** the edit is sent again
- **AND** the approval then holds it

#### Scenario: an edit is undone and redone
- **Key:** `ui:save:an-edit-is-undone-and-redone`
- **Layers:** unit
- **WHEN** a tag is added in one field, a tag is removed in another, and the operator undoes twice and redoes once
- **THEN** each undo and each redo is saved as an edit
- **AND** the draft holds the removal taken back, then the addition taken back, then the addition again
- **AND** an undo or a redo with nothing to take back, as after the sheet is opened again, changes and sends nothing

### Requirement: The hub shows each source's stage in each offered flow, and a tick assigns it

The system SHALL show a collection's hub as a grid of its sources by the flows the surface offers, each cell carrying
the stage read from that run's directory — no flow, assigned, tagged, sheet, draft, approved or rendered — and SHALL
ignore any other flow's directory. A cell whose run file cannot be read SHALL show that it is unreadable, with the
refusal the pipeline raised, and the rest of the grid SHALL still be shown. Reading the hub SHALL write nothing; a tick
SHALL write only through the assigning verb, and an untick, by the tick or by Discard, only while the cell is assigned
or tagged, the verb refusing a flow directory that holds work. A source imported as it is, still carrying metadata,
SHALL be marked on its row. Each source SHALL show its name and its thumbnail, and its row SHALL carry the size read
from its own file, with or without a run, which the viewer's title names. A source's thumbnail and a cell's images SHALL
sit at the foot of their cells, level across the row, whatever text stands above them; a cell's refusal SHALL stand
above its images, and `↵ view photo` SHALL take no line of the source's cell. A cell SHALL name its newest image — the
newest version holding images, then its last-written image — and a click or `↵` SHALL follow the cell's stage: tick
while unassigned, assigned or tagged, open Review on a sheet or a draft, open the sheet read-only on an approval with no
image, and open the cell modal on the cell's newest image where it holds any; an unreadable cell SHALL do nothing. The
cell modal SHALL show every image of the cell as one grid, versions oldest first, each version's seeds in numeric
order, at most three to a row, its rows balanced — ⌈n/3⌉ rows of ⌈n/rows⌉ images, the last row holding the rest — each
image badged with its version, as on the hub, and captioned with its seed, marked `⇄` when that seed was rendered
under another version too. Up to three rows SHALL show whole, each image at twice a thumbnail's size or scaled down to
fit the window, and more rows SHALL scroll. The arrows and `h j k l` SHALL move it, a move between rows keeping the
column, held at a shorter row's last image, `l` at a row's end going on to the next row's first and `h` at a row's
start back to the previous row's last; `↵` or a click SHALL open the focused image's large view, and `Esc` SHALL close
it. A cell holding images SHALL show every one of them in that order, each marked with its version, a click on one
opening the cell modal on it, and last, while its newest approval lacks images of its count, a tile naming the number it
lacks, as the render stage counts it. A source's cell SHALL be the grid's first column, reached by `h` and `←`, and `↵`
there SHALL open its photograph in the viewer, stepping through the collection's sources. The hub SHALL keep its focus
across the Back button and a switch of tabs, a restored focus scrolled to the window's centre. A key's move to the first
row SHALL scroll the hub to its top, to the last row to its foot, and to any other row only as far as the row needs. The
header SHALL leave a 12 px gap between items. An assigned cell SHALL read tagged from the photograph's tag list, so a
photograph tagged once is tagged in every flow it is assigned to.

A stage is a directory listing, the rule every stage already follows, so the grid cannot drift from the disk, and a tick
survives a reload. A tagged cell holds no sheet: its tag list is the photograph's, so its untick deletes no work, and
the verb's refusal of a directory holding files is the guard. The mark and the size are read from the source itself, so
no file records them. An approved cell can hold an older version's images, so its newest image is named by the server
rather than guessed by the page. A row's pictures share a foot, so a long name, a mark or a refusal moves only the text
above them. *Add sources…* and the flow names sit above the first row, so a move there shows them. The cell modal
shows a cell's renders together, as large as the window lets them be, in the order every screen walks, so a render
keeps its place from the cell to the large view; balanced rows of at most three keep a cell's few renders one set. The
pending count is the render stage's own.

#### Scenario: a cell's stage comes from its run's directory
- **Key:** `ui:hub:a-cells-stage-comes-from-its-run`
- **Layers:** unit
- **WHEN** a run holds a flow's approved sheet and no render
- **THEN** that cell's stage is approved

#### Scenario: a flow the surface does not offer is ignored
- **Key:** `ui:hub:an-untracked-flow-is-ignored`
- **Layers:** unit
- **WHEN** a run holds a directory for a flow the surface does not offer
- **THEN** the hub shows no column and no refusal for it

#### Scenario: an unreadable run file marks its cell alone
- **Key:** `ui:hub:an-unreadable-file-marks-its-cell`
- **Layers:** unit
- **WHEN** one cell's run file cannot be read
- **THEN** that cell is unreadable, with the pipeline's refusal
- **AND** every other cell shows its stage

#### Scenario: a folder that is no run is ignored
- **Key:** `ui:hub:a-folder-that-is-no-run-is-ignored`
- **Layers:** unit
- **WHEN** a collection's runs folder holds a folder whose name is no run's and which cannot be read
- **THEN** the hub shows its grid with no cell and no refusal for it
- **AND** a run beside it shows its stage

#### Scenario: the hub writes nothing
- **Key:** `ui:hub:the-hub-writes-nothing`
- **Layers:** unit
- **WHEN** a collection's hub is read
- **THEN** no file in the collection is created, changed or removed

#### Scenario: a tick assigns the flow
- **Key:** `ui:hub:a-tick-assigns-the-flow`
- **Layers:** e2e
- **WHEN** an unassigned cell is ticked
- **THEN** the cell reads assigned
- **AND** it still reads assigned after a reload
- **AND** the header keeps a 12 px gap between its items

#### Scenario: a prepared cell's tick stays
- **Key:** `ui:hub:a-prepared-tick-stays`
- **Layers:** unit
- **WHEN** an untick is asked for a cell whose flow directory holds work
- **THEN** it is refused and no file changes

#### Scenario: a tagged cell with no work unticks
- **Key:** `ui:hub:a-tagged-cell-with-no-work-unticks`
- **Layers:** unit
- **WHEN** a tagged cell whose flow directory is empty is unticked, by its tick or by Discard
- **THEN** its flow directory is removed and the cell reads no flow
- **AND** the photograph's tag list stays

#### Scenario: a source imported as it is is marked
- **Key:** `ui:hub:an-uncleaned-source-is-marked`
- **Layers:** unit
- **WHEN** a source still carries metadata
- **THEN** its row is marked not cleaned

#### Scenario: a source is sized from its file
- **Key:** `ui:hub:a-source-is-sized-from-its-file`
- **Layers:** unit
- **WHEN** the hub is read for a source that has no run
- **THEN** its row carries the width and height of its file

#### Scenario: a cell names its newest image
- **Key:** `ui:hub:a-cell-names-its-newest-image`
- **Layers:** unit
- **WHEN** an approved cell holds images only under an older version
- **THEN** it names that version and its last-written image

#### Scenario: a click follows the cell's stage
- **Key:** `ui:hub:a-click-follows-the-cells-stage`
- **Layers:** unit
- **WHEN** a cell is clicked at each stage
- **THEN** it ticks up to tagged, opens Review on a sheet, a draft or an unrendered approval, and opens the cell modal
- **AND** an unreadable cell does nothing

#### Scenario: a rendered cell opens its newest image
- **Key:** `ui:hub:a-rendered-cell-opens-its-newest-image`
- **Layers:** e2e
- **WHEN** a rendered cell is clicked, then `↵` is pressed in the cell modal
- **THEN** the cell modal opens on its newest image, then that image's large view
- **AND** `Esc` returns to the hub, focused on that cell, and that cell in view

#### Scenario: a cell lists its images
- **Key:** `ui:hub:a-cell-lists-its-images`
- **Layers:** unit
- **WHEN** a cell holds images under two versions
- **THEN** the hub carries them oldest to newest, each with its version and seed

#### Scenario: the cell modal moves by version and seed
- **Key:** `ui:hub:the-cell-modal-moves-by-version-and-seed`
- **Layers:** unit
- **WHEN** the cell modal opens on an image of a cell holding seeds 9 then 2 under v1, and seeds 4, 6 and 8 under v2
- **THEN** its rows hold v1 seed 2, v1 seed 9 and v2 seed 4, then v2 seeds 6 and 8, as the cell's thumbnails stand,
  the focus on that image
- **AND** `l` at a row's end moves to the next row's first image, `h` back, and `j` onto a missing image lands on the
  last

#### Scenario: the cell modal balances its rows
- **Key:** `ui:hub:the-cell-modal-balances-its-rows`
- **Layers:** unit
- **WHEN** the cell modal opens on cells holding one to ten images
- **THEN** its rows hold 1; 2; 3; 2 and 2; 3 and 2; 3 and 3; 3, 3 and 1; 3, 3 and 2; 3, 3 and 3; and 3, 3, 3 and 1

#### Scenario: a seed under two versions is marked
- **Key:** `ui:hub:a-seed-under-two-versions-is-marked`
- **Layers:** unit
- **WHEN** a cell holds seed 7 under v1 and v2, and seed 5 under v2 alone
- **THEN** the cell modal marks seed 7 `⇄` and leaves seed 5 unmarked

#### Scenario: a thumbnail opens the cell modal on it
- **Key:** `ui:hub:a-thumbnail-opens-the-cell-modal-on-it`
- **Layers:** e2e
- **WHEN** a cell's older thumbnail is clicked
- **THEN** the cell modal opens focused on that image, its tiles in one row at twice a thumbnail's width, each badged
  with its version
- **AND** each tile of a seed rendered under both versions is marked `⇄`
- **AND** in a window too short for that, its tiles shrink to fit and the grid does not scroll

#### Scenario: a cell of ten renders scrolls its grid
- **Key:** `ui:hub:a-cell-of-ten-renders-scrolls-its-grid`
- **Layers:** e2e
- **WHEN** the cell modal opens on a cell of ten renders in a 1280×768 window
- **THEN** its four rows keep their height, and none scrolls on its own
- **AND** the grid scrolls to the fourth row

#### Scenario: a cell shows what is ready
- **Key:** `ui:hub:a-cell-shows-what-is-ready`
- **Layers:** unit
- **WHEN** a cell's newest approval lacks two images of its count
- **THEN** the cell's last tile reads `ready · 2 images`
- **AND** a cell lacking none, or unapproved, draws no such tile

#### Scenario: the hub keeps its focus
- **Key:** `ui:hub:the-hub-keeps-its-focus`
- **Layers:** unit
- **WHEN** a collection's hub focus is moved, then its hub is opened again
- **THEN** the focus is where it was left, or on the first spot when that one is gone
- **AND** another collection's hub starts from the first spot

#### Scenario: the source cell opens its photograph
- **Key:** `ui:hub:the-source-cell-opens-its-photograph`
- **Layers:** e2e
- **WHEN** `h` is pressed on a row's first flow cell, then `↵`
- **THEN** the row's photograph opens in the viewer
- **AND** while the source cell holds the focus, its thumbnail's foot is level with the row's images' foot

#### Scenario: a key's move to an edge row shows the hub's head
- **Key:** `ui:hub:an-edge-row-shows-the-head`
- **Layers:** e2e
- **WHEN** in a window shorter than the grid, `j` moves the focus to the last row, then `k` back to the first
- **THEN** Add sources… is out of view on the last row
- **AND** it is in view again on the first

#### Scenario: a photograph tagged once is tagged in every flow
- **Key:** `ui:hub:a-tagged-photograph-is-tagged-in-every-flow`
- **Layers:** unit
- **WHEN** a photograph's tag list is written and two flows are assigned to it, neither with a sheet
- **THEN** both cells read tagged

### Requirement: Sources are chosen in the file dialog, and each shows its own upload

The system SHALL take sources through the browser's file dialog, sending each file in its own request, and SHALL show
for each its upload's progress, then its reading, then whether it is ready, converted, refused or not cleaned, with
the reason. Import SHALL stay disabled, with its reason, until every chosen file is read and every removal has
ended, and SHALL commit only the ready files and those the operator chose to import as they are. Each upload SHALL
keep its own state, whatever its name; an upload SHALL be refused once Import begins committing; and a file whose
reading fails SHALL be refused alone, the next file still read. While Import commits, the sheet SHALL take no file,
no second Import and no cancel, by button, by `Esc` or by leaving the screen; a commit refused after the screen is
left SHALL cancel its staged folder. Before Import commits, a read or a skipped file SHALL be removable alone,
unasked — `×` on its tile, or `⌫` with its tile focused — a read file's removal taking it out of the staging folder,
unless a file skipped as its copy is still chosen, which then holds it, and the focus moving to the next tile; a file
still uploading SHALL offer neither, and a second press on a file whose removal is in flight SHALL do nothing. Once
read, the tiles SHALL be a grid that `h j k l` and the arrows move through, the first tile taking the focus unless a
field holds it, and `↵` SHALL open the focused file full size in the viewer. `⇧A` SHALL open the file dialog from the
sheet, whether it names a new collection or adds to one, except while Import commits or a text field holds the focus,
and Add files… SHALL carry its key.
A key's move to the tiles' first row SHALL scroll the sheet's body to its top, to the last row to its foot, and to
any other row only as far as the row needs.

Each file's bar answers which one is slow; each reason sits on the file it concerns, so two files of one name are
two uploads. A file that lands while the folder is committed would be dropped from the collection unseen, and a cancel
then would delete the folder the commit is moving. `⇧A` adds sources on the hub, so pressed again in the sheet it adds
more files.
The sources' label sits above the first row, so a move there shows it.

#### Scenario: each file shows its own progress, then its result
- **Key:** `ui:sheet:each-file-shows-its-progress`
- **Layers:** e2e
- **WHEN** files are chosen in the dialog
- **THEN** each tile shows its upload, then its result
- **AND** a refused file names its reason

#### Scenario: import waits for every file to be read
- **Key:** `ui:sheet:import-waits-for-reading`
- **Layers:** e2e
- **WHEN** a chosen file is still being read
- **THEN** Import is disabled, naming how many are read

#### Scenario: an imported batch opens its hub
- **Key:** `ui:sheet:an-import-opens-the-hub`
- **Layers:** e2e
- **WHEN** Import is pressed on a new collection
- **THEN** the collection's hub opens with every source unassigned

#### Scenario: a staged file serves its preview
- **Key:** `ui:sheet:a-staged-file-serves-its-preview`
- **Layers:** unit
- **WHEN** a staged file's preview is asked for
- **THEN** a downscaled JPEG of it is served
- **AND** nothing of it is kept

#### Scenario: the stream reports each file's reading
- **Key:** `ui:sheet:the-stream-reports-each-files-reading`
- **Layers:** unit
- **WHEN** an uploaded file is read
- **THEN** the import's stream reports it waiting, then converting, then its result

#### Scenario: an upload is answered before it is read
- **Key:** `ui:sheet:an-upload-is-answered-before-reading`
- **Layers:** unit
- **WHEN** a file's bytes have all arrived
- **THEN** its request is answered before the file is read
- **AND** the files are read one at a time, in the order their uploads ended

#### Scenario: two uploads of one name keep their own states
- **Key:** `ui:sheet:two-uploads-of-one-name-keep-their-own-states`
- **Layers:** unit
- **WHEN** two files of one name are uploaded to one import, and one is refused
- **THEN** each upload is reported under its own id
- **AND** only the refused one carries the refusal

#### Scenario: an upload after Import is pressed is refused
- **Key:** `ui:sheet:an-upload-after-import-is-refused`
- **Layers:** unit
- **WHEN** a file is uploaded once Import has begun committing
- **THEN** the upload is refused, naming the way to add it
- **AND** the committed collection is unchanged by it

#### Scenario: a failed read refuses its file alone
- **Key:** `ui:sheet:a-failed-read-refuses-its-file-alone`
- **Layers:** unit
- **WHEN** reading one uploaded file raises
- **THEN** that file is refused, naming why
- **AND** the next file is still read

#### Scenario: a commit in flight holds the sheet
- **Key:** `ui:sheet:a-commit-in-flight-holds-the-sheet`
- **Layers:** e2e
- **WHEN** Import's commit is in flight
- **THEN** Add files…, Import and Cancel are disabled, and no file can be removed
- **AND** `Esc` leaves the sheet open

#### Scenario: leaving the screen mid-commit keeps the staged folder
- **Key:** `ui:sheet:leaving-mid-commit-keeps-the-folder`
- **Layers:** unit
- **WHEN** the sheet closes while Import's commit is in flight
- **THEN** its staging folder is not cancelled
- **AND** a commit refused after it closes cancels the folder

#### Scenario: a chosen file is removed alone
- **Key:** `ui:sheet:a-chosen-file-is-removed-alone`
- **Layers:** unit
- **WHEN** a read file and a skipped file are each removed before Import
- **THEN** the read file leaves the staging folder and the skipped one only the sheet
- **AND** every other file stays, and Import commits the rest
- **AND** while a removal is in flight, Import is disabled, naming it

#### Scenario: a removed file's copy keeps the photograph
- **Key:** `ui:sheet:a-removed-files-copy-keeps-it`
- **Layers:** unit
- **WHEN** a read file is removed while a file skipped as its copy is still chosen
- **THEN** the copy holds the staged file, which stays in the staging folder, and Import commits it
- **AND** with no copy chosen, the removal takes the file out of the staging folder
- **AND** a copy heard as skipped only as its file is removed is sent again, so it stages its own bytes and Import
  commits it

#### Scenario: the tiles take the keys once read
- **Key:** `ui:sheet:the-tiles-take-the-keys`
- **Layers:** unit
- **WHEN** every chosen file is read and no field holds the focus
- **THEN** the first tile takes the focus, `h j k l` move it, and `⌫` removes the focused file
- **AND** `↵` opens it full size in the viewer

#### Scenario: ⇧A opens the file dialog from the sheet
- **Key:** `ui:sheet:shift-a-opens-the-file-dialog`
- **Layers:** e2e
- **WHEN** `⇧A` is pressed in the open sheet, no field holding the focus
- **THEN** the browser's file dialog opens, and the files chosen in it join the sheet
- **AND** Add files… carries `⇧A`

#### Scenario: a key's move to an edge row shows the sources' label
- **Key:** `ui:sheet:an-edge-row-shows-the-head`
- **Layers:** e2e
- **WHEN** in a window holding the label and the first row, not the foot, `j` moves to the last row, then `k` back
- **THEN** the sources' label above the tiles is out of view on the last row
- **AND** it is in view again on the first

### Requirement: Prepare runs what changed as one job, and refuses before it starts when Ollama does not answer

The system SHALL run Prepare as one job over every assigned cell with no sheet: one invocation of the pipeline's own
`prepare` verb over those cells, which takes each photograph in turn through tagging, only when it is assigned a flow
that declares the tagger, then reading, then the sheet stage of each of its cells, so a photograph's cells reach sheet
while later photographs wait. One job of each kind, a Prepare and a render, SHALL run at a time, the two side by side
in any collections; a job SHALL keep running when its page closes; Stop SHALL interrupt the current stage of the job it
names and start no other, leaving the other job running; stopping the surface SHALL interrupt every running job; each
line a job's verb writes to the collection's log SHALL name its job; and a job whose verb fails having reported nothing
SHALL end as failed, naming the collection's log. Before any stage starts, the surface SHALL check that the local model
server answers, and SHALL refuse with its message, starting nothing, when it does not. While Prepare runs, the job
strip and Prepare bar SHALL show each stage's completed photographs or cells out of its asked total — `tag 3 of 3 ·
caption 2 of 3 · sheet 0 of 6 · 00:35` — the bar as wide as the stages done over the stages asked; each total SHALL
stay fixed, a photograph or a cell SHALL count once per stage it completes and a refused one in none, a cell unticked
while the job runs among them, and elapsed time SHALL tick every second. Before it runs, the Prepare bar SHALL name how
many photographs it prepares in its collection, `2 photographs to prepare in <collection>`, its button the changes.

The pipeline's verb is the one path, so Prepare is exactly what the verbs do. A photograph's description is every
flow's, so it is tagged and read once, whatever flows it is assigned to, and one already described costs its verbs
nothing. Each photograph is taken end to end, so its sheet is ready for review while the rest prepare; no route waits
on Prepare. Prepare runs on the local models and a render on a rented GPU, and they write no file in common, so
neither waits for the other. A refusal before the start leaves every cell assigned, so pressing Prepare again is the
whole fix.

#### Scenario: Prepare runs each stage over the assigned cells
- **Key:** `ui:prepare:prepare-runs-the-assigned-cells`
- **Layers:** e2e
- **WHEN** Prepare is pressed with cells assigned
- **THEN** each cell reaches sheet
- **AND** no cell outside the assignment changes
- **AND** while it runs, the strip and bar show matching totals and ticking elapsed time across a reload, and Render
  is offered beside it

#### Scenario: a second job is refused while one runs
- **Key:** `ui:prepare:one-job-at-a-time`
- **Layers:** unit
- **WHEN** a job is asked for while another of its kind runs
- **THEN** it is refused naming the running job

#### Scenario: a job of a kind is accepted once the one before it has ended
- **Key:** `ui:prepare:a-job-follows-an-ended-one`
- **Layers:** unit
- **WHEN** a job is asked for after the job before it of its kind has ended
- **THEN** it starts and runs

#### Scenario: another batch's Prepare is disabled while one runs
- **Key:** `ui:prepare:another-batchs-prepare-is-disabled`
- **Layers:** unit
- **WHEN** a hub has changes waiting while a Prepare runs for another collection
- **THEN** its Prepare is disabled, naming the collection that runs

#### Scenario: Prepare refuses when Ollama does not answer
- **Key:** `ui:prepare:refused-when-ollama-does-not-answer`
- **Layers:** unit
- **WHEN** Prepare is asked for and the local model server does not answer
- **THEN** it is refused with the reader's message
- **AND** no stage starts

#### Scenario: Stop interrupts the job
- **Key:** `ui:prepare:stop-interrupts-the-job`
- **Layers:** unit
- **WHEN** Stop is asked for during a stage
- **THEN** that stage is interrupted and no later stage starts
- **AND** cells already at sheet stay at sheet

#### Scenario: a stage that fails before it reports ends the job
- **Key:** `ui:prepare:a-silent-failure-ends-the-job`
- **Layers:** unit
- **WHEN** the job's verb exits in failure having reported no item
- **THEN** the job ends as failed, naming the collection's log
- **AND** no later stage starts

#### Scenario: totals count cells rather than stage reports
- **Key:** `ui:prepare:totals-count-cells-not-stages`
- **Layers:** unit
- **WHEN** assigned photographs report tagging and reading, their cells sheet completion, and one a refusal
- **THEN** tagging and reading count once per photograph and the sheet once per cell, against fixed totals
- **AND** a refused cell counts in no stage, and a repeated completion never increments a count again

#### Scenario: a render runs beside a Prepare
- **Key:** `ui:prepare:a-render-runs-beside-a-prepare`
- **Layers:** unit
- **WHEN** a render is asked for while a Prepare runs
- **THEN** both run, and Stop of the render leaves the Prepare running

#### Scenario: stopping the surface interrupts both jobs
- **Key:** `ui:prepare:stopping-the-surface-interrupts-both`
- **Layers:** unit
- **WHEN** the surface stops while a Prepare and a render run
- **THEN** both are interrupted, and the render's window closes before the surface exits

#### Scenario: the log names each job
- **Key:** `ui:prepare:the-log-names-each-job`
- **Layers:** unit
- **WHEN** a Prepare and a render write to one collection's log
- **THEN** each line begins with its job's name

#### Scenario: the Prepare bar names its photographs
- **Key:** `ui:prepare:the-bar-names-its-photographs`
- **Layers:** unit
- **WHEN** two photographs are assigned to two flows each
- **THEN** the bar reads `2 photographs to prepare in <collection>`
- **AND** its button reads `4 changes · Prepare`

#### Scenario: a photograph is described once
- **Key:** `ui:prepare:a-photograph-is-described-once`
- **Layers:** unit
- **WHEN** Prepare is planned over a photograph assigned two flows
- **THEN** the job is one invocation of `prepare` naming each of its cells once
- **AND** tagging and reading are each asked once for it, and each flow's sheet stage once

#### Scenario: each photograph in turn
- **Key:** `ui:prepare:each-photograph-in-turn`
- **Layers:** unit
- **WHEN** Prepare is planned over two photographs, the second assigned a flow the first is not
- **THEN** its one invocation names every cell of the first photograph before any cell of the second

#### Scenario: Prepare takes the cells with no sheet and no other
- **Key:** `ui:prepare:prepare-takes-the-cells-with-no-sheet`
- **Layers:** unit
- **WHEN** Prepare is planned over a hub whose cells are assigned, tagged, sheeted and unreadable
- **THEN** it names the assigned and the tagged cells
- **AND** it names no sheeted cell and no unreadable one

### Requirement: The page is told of a job as it runs

The system SHALL serve an event stream that, on every connection, sends a snapshot of the three job slots, the Prepare,
the render and the video, and, when a collection is named, that collection's hub, and then sends each change as the
job's stages report it. A running Prepare snapshot SHALL carry its accepted total, completed count and start time. A
hub opened while the slot holds its collection's failed Prepare SHALL show that job's message until Discard on that
collection's hub dismisses it in that page. A page SHALL hold one event stream, naming the collection its screen shows
and the import it has open, and SHALL open it again when either changes. When the surface stops, its streams SHALL end
before the server's graceful wait expires, without cancellation errors; a terminal interrupt SHALL exit quietly after
cleanup.

A reload or a second tab gets the whole truth at once; a job's progress reaches the page as the verbs report it. A
job outlives its page, so a failure that happened while no page was open is still told. Every connect brings a
snapshot of the slots and the hub, so a stream opened again loses no job and no cell's stage; a cell's running mark
and its refusal arrive only as they happen, so a stream opened after them lacks them until that cell next changes.
One connection a page leaves the browser's others free.

#### Scenario: a connection starts with a snapshot
- **Key:** `ui:events:a-connection-starts-with-a-snapshot`
- **Layers:** unit
- **WHEN** the stream is opened for a collection
- **THEN** its first event carries the three job slots and that collection's hub

#### Scenario: a stage's report reaches the stream
- **Key:** `ui:events:a-stages-report-reaches-the-stream`
- **Layers:** unit
- **WHEN** a running stage reports an item done
- **THEN** the stream sends that cell's new stage

#### Scenario: a stream sends only its collection's cells
- **Key:** `ui:events:a-stream-sends-only-its-collections-cells`
- **Layers:** unit
- **WHEN** a stream is open for a collection and a cell of another collection changes
- **THEN** the stream does not send that cell
- **AND** it sends the job and the cells of its own collection that follow

#### Scenario: a reconnect keeps Prepare progress
- **Key:** `ui:events:a-reconnect-keeps-prepare-progress`
- **Layers:** unit
- **WHEN** a connection is opened while Prepare has completed part of its work
- **THEN** its snapshot carries the same fixed total, completed count and start time as the running job

#### Scenario: stopping ends open streams quietly
- **Key:** `ui:events:stopping-ends-open-streams-quietly`
- **Layers:** unit
- **WHEN** the surface receives a terminal interrupt with event streams open
- **THEN** the streams end within the graceful wait and the surface exits with status 130 without cancellation errors
- **AND** a running job is interrupted and its cleanup and recovery messages remain visible

#### Scenario: a hub opened after a failure shows it
- **Key:** `ui:events:a-hub-opened-after-a-failure-shows-it`
- **Layers:** unit
- **WHEN** a hub opens while the slot holds its collection's failed Prepare
- **THEN** the Prepare bar shows the job's message
- **AND** once Discard dismisses it, a hub opened again in that page does not

#### Scenario: one stream follows the batch and the import
- **Key:** `ui:events:one-stream-follows-the-batch-and-the-import`
- **Layers:** unit
- **WHEN** a page opens a collection, then an import inside it
- **THEN** it holds one stream, opened again naming the collection and then the import too
- **AND** the stream it closed is the only other one it opened

#### Scenario: a job event fills its kind's slot
- **Key:** `ui:events:a-job-event-fills-its-kinds-slot`
- **Layers:** unit
- **WHEN** a render's event arrives while a Prepare runs
- **THEN** the page holds both jobs, each in its own slot

### Requirement: Render is confirmed in a dialog that quotes what renders, its limit and its price at most

The system SHALL offer Render from a bar on a collection's hub that counts the images short of their
approvals' counts and the bakes queued, its collection's and, as `+n in other collections`, every other
collection's, and SHALL show no such bar when no collection is short of images or holds a queued bake and no
count is refused, nor on the hub while changes wait for Prepare. While a render runs the bar SHALL show the
session's totals and *Session* in place of the counts and Render, and name the images short that the session
does not render as waiting for the next session. The bar SHALL be disabled, with its reason, when a pod may
still be billing, when no RunPod key is in the surface's environment, and when an approval's count is refused.
It SHALL open a dialog titled *Render n images*, *Render n images · m bakes* or, with no image
short, *Bake m*, listing a row per collection short of images or holding a queued bake, in the Library's
order, each ticked, and in each row per offered flow the photographs that will render, as tiles grouped by
flow, then a row per queued bake naming its photograph, version, seed and edit number, and none that is left
out; unticking a row SHALL quote the rest again; the session's estimate, counting each bake, and limit, and
its price at most — the limit at the hourly maximum `gpunit.toml` names, with the volume at its configured
rate; an estimate past the ceiling `gpunit.toml` names SHALL disable the confirmation, saying so. A tile's
`×`, or `⌫` while the tile holds the focus, SHALL take its photograph's flow out of the session, its bakes
with it, and quote the rest again, show the next photograph past the cap, and move the focus to the next
tile; a bake row's `×` SHALL take its photograph's flow out the same way; a refused count SHALL show no
tile. A row whose every tile and bake is taken out SHALL read *all removed*, unticked, and leave the
confirmation, and with every row so emptied the confirmation SHALL be disabled, saying *Nothing left to
render.* The tiles SHALL be one stop in the `Tab` order: `h` and `l` SHALL move the focus along a flow's
tiles, `j` and `k` to the next and the previous flow's, its place held at the shorter's end, and a key's move
SHALL scroll the focused tile to the centre of the list where the scroll allows, the first flow's to the
list's top and the last's to its foot. Its confirmation SHALL be the only act that rents; the dialog SHALL
hold no URL, and SHALL close when its page is left, and the confirmation SHALL close it and open the session
drawer over the page. The confirmation SHALL carry the ticked collections, the limit, the number of images
and the number of bakes the dialog showed and the photographs taken out, which the session SHALL not render,
and SHALL be refused, starting nothing, when the ticked collections' quote taken again has a longer limit,
another number of images or another number of bakes, or names a photograph that is not one of a quoted
collection's runs. A session of bakes alone SHALL be allowed. The bar SHALL show the newest offer asked for,
whatever order the answers arrive in.

The quote is what the operator agrees to; gpunit refuses a card above the hourly maximum, so the price is a
bound and not a guess. A reload never reopens a confirmation that spends; a changed image total, bake total or
longer limit requires a fresh confirmation, even where the limit sits at its floor or cap. An equal-total
change of sources or approvals is outside that comparison. A bar that is absent needs no reason, and one
forward action holds the screen's accent; a refused count keeps the bar, so the refusal is never silent. A
photograph is known by sight, so the dialog shows it rather than its file name, and is taken out where it is
seen; the dialog shows only what renders, as that is what the operator agrees to. A removal is the render
verb's `--without`, so the page's session is one the terminal can run
([D3](../../../docs/decisions.md#d3--the-hand-path-stays)). A bake is an edit request with no image, run by
the same session as the images
([D4](../../../docs/decisions.md#d4--the-ui-runs-stages-only-as-the-clis-children),
[D36](../../../docs/decisions.md#d36--a-render-session-is-isekai-render)), and `--without` names a
photograph's flow, so a bake leaves with its photograph's flow and no other way.

#### Scenario: the dialog lists what renders per flow
- **Key:** `ui:render:the-dialog-lists-what-renders`
- **Layers:** unit
- **WHEN** a collection's quote is asked for with approvals short of their count in two flows, and a draft in one
- **THEN** it lists each flow's images, each photograph with its run, and nothing left out
- **AND** it carries the estimate, the limit and the price at most

#### Scenario: the dialog lists each queued bake
- **Key:** `ui:render:the-dialog-lists-each-queued-bake`
- **Layers:** unit
- **WHEN** a collection's quote is asked for with an approval short of its count and a queued bake of another
  photograph's render
- **THEN** it lists the images by flow, and the bake with its photograph, version, seed and edit number
- **AND** the estimate counts the bake beside the images

#### Scenario: the dialog shows each photograph as a thumbnail by flow
- **Key:** `ui:render:the-dialog-shows-thumbnails-by-flow`
- **Layers:** unit
- **WHEN** a collection's quote holds photographs to render in a flow
- **THEN** each flow shows its photographs' thumbnails, 15 and then `+n`, each counted only above one image

#### Scenario: a photograph taken out leaves the quote and the session
- **Key:** `ui:render:a-photograph-taken-out-leaves-the-quote`
- **Layers:** unit
- **WHEN** the quote and the confirmation name one run's flow taken out of a collection short in two runs
- **THEN** the quote counts the other run's images alone
- **AND** the render job's verb carries a `--without` for the run's flow

#### Scenario: a photograph taken out takes its bakes
- **Key:** `ui:render:a-photograph-taken-out-takes-its-bakes`
- **Layers:** unit
- **WHEN** one run's flow holds an image short and a queued bake, and the quote names that run's flow taken out
- **THEN** the quote lists neither the image nor the bake
- **AND** the confirmation carries the number of bakes of the runs that stay

#### Scenario: a photograph no quoted run holds is refused
- **Key:** `ui:render:a-photograph-not-quoted-is-refused`
- **Layers:** unit
- **WHEN** the quote names a photograph taken out whose run is not one of the collection's runs
- **THEN** the quote is refused, naming that the dialog must be opened again

#### Scenario: taking a photograph out shows the next past the cap
- **Key:** `ui:render:taking-out-shows-the-next`
- **Layers:** unit
- **WHEN** a flow holds more photographs than the cap and one of its shown photographs is taken out
- **THEN** the next photograph past the cap shows
- **AND** `+n` counts one fewer

#### Scenario: a tile is taken out by its key and by its ×
- **Key:** `ui:render:a-tile-is-taken-out-by-its-key`
- **Layers:** e2e
- **WHEN** a flow's first tile holds the focus, then `l` and `⌫` are pressed, then each tile left is taken out by
  its `×`
- **THEN** `l` moved the focus to the second tile, `⌫` took it out of the row and its quote, the focus on the next
- **AND** the row reads *all removed* and is unticked

#### Scenario: with every row taken out nothing is left to render
- **Key:** `ui:render:nothing-left-disables-render`
- **Layers:** unit
- **WHEN** every tile and every bake of every row is taken out
- **THEN** each row reads *all removed*
- **AND** the confirmation is disabled, saying *Nothing left to render.*

#### Scenario: the tiles move by flow
- **Key:** `ui:render:the-tiles-move-by-flow`
- **Layers:** unit
- **WHEN** `h`, `l`, `j` and `k` move the focus over a flow of three tiles and a flow of two
- **THEN** `h` and `l` step along a flow's tiles and stay at its ends
- **AND** `j` and `k` move to the next and the previous flow's, held at the shorter's end

#### Scenario: a key's move centres the focused tile
- **Key:** `ui:render:a-key-move-centres-the-tile`
- **Layers:** unit
- **WHEN** a key moves the focus to a middle flow's tile, then to the first flow's, then to the last's
- **THEN** the middle tile scrolls to the list's centre
- **AND** the first scrolls the list to its top, and the last to its foot

#### Scenario: without a key Render is disabled
- **Key:** `ui:render:without-a-key-render-is-disabled`
- **Layers:** unit
- **WHEN** the surface's environment holds no RunPod key
- **THEN** Render is disabled, naming the fix

#### Scenario: nothing short disables Render
- **Key:** `ui:render:nothing-short-disables-render`
- **Layers:** unit
- **WHEN** every approval in a collection already has its count of images and no bake is queued
- **THEN** the collection's Render offer counts no image and no bake
- **AND** it names why

#### Scenario: a bake alone is a session
- **Key:** `ui:render:a-bake-alone-is-a-session`
- **Layers:** unit
- **WHEN** every approval has its count of images and one bake is queued
- **THEN** the offer counts the bake and no image, and the quote lists the collection and prices the bake
- **AND** the confirmation starts a render that plans no image

#### Scenario: the dialog is titled for what it does
- **Key:** `ui:render:the-dialog-is-titled-for-what-it-does`
- **Layers:** unit
- **WHEN** the quote holds images alone, images and a bake, and a bake alone
- **THEN** the titles read *Render 2 images*, *Render 2 images · 1 bake* and *Bake 1*

#### Scenario: Prepare takes the bar first
- **Key:** `ui:render:prepare-takes-the-bar-first`
- **Layers:** unit
- **WHEN** a hub has images short and changes waiting for Prepare
- **THEN** the Prepare bar shows and the Render bar does not
- **AND** with nothing waiting the Render bar shows, and with nothing short and no bake queued neither does

#### Scenario: a bar counts a bake alone
- **Key:** `ui:render:a-bar-counts-a-bake-alone`
- **Layers:** unit
- **WHEN** a hub has no image short and a bake queued, here or in another collection
- **THEN** the Render bar shows, counting the bakes, with Render

#### Scenario: a refused count is shown
- **Key:** `ui:render:a-refused-count-is-shown`
- **Layers:** unit
- **WHEN** a collection's only approval short of its count holds a count no render takes
- **THEN** its Render offer counts no image and carries the refusal, naming the file
- **AND** the Render bar shows, disabled, with its reason

#### Scenario: the confirmation starts the render
- **Key:** `ui:render:the-confirmation-starts-the-render`
- **Layers:** e2e
- **WHEN** the dialog's Render is confirmed
- **THEN** the session drawer opens over the hub, which keeps its URL
- **AND** the dialog is closed

#### Scenario: a quote that has grown is refused
- **Key:** `ui:render:a-grown-quote-is-refused`
- **Layers:** unit
- **WHEN** Render is confirmed with a shorter limit, or fewer images, than the collection's quote now gives
- **THEN** the confirmation is refused, naming that the quote changed
- **AND** no job starts

#### Scenario: a changed bake count is refused
- **Key:** `ui:render:a-changed-bake-count-is-refused`
- **Layers:** unit
- **WHEN** Render is confirmed with fewer bakes than the quote now gives, or none named
- **THEN** the confirmation is refused, naming that the quote changed
- **AND** no job starts

#### Scenario: a stale offer is dropped
- **Key:** `ui:render:a-stale-offer-is-dropped`
- **Layers:** unit
- **WHEN** an older offer request is answered after a newer one
- **THEN** the bar keeps the newer offer

#### Scenario: the dialog quotes every collection
- **Key:** `ui:render:the-dialog-quotes-every-collection`
- **Layers:** unit
- **WHEN** two collections are short of images and the quote is asked for both, then for one
- **THEN** the first quote lists both, with one estimate and one limit
- **AND** the second lists the one alone

#### Scenario: past the ceiling disables Render
- **Key:** `ui:render:past-the-ceiling-disables-render`
- **Layers:** unit
- **WHEN** the ticked collections' estimate passes the configured ceiling
- **THEN** the quote's confirmation is disabled, naming the ceiling

#### Scenario: a running session shows its totals
- **Key:** `ui:render:a-running-session-shows-its-totals`
- **Layers:** unit
- **WHEN** the bar is read while a session renders three images and a fourth is short outside it
- **THEN** it shows the session's totals and *Session*, and one image waiting for the next session
- **AND** it shows no count ready to render and no Render

### Requirement: The render job opens the volume, renders, and closes the volume unless kept

The system SHALL run a render as one job: the volume window opened or extended, then the rendering verb with the
session's limit, its id and its progress, then the window closed unless the operator kept it open. A lost answer from
the window's opening SHALL render nothing and raise the volume alert, and an opening that raises SHALL mark its step
failed; a failed close SHALL raise it too. A job whose verb cannot be started SHALL end failed, naming the collection's
log, and still close the window. Stop SHALL interrupt the rendering verb, which tears its pod down. The surface
stopping SHALL do the same, and SHALL wait for the pod's teardown and the window's close before it exits, for at most
the teardown's estimate and one volume verb, saying so on its terminal as the wait begins. After that wait, a window
not kept whose close has failed or remains unfinished SHALL cause the terminal to name the command that closes it,
even when the worker has ended; kept and successfully closed windows SHALL need no close remedy. An interrupt at the
surface's terminal SHALL reach no child of the job. A window opening or a rendering verb that gpunit refuses for no
card in stock or no card that fits SHALL end the job failed, its message leading with that kind, then quoting gpunit's
`refused:` line and naming the collection's log.

The volume is the job's to open and to close, so no step depends on the operator remembering one, and a surface that
exits mid-render leaves no window billing that was not kept. The wait is bounded so a hung verb cannot hold the
surface forever; a stop that says nothing looks hung, and the kill it invites is the one exit that leaves a window
open. gpunit's exit says the kind and its `refused:` line says why, so the message tells a wait for stock from a
configuration to edit, and the log holds each card gpunit skipped.

#### Scenario: a render job opens, renders and closes
- **Key:** `ui:render-job:opens-renders-and-closes`
- **Layers:** unit
- **WHEN** a render job runs to its end with keep open unticked
- **THEN** the window is opened, the verb runs with the limit, and the window is closed, in that order

#### Scenario: a lost window opening renders nothing
- **Key:** `ui:render-job:a-lost-opening-renders-nothing`
- **Layers:** unit
- **WHEN** opening the window answers that the create's answer was lost
- **THEN** the rendering verb does not run
- **AND** the volume alert is raised

#### Scenario: a failed close raises the volume alert
- **Key:** `ui:render-job:a-failed-close-raises-the-volume-alert`
- **Layers:** unit
- **WHEN** a render ends and closing the window fails
- **THEN** the volume alert is raised
- **AND** the job's volume down step reads failed

#### Scenario: the verb's lines are the session's steps and images
- **Key:** `ui:render-job:the-verbs-lines-are-the-sessions-steps`
- **Layers:** unit
- **WHEN** the rendering verb prints a step line and an image line, then exits in failure
- **THEN** the session holds that step's state and that image's digest, flow, version and seed
- **AND** the job ends failed, its message naming the verb's exit and the collection's log

#### Scenario: a surface stopped mid-render still closes the window
- **Key:** `ui:render-job:a-stopped-surface-closes-the-window`
- **Layers:** unit
- **WHEN** the surface stops while a render job runs with keep open unticked
- **THEN** the window is closed after the pod's teardown, before the surface exits
- **AND** no gpunit verb shares the terminal's interrupt
- **AND** the surface says it waits, naming how long

#### Scenario: a stop that outlasts its wait names the fix
- **Key:** `ui:render-job:an-outlasted-stop-names-the-fix`
- **Layers:** unit
- **WHEN** the surface stops mid-render with its window not kept and teardown outlasts the wait
- **THEN** the surface names the command that closes the window

#### Scenario: a verb that cannot start fails the job
- **Key:** `ui:render-job:a-verb-that-cannot-start-fails-the-job`
- **Layers:** unit
- **WHEN** the rendering verb cannot be started after the window opens
- **THEN** the job ends failed, naming the collection's log
- **AND** the window is closed

#### Scenario: a failed close at stop names the fix
- **Key:** `ui:render-job:a-failed-close-at-stop-names-the-fix`
- **Layers:** unit
- **WHEN** the surface stops mid-render and the window close fails before the wait ends
- **THEN** the terminal names the command that closes the window even though its worker has ended

#### Scenario: a kept window needs no close remedy
- **Key:** `ui:render-job:a-kept-window-needs-no-close-remedy`
- **Layers:** unit
- **WHEN** the surface stops mid-render with the window kept
- **THEN** the pod is torn down and the window is left open without a close-remedy warning

#### Scenario: an opening that raises fails its step
- **Key:** `ui:render-job:an-opening-that-raises-fails-its-step`
- **Layers:** unit
- **WHEN** opening the window raises
- **THEN** the job ends failed and the volume step reads failed

#### Scenario: a refusal for stock or fit names its kind and gpunit's reason
- **Key:** `ui:render-job:a-refusal-names-its-kind-and-reason`
- **Layers:** unit
- **WHEN** opening the window, or the rendering verb, is refused for no card in stock or no card that fits
- **THEN** the job ends failed, its message leading with that kind and quoting gpunit's `refused:` line
- **AND** the message names the collection's log

### Requirement: Billing state is read from gpunit's own records

The system SHALL show a pod as possibly billing when gpunit holds a pod record or a pending create while no session of
its project runs, in the image project and in the video project, `video/.gpunit/`, each apart. It SHALL ask gpunit for
a project's status only on start, every half minute while a session runs or an alert is open, and on Check again, and
SHALL clear an alert only when gpunit confirms the pod or volume gone. It SHALL offer the alert's way out on its own
page, `/billing`, which the alert band opens, naming each project's commands. It SHALL show an open volume as a quiet
item until the end gpunit recorded for its window, and as the alert band after it. A video pod alert or a video volume
past its window SHALL hold the video session's button and never Render, and a render's alert SHALL never hold video.
`/billing` SHALL judge each project apart, a running session hiding its own project's state alone. The page SHALL show
unknown billing while its first snapshot is pending and an open volume while one is recorded; it SHALL say nothing is
billing only when every pod and volume is known absent.

gpunit already records what it created; reading those records adds no state to disagree with them. Idle, the surface
reaches nothing. Each project has a pod and a volume of its own, so each alert holds only the work that would add to
it.

#### Scenario: a pod record without a session is an alert
- **Key:** `ui:billing:a-pod-record-is-an-alert`
- **Layers:** unit
- **WHEN** gpunit holds a pod record and no session runs
- **THEN** the pod alert is shown
- **AND** Render is disabled

#### Scenario: a video pod record holds video alone
- **Key:** `ui:billing:a-video-pod-holds-video-alone`
- **Layers:** unit
- **WHEN** the video project holds a pod record and no video session runs
- **THEN** the video pod alert is shown and the video session's button disabled
- **AND** Render stays offered

#### Scenario: a running session hides no other alert
- **Key:** `ui:billing:a-running-session-hides-no-other-alert`
- **Layers:** unit
- **WHEN** a render runs while the video project holds a pod record
- **THEN** `/billing` offers the video pod's way out

#### Scenario: a video volume is quiet, then the band
- **Key:** `ui:billing:a-video-volume-is-quiet-then-banded`
- **Layers:** unit
- **WHEN** the video project's window record ends in the future, then in the past
- **THEN** it is the quiet item, then the alert band

#### Scenario: the shell names the video volume and pod
- **Key:** `ui:billing:the-shell-names-the-video-project`
- **Layers:** unit
- **WHEN** the video project alerts or holds an open volume
- **THEN** the band or the quiet item names the video pod or volume
- **AND** `/billing` names the commands that run in `video/`

#### Scenario: an alert clears only on gpunit's word
- **Key:** `ui:billing:an-alert-clears-on-evidence`
- **Layers:** unit
- **WHEN** Check again is asked for and gpunit still reports the pod
- **THEN** the alert stays

#### Scenario: gpunit is asked while a session runs or an alert is open
- **Key:** `ui:billing:gpunit-is-asked-while-a-session-or-an-alert-is-open`
- **Layers:** unit
- **WHEN** the surface starts, and then a session runs, and then an alert is open, and then neither
- **THEN** gpunit is asked once on start, and again at each interval while a session runs or an alert is open
- **AND** it is asked no more once neither holds, or once the surface stops

#### Scenario: an ask that raises does not stop the asking
- **Key:** `ui:billing:an-ask-that-raises-does-not-stop-the-asking`
- **Layers:** unit
- **WHEN** an ask of gpunit raises, on start or at an interval while a session runs or an alert is open
- **THEN** gpunit is asked again at the next interval while a session runs or an alert is open
- **AND** Check again, asked for, still raises to its caller

#### Scenario: a volume past its window takes the band
- **Key:** `ui:billing:a-volume-past-its-window-takes-the-band`
- **Layers:** unit
- **WHEN** gpunit's window record ends in the past and the volume is still recorded
- **THEN** the alert band is shown in place of the quiet item

#### Scenario: billing clearance requires known absence
- **Key:** `ui:billing:clearance-requires-known-absence`
- **Layers:** unit
- **WHEN** billing is unknown, a volume is open, or both resources are known absent
- **THEN** the page respectively shows pending state, the open volume, or nothing billing

### Requirement: The running render opens in a drawer every screen offers

The system SHALL show the running render in a session drawer: a modal dialog as wide as its widest grid, at least half
the window and 480 px, at most the window less 100 px, a wider grid scrolling inside it, on the right, over a dark
backdrop, holding no URL. `⌃;` SHALL open and close the session drawer on every screen, from a field too, on the kind of
session it showed last, else the one started last, and the running render's link SHALL open it on the render;
confirming a render SHALL open it, and a render started from the terminal SHALL open nothing. Its bar and the Render
bar SHALL show one progress, the images done over the images asked, from one function, the drawer keeping the time
against the limit as text. It SHALL read the running render's record, live while it runs, with the volume steps and
Stop the job adds; after it ends it SHALL show that session's outcome, its images and its time until the app reloads or
another render starts; with neither it SHALL say no render runs. Its images SHALL be a grid per collection the session
renders, stacked in its recorded collection order, retaining scan order for older records without it, each headed by
its name: a column for each photograph the session was asked to render, a row for each flow, the photographs' row at
the foot, a cell holding that flow's images of that photograph and a waiting tile for each still to come, drawn at a
thumbnail's size and moved through by `h j k l` and the arrows, `j` `↓` on a grid's last row moving into the first row
of the grid below and `k` `↑` back, keeping the column, held at a shorter row's end. `↵` SHALL open the focused row in
the viewer over the drawer, which SHALL follow its list when it changes while open; `⇧H` SHALL close the drawer and
open the focused image's collection's hub, as *View in Hub* does. A click on the backdrop, `⌃;` and `Esc` SHALL close
it, `Esc` closing the viewer first.
A key's move to the first row SHALL scroll the drawer to its top, to the last row to its foot, and to any other row
only as far as the row needs, a grid's first row also bringing its collection's name into view.

```
any screen ──⌃; or ●──▶ the drawer, half the window ──↵──▶ the viewer over it
                         esc / ⌃; / the backdrop ◀──esc── closes one layer
```

A running render bills by the minute wherever the operator is, so it is the app's, not a collection's: it is glanced at,
not gone to. A session is the record the render wrote, so the drawer and the terminal agree; once it ends its images are
on the hub.
The session's head sits above the first row, Stop below the last, and each collection's name above its own first
row, so a move there shows them.

#### Scenario: the drawer holds the render
- **Key:** `ui:sessions:the-drawer-holds-the-render`
- **Layers:** e2e
- **WHEN** a render is confirmed, `↵` is pressed on its image, then `Esc` twice, then `⌃;`
- **THEN** the drawer shows the render over the hub, the viewer its image, then the drawer again, then the page alone
- **AND** `⌃;` opens the drawer again on the finished session's outcome

#### Scenario: the drawer keeps the last session
- **Key:** `ui:sessions:the-drawer-keeps-the-last-session`
- **Layers:** unit
- **WHEN** a running render ends, then another starts
- **THEN** the drawer shows the first's outcome until the second starts, then the second

#### Scenario: the viewer closes for a replacement session
- **Key:** `ui:sessions:the-viewer-closes-for-a-replacement-session`
- **Layers:** unit
- **WHEN** another terminal render starts while the finished session's photograph viewer is open
- **THEN** the viewer closes while the drawer waits for the replacement record
- **AND** the drawer shows the replacement session without an error

#### Scenario: a session's page reads its record
- **Key:** `ui:sessions:a-session-reads-its-record`
- **Layers:** unit
- **WHEN** a session is asked for by its id
- **THEN** its record's images, steps and outcome are served
- **AND** an id no record holds is refused, naming the id

#### Scenario: a terminal render stays live
- **Key:** `ui:sessions:a-terminal-render-stays-live`
- **Layers:** unit
- **WHEN** a terminal render runs across collections in reverse name order without an app job slot
- **THEN** its records read running and the global running-session read carries their id and complete traversal order
- **AND** after its process releases ownership without an outcome the record reads ended without an outcome

#### Scenario: the selected record keeps the newest response
- **Key:** `ui:sessions:the-selected-record-keeps-the-newest-response`
- **Layers:** unit
- **WHEN** an older record read answers after a newer read of the same session
- **THEN** the selected record keeps the newer outcome and images

#### Scenario: the viewer follows image identity
- **Key:** `ui:sessions:the-viewer-follows-image-identity`
- **Layers:** unit
- **WHEN** an open viewer's list shrinks, reorders, grows or becomes empty
- **THEN** it keeps the selected image by identity while present, otherwise a valid neighbour
- **AND** an empty list closes the viewer

#### Scenario: the session grid holds each flow over the originals
- **Key:** `ui:sessions:the-grid-holds-each-flow-over-the-originals`
- **Layers:** unit
- **WHEN** a record plans two images of one photograph in summon and one of another in conjure
- **THEN** the grid has a column per photograph, a row per flow over the photographs' row, and three waiting tiles
- **AND** a record without a plan places its landed images and no waiting tiles

#### Scenario: the session grid moves by photograph and by row
- **Key:** `ui:sessions:the-grid-moves-by-photograph-and-row`
- **Layers:** unit
- **WHEN** `l` and then `j` are pressed on the grid's first render
- **THEN** `l` moves to the next photograph's column and `j` to the row below, held at the photographs' row

#### Scenario: the grids stack by collection
- **Key:** `ui:sessions:the-grids-stack-by-collection`
- **Layers:** unit
- **WHEN** `j` is pressed on the first grid's last row, then `k`
- **THEN** the focus moves into the second grid's first row, in the same column, then back

#### Scenario: one progress for the Render bar and the drawer
- **Key:** `ui:sessions:one-progress-for-the-bar-and-the-drawer`
- **Layers:** unit
- **WHEN** a session has rendered three of four images
- **THEN** the Render bar and the drawer's bar are each three quarters full
- **AND** with no plan the bar slides, sized by nothing

#### Scenario: the drawer fits its widest grid
- **Key:** `ui:sessions:the-drawer-fits-its-widest-grid`
- **Layers:** e2e
- **WHEN** the drawer holds a session whose grid is wider than half the window
- **THEN** the drawer is as wide as that grid, short of the window by 100 px at most

#### Scenario: a key's move to an edge row shows the drawer's head
- **Key:** `ui:sessions:an-edge-row-shows-the-head`
- **Layers:** e2e
- **WHEN** in a window holding the head and the first row, not the foot, `j` moves to the last row, then `k` back
- **THEN** the timer is out of view on the last row
- **AND** View in Hub is in view there
- **AND** the timer is in view again on the first

### Requirement: A folder in the library is a collection when it holds `sources/`

The system SHALL list as a collection every folder in the library that holds `sources/`, SHALL list any other folder as
not a collection and open none of it, and SHALL list no dot-folder. Each collection's row SHALL carry its name, its
source count, the names of its first fifteen sources, whose thumbnails it shows, for each flow the surface offers that
is present the counts approved and rendered out of the sources that have that flow, the count of sources with no flow,
and the time and kind of the newest file written in it; Home SHALL draw the row with no count per flow, which the
payload alone carries. Collections SHALL be ordered by that time, newest first, and folders that are not collections
after them. Home SHALL carry New collection at the right of the library's header row, and on an empty library below the
privacy line. A key's move to the first collection SHALL scroll Home to its top, to the last to its foot, and to any
other only as far as the row needs. Count labels on the surface SHALL use a singular noun at one and a plural noun
otherwise.

A folder is a collection by its layout alone, so no marker file can disagree with what is on disk, and the row is a
listing read on every request. A folder that is not a collection is shown rather than hidden so the screen matches the
folder, and nothing in the app writes into it. The flows the surface offers are named in its configuration; a flow
approved from another's sheet stays the CLI's. The per-flow counts are read where an approval is counted, and the row
on screen keeps to the collection's name, its sources and its newest activity. On first start the privacy line is read
before the first import. New collection sits above the first row, so a move there shows it.

#### Scenario: a folder with `sources/` is a collection
- **Key:** `ui:batch-folder:a-folder-with-sources-is-a-batch`
- **Layers:** unit
- **WHEN** the library holds a folder with `sources/` and one without
- **THEN** the first is listed as a collection
- **AND** the second is listed as not a collection, and cannot be opened

#### Scenario: a dot-folder is not listed
- **Key:** `ui:batch-folder:a-dot-folder-is-not-listed`
- **Layers:** unit
- **WHEN** the library holds a folder whose name starts with a dot
- **THEN** it is not listed at all

#### Scenario: a flow's counts are of the sources that have it
- **Key:** `ui:batch-folder:a-flows-counts-are-of-its-sources`
- **Layers:** unit
- **WHEN** a collection's sources have different sets of flows
- **THEN** each flow's approved and rendered counts are out of the sources whose runs hold that flow
- **AND** the sources with no flow are counted apart

#### Scenario: collections are ordered by their newest file
- **Key:** `ui:batch-folder:batches-are-ordered-by-their-newest-file`
- **Layers:** unit
- **WHEN** the library holds collections written at different times
- **THEN** they are listed newest first, by the newest file written in each

#### Scenario: no file records a collection
- **Key:** `ui:batch-folder:no-file-records-a-batch`
- **Layers:** unit
- **WHEN** the surface lists the library and opens a collection
- **THEN** no file describing a collection is created anywhere in the library

#### Scenario: a flow the surface does not offer has no count
- **Key:** `ui:batch-folder:an-unoffered-flow-has-no-count`
- **Layers:** unit
- **WHEN** a collection's runs hold a tracked flow the configuration does not offer
- **THEN** its row carries no count for that flow

#### Scenario: count labels use singular at one
- **Key:** `ui:batch-folder:count-labels-use-singular-at-one`
- **Layers:** unit
- **WHEN** a count label is drawn for zero, one and several items
- **THEN** one uses the singular noun and the other counts use the plural noun

#### Scenario: a row names its first sources
- **Key:** `ui:batch-folder:a-row-names-its-first-sources`
- **Layers:** unit
- **WHEN** a collection holds seventeen sources
- **THEN** its row names the first fifteen in the hub's order
- **AND** its source count is seventeen

#### Scenario: the row Home draws shows no count per flow
- **Key:** `ui:batch-folder:the-row-draws-no-count-per-flow`
- **Layers:** e2e
- **WHEN** Home lists a collection that holds an approval
- **THEN** its row shows no flow's approved or rendered count

#### Scenario: first start shows New collection under the privacy line
- **Key:** `ui:batch-folder:first-start-shows-new-batch-under-the-privacy-line`
- **Layers:** e2e
- **WHEN** Home opens on an empty library
- **THEN** New collection sits below the privacy line

#### Scenario: a key's move to an edge row shows Home's head
- **Key:** `ui:batch-folder:an-edge-row-shows-the-head`
- **Layers:** unit
- **WHEN** a key moves the focus to the first collection, to the last, or to one between
- **THEN** Home scrolls to its top, to its foot, or only as far as the row needs

### Requirement: Every screen has a URL naming its collection and its run

The system SHALL give Home, a collection's hub, a collection's Review, a review of a source in a flow and the billing
alert's way out each its own URL, the session drawer holding none, SHALL name the collection in every URL inside one,
and SHALL name a run by the twelve-character digest its identifier begins with. A collection's Review SHALL open the
sheet Review starts from and put that sheet's URL in its place. It SHALL answer any of them on a fresh load, and SHALL
refuse one naming a collection or a run the library does not hold, naming the way back.

A reload, a second tab or a bookmark then lands where it was, never on whatever the server last held open. A run's
short name is a sanitised filename and can repeat; its digest cannot.

```
/                                       Home
/c/<collection>/hub                     the hub
/c/<collection>/review                  the head of Review, replaced by its sheet's URL
/c/<collection>/review/<digest>/<flow>  Review
/billing                                the billing alert's way out
```

#### Scenario: a reload lands on the same screen
- **Key:** `ui:routes:a-reload-lands-on-the-same-screen`
- **Layers:** e2e
- **WHEN** a hub, a review or a collection's Review address is loaded again
- **THEN** the same collection, source and flow are shown
- **AND** a collection's Review address is replaced by its head's sheet URL
- **AND** a collection with no sheet waiting says none waits

#### Scenario: a run is named by its digest
- **Key:** `ui:routes:a-run-is-named-by-its-digest`
- **Layers:** unit
- **WHEN** a review URL names a run
- **THEN** the run is the one whose identifier begins with that digest

#### Scenario: an unknown collection is refused with the way back
- **Key:** `ui:routes:an-unknown-batch-is-refused`
- **Layers:** e2e
- **WHEN** a URL names a collection the library does not hold
- **THEN** the page refuses, naming the collection
- **AND** it offers the way back to Home

### Requirement: Review opens a collection at its own address, lists every unrendered sheet, and Approve stays on the sheet

The system SHALL open a collection's Review on a chooser when two or more flows hold sheets to review: a row per flow,
its name, how many wait to be approved and how many lack images, and up to fifteen of its waiting photographs, then
`+n`; `j` `k` and the arrows SHALL move between rows, `↵` or a click on a row SHALL open that flow's head, and a click
on a photograph that sheet. With one such flow it SHALL open that flow's head: its first unapproved sheet in the hub's
order, else its first approved sheet whose newest approval lacks images of its count, read-only; with none, a page
saying no sheet waits for review, with the way to the hub. `Esc` on Review, with no overlay open and outside a field,
SHALL return to the chooser. The hub SHALL carry for each cell the number of images its newest approval lacks, as the
render stage counts it. Review's rail SHALL list every sheet of the flow that is unapproved or lacks images, each
marked untouched, edited, approved or re-opened, and its footer SHALL count the approved among them; the Review tab
SHALL count the unapproved, every flow's, and the rail's head SHALL name each other flow holding some, with how many
and the key to the chooser. Approve SHALL leave the sheet open and read-only, the approve bar naming the approval it
shows, offering *Cancel approve* while the review stage can cancel it, else the reason beside it, and while no render
runs for the collection; a cancel SHALL leave the sheet open on what the flow is left on: its draft, editable, or for
a copy the draft open above what lies beneath, else the approval beneath it, read-only. Opening a sheet that has no
draft SHALL write one through the review stage's own function, and opening it again SHALL write no second draft; a
failure after approval SHALL be shown in the approve bar, never dropped. ④ SHALL show one slot per image, a set seed
or random, beside the sheet rows; its count's `−` and `+` and its slots SHALL be one grid for the keys, `−` `+` a row
and each slot a row below, and a control that disables SHALL pass its focus to the nearest enabled one in its row.
`⇧J` and `⇧K` SHALL step the rail's sheets, the focused one scrolled into view, centred. `⌃P` SHALL open the
photograph in the viewer — on a revision or a draft from an image, *Side by side* — from any pane and from a field,
stepping through the rail's sheets, and `Esc` SHALL return the focus where it was.

A sheet is done when its images are, not when it is approved, so the rail keeps it until then; the count is the
render stage's own. Approving is an act, not a navigation, and a copy's cancel takes back only the copy. A slot per
image says what the next render draws before it is approved. The operator chooses the flow to review; the page
does not choose it for them.

```
two or more flows waiting ─▶ the chooser ─↵─▶ that flow's head
one flow waiting          ─▶ its head: first unapproved ─▶ else first approved and short
none                      ─▶ "No sheet waits for review"
```

#### Scenario: a collection's Review opens its head
- **Key:** `ui:review:a-batch-opens-its-head`
- **Layers:** unit
- **WHEN** a collection's one flow holds an approved, short sheet and an unapproved one, then neither
- **THEN** its Review opens the unapproved sheet, then the approved one
- **AND** with no sheet left it opens none

#### Scenario: two flows waiting open the chooser
- **Key:** `ui:review:two-flows-waiting-open-the-chooser`
- **Layers:** unit
- **WHEN** a collection's two flows each hold an unapproved sheet
- **THEN** its Review is a row per flow, each naming its count and its waiting photographs

#### Scenario: the chooser opens a flow
- **Key:** `ui:review:the-chooser-opens-a-flow`
- **Layers:** e2e
- **WHEN** the Review tab opens on two waiting flows, `j` then `↵` are pressed
- **THEN** Review opens on the second flow's first waiting sheet
- **AND** `Esc` returns to the chooser, its second row focused

#### Scenario: a cell counts what its newest approval lacks
- **Key:** `ui:review:a-cell-counts-what-it-lacks`
- **Layers:** unit
- **WHEN** a cell's newest approval holds one image of a count of three
- **THEN** the hub carries two for that cell

#### Scenario: the rail holds every sheet not yet rendered
- **Key:** `ui:review:the-rail-holds-every-unrendered-sheet`
- **Layers:** unit
- **WHEN** a flow holds an unapproved sheet, an approved short one and an approved one with all its images
- **THEN** the rail lists the first two, marked by their state

#### Scenario: Approve stays on the sheet
- **Key:** `ui:review:approve-stays-on-the-sheet`
- **Layers:** e2e
- **WHEN** a sheet is approved
- **THEN** the same sheet stays open, read-only, and its rail mark reads approved
- **AND** the approve bar names its approval

#### Scenario: opening a sheet with no draft writes one
- **Key:** `ui:review:opening-a-sheet-writes-its-draft`
- **Layers:** unit
- **WHEN** Review opens a sheet whose flow has a sheet and no draft
- **THEN** a draft is written through the review stage
- **AND** opening it again writes no second draft

#### Scenario: a failure after approval is shown
- **Key:** `ui:review:a-failure-after-approval-is-shown`
- **Layers:** e2e
- **WHEN** an approval succeeds and reading the collection again fails
- **THEN** the approve bar shows the refusal

#### Scenario: a refused save is shown in the approve bar
- **Key:** `ui:review:a-refused-save-is-shown`
- **Layers:** unit
- **WHEN** a save of the open sheet is refused
- **THEN** the sheet holds the refusal's words, which the approve bar shows
- **AND** the next save that lands clears them

#### Scenario: a sheet that cannot be read says so
- **Key:** `ui:review:a-sheet-that-cannot-be-read-says-so`
- **Layers:** unit
- **WHEN** Review reads a sheet and the read fails
- **THEN** the sheet holds the refusal's words and stops loading
- **AND** no sheet is shown in its place

#### Scenario: each image has a slot
- **Key:** `ui:review:each-image-has-a-slot`
- **Layers:** unit
- **WHEN** a draft renders four images with seed 144 listed
- **THEN** ④ shows four slots, the first holding 144 and three random
- **AND** removing a slot takes a random one first

#### Scenario: the photograph opens in the viewer
- **Key:** `ui:review:the-photograph-opens-in-the-viewer`
- **Layers:** e2e
- **WHEN** `⌃P` is pressed in a tag field, then `→`
- **THEN** the viewer shows the photograph fitted, then the next sheet's photograph
- **AND** `Esc` returns the focus to the field

#### Scenario: Cancel approve opens the sheet again
- **Key:** `ui:review:cancel-approve-opens-the-sheet-again`
- **Layers:** e2e
- **WHEN** a sheet is approved, then *Cancel approve* is pressed
- **THEN** the same sheet is editable again

#### Scenario: an approved sheet says why it cannot be cancelled
- **Key:** `ui:review:the-sheet-says-why-it-cannot-be-cancelled`
- **Layers:** unit
- **WHEN** Review reads an approved sheet whose prompt is assembled
- **THEN** its payload carries the review stage's reason

#### Scenario: an approved sheet says a session of another process renders
- **Key:** `ui:review:the-sheet-names-a-session-another-process-holds`
- **Layers:** unit
- **WHEN** Review reads an approved sheet while a render session of another process holds the collection, and the
  app's render slot is empty
- **THEN** its payload's reason says a render session is running

#### Scenario: a cancel is refused while a session of another process renders
- **Key:** `ui:review:the-cancel-is-refused-while-another-process-renders`
- **Layers:** unit
- **WHEN** *Cancel approve* is posted for an approved sheet while a render session of another process holds the
  collection, and the app's render slot is empty
- **THEN** the cancel is refused, saying a render session is running
- **AND** the approval stays

#### Scenario: Cancel approve follows the render
- **Key:** `ui:review:the-cancel-follows-the-render`
- **Layers:** unit
- **WHEN** a render running for the collection starts or ends while an approved sheet is open
- **THEN** Review reads the sheet again, so *Cancel approve* follows the render
- **AND** a render that starts or ends beside a sheet that is not approved leaves it unread

#### Scenario: a render that moves during the read is read again once it lands
- **Key:** `ui:review:a-render-that-moves-during-the-read-is-read-again`
- **Layers:** unit
- **WHEN** a render running for the collection starts or ends while the sheet is read, and the sheet lands approved
- **THEN** Review reads the sheet once more when the read lands, so *Cancel approve* follows the render
- **AND** a sheet that lands editable is not read again

#### Scenario: the rail names the other flows' waiting sheets
- **Key:** `ui:review:the-rail-names-the-other-flows-waiting`
- **Layers:** unit
- **WHEN** Review is open on one flow and another flow holds one unapproved sheet
- **THEN** the rail's head names that flow and one waiting

#### Scenario: ④ is one grid for the keys
- **Key:** `ui:review:four-is-one-grid-for-the-keys`
- **Layers:** unit
- **WHEN** on macOS `l` is pressed on `−`, then `j` twice, then `k` twice, and `−` is pressed down to one image
- **THEN** the focus moves to `+`, to the first slot, the second, and back to `+`
- **AND** once `−` disables, the focus is on `+`

#### Scenario: a stepped sheet stays in view
- **Key:** `ui:review:a-stepped-sheet-stays-in-view`
- **Layers:** unit
- **WHEN** `⇧J` steps the rail past its visible end
- **THEN** the focused sheet is scrolled into view, centred

### Requirement: Draft from this starts from an image, for any flow the app offers, and opens Review on the draft

The system SHALL offer *Draft from this* on `⇧D` from an image's large view,
opening a dialog that lists every flow the app offers, the image's own first, named *revise*, focused, and the others
after it, assigned or not; `↵` SHALL draft the chosen flow from each image's approval, as the draft verb does — a
revision for the image's own flow, a draft from that approval for another, assigning a target and filling its sheet from
the photograph's tags where it holds none, the image's seed prefilled and, for another flow, the image copied into the
target's sources — then open Review on the first draft, the others of its flow in the rail. A target holding a waiting
draft with edits of its own SHALL write nothing for that image and open Review on that draft; one equal to its sheet
SHALL be replaced. A selection SHALL be drafted all or none, refusing by name an image of a flow this build does not
track, and refusing a selection that names a version or a seed no run can hold. On such a draft, draft or approved,
Review SHALL show the photograph and, for a revision, while its file exists, the image the draft records — whatever its
seeds became, else the first of its seeds rendered under its approval — headed by its seed, or, for a draft from another
flow, its source copy, headed *the image it was drafted from* and naming no flow, version or seed; on one line, at equal
height under one header row, and offer *Side by side*, also on `⌃P`, both in one dialog, `⌃P` in it showing the
photograph alone and back; it SHALL mark each field that differs from the approval a revision came from, or from the
target's sheet for another flow; on a draft it SHALL offer to discard it from the approve bar, deleting it only once the
operator confirms.

```
large view · summon-anime-wai v2 · seed 9423…   ⇧D
  Draft from this
  ▸ summon-anime-wai           revise
    summon-semireal-anime-wai
    summon-flat-anime-wai
    summon-vivid-anime-wai
    summon-gothic-ill
    summon-pixel-ill
    conjure-anime-wai
  ↵ ─▶ Review on the draft: the photograph │ the image it came from
```

An image the operator approved is where the next draft starts, in its own flow or another: one act, whatever the flows
become. The comparison that matters is the render against the photograph, read against the sheet. A waiting edit is the
work in hand; a draft the operator never touched holds no work. A discard deletes the operator's edits, so one click
never does. A draft from another flow holds its own fields and its own copy of the image, so deleting the image it
came from, or the whole source flow, leaves it as it was
([D50](../../../docs/decisions.md#d50--the-last-render-takes-its-approval-and-a-flow-holds-only-its-own-files)).

#### Scenario: Revise opens Review on the revision
- **Key:** `ui:revise:revise-opens-review-on-the-revision`
- **Layers:** e2e
- **WHEN** *Draft from this* is drafted into the image's own flow on its large view
- **THEN** Review opens on its draft with the render beside the photograph and the seed prefilled
- **AND** once approved, the render still stands beside the photograph

#### Scenario: a revision keeps its image after its seed changes
- **Key:** `ui:revise:a-revision-keeps-its-image-after-its-seed-changes`
- **Layers:** unit
- **WHEN** Review reads a revision whose seed was changed, draft and then approved
- **THEN** its payload names the image the revision was written from

#### Scenario: an approved revision keeps its image
- **Key:** `ui:revise:an-approved-revision-keeps-its-image`
- **Layers:** unit
- **WHEN** Review reads a revision's approval
- **THEN** its payload names the approval it came from, its image and that approval's fields

#### Scenario: a waiting draft is opened, not refused
- **Key:** `ui:revise:a-waiting-draft-is-opened`
- **Layers:** unit
- **WHEN** a revision is asked for an image whose flow holds a waiting draft with edits of its own
- **THEN** it answers with that draft and writes nothing

#### Scenario: an untracked flow refuses its image
- **Key:** `ui:revise:an-untracked-flow-refuses-its-image`
- **Layers:** unit
- **WHEN** a draft is asked for a selection holding an image of a flow this build does not track
- **THEN** that image is refused naming its flow
- **AND** no draft is written for any image

#### Scenario: an image no run can hold is refused
- **Key:** `ui:revise:an-image-no-run-can-hold-is-refused`
- **Layers:** unit
- **WHEN** a draft is asked for an image whose version or seed no run can hold
- **THEN** the selection is refused
- **AND** no draft is written

#### Scenario: a discard deletes the draft the page read
- **Key:** `ui:revise:a-discard-deletes-the-draft-the-page-read`
- **Layers:** unit
- **WHEN** a discard states the draft on disk
- **THEN** that draft is deleted
- **AND** every approval is unchanged

#### Scenario: Discard asks before it deletes
- **Key:** `ui:revise:discard-asks-before-it-deletes`
- **Layers:** e2e
- **WHEN** Discard is pressed on a revision, then Keep
- **THEN** the draft is still on disk and the sheet still open

#### Scenario: Side by side shows the pair
- **Key:** `ui:revise:side-by-side-shows-the-pair`
- **Layers:** e2e
- **WHEN** `⌃P` is pressed on a revision with focus in a tag field, then `⌃P` again
- **THEN** one dialog shows the photograph and the render at equal height, then the photograph alone
- **AND** `Esc` closes it

#### Scenario: the large view names its targets
- **Key:** `ui:conjure-from:the-large-view-names-its-targets`
- **Layers:** unit
- **WHEN** a summon image's large view is read in a collection where no source is assigned another flow
- **THEN** its targets are every flow the app offers, summon first

#### Scenario: a refused draft writes nothing
- **Key:** `ui:conjure-from:a-refused-draft-writes-nothing`
- **Layers:** unit
- **WHEN** a draft is asked from an approval version the source does not hold
- **THEN** it is refused naming that version
- **AND** no file is written

#### Scenario: a waiting edit is opened
- **Key:** `ui:conjure-from:a-waiting-edit-is-opened`
- **Layers:** unit
- **WHEN** a draft is asked for a target whose waiting draft has edits of its own
- **THEN** it answers with that draft and writes nothing

#### Scenario: an approved draft keeps its marks
- **Key:** `ui:conjure-from:an-approved-draft-keeps-its-marks`
- **Layers:** unit
- **WHEN** Review reads the approval of a draft written from another flow's approval
- **THEN** it carries the target sheet's fields and the number of its source copy

#### Scenario: Review reads the draft against the target's sheet
- **Key:** `ui:conjure-from:review-reads-the-draft-against-the-sheet`
- **Layers:** unit
- **WHEN** Review reads a draft written from another flow's approval
- **THEN** it carries the target sheet's fields and the number of its source copy, naming no source approval
- **AND** the source copy is served at that number, and still is once the source image's file is gone

#### Scenario: Conjure from this opens Review on the draft
- **Key:** `ui:conjure-from:conjure-from-this-opens-review`
- **Layers:** e2e
- **WHEN** `⇧D` is pressed on a summon image whose source is not assigned conjure, conjure chosen and `↵` pressed
- **THEN** Review opens on conjure's draft, its kicker naming no summon approval, the image headed *the image it was
  drafted from*
- **AND** a field summon changed is marked against conjure's sheet
- **AND** its caption pane shows the photograph's caption, naming no flow, and the summon image stands beside the
  photograph
- **AND** once summon's only render is deleted, summon's cell reads *tagged* and conjure's draft still opens, showing
  the photograph and its source copy

#### Scenario: an unedited waiting draft is replaced
- **Key:** `ui:draft-from:an-unedited-waiting-draft-is-replaced`
- **Layers:** unit
- **WHEN** a draft is asked for a target whose waiting draft equals its sheet
- **THEN** the draft from the image is written at that draft's number

#### Scenario: a selection drafts into the flow chosen
- **Key:** `ui:draft-from:a-selection-drafts-into-the-flow-chosen`
- **Layers:** unit
- **WHEN** a selection of two images from different runs is drafted into another flow
- **THEN** each run's target gains a draft from its image's approval, its seed prefilled

### Requirement: A version says what it was, and Compare sets an image beside any image of its source

The system SHALL head each image's large view with its approval version, the version it came from, read from its
producer, naming it a revision when its fields differ from that version's and a re-roll when only its count or seeds
do, and the approval's time, count and seeds. `⇧C` on a large view SHALL open a pick of its source's images: the
photograph's row on top, then a row per flow holding images of the source, each row its images oldest to newest, each
captioned by its version and followed by its seed's videos, the image compare started from marked, the pick's head
naming the focused image's flow, version and seed on two lines, `Compare <the image started from>` and
`with <the focused image>`, each cut at its end; the pick SHALL be as wide as its longest row, its images 20 px apart,
at least 480 px and at most the window less 96 px, a longer row scrolling inside it, whatever is focused; from an image
the focus SHALL start on the newest older version of its seed, else the image before it, else the photograph;
`h j k l` and the arrows SHALL move it, keeping the column, held at a shorter row's end, `↵` SHALL compare the image
picked and `Esc` close the pick. Compare SHALL set the image picked on the left and the image compare started from on
the right, at equal size, each headed by its flow, version and seed, a video's with its number, and nothing else: the
pair as tall as the window less the app bar and the heads, centred. The large view SHALL offer no *Side by side*.

```
large view · summon v2 · seed 9423  ⇧C ─▶  photo                  [▣]
                                           summon-anime-wai       [v1][v2·][v3]
                                           summon-flat-anime-wai  [v1]
                                       ↵ ─▶ Compare: the image picked │ summon v2 · seed 9423
```

The origin is already on disk, so nothing new records it. A pick reads as a choice when every choice is in view; one
source's images are every comparison the operator makes for one person. The eye returns to where it came from, on the
right. The images are what is compared, so they take the room.

#### Scenario: a version is named a revision or a re-roll
- **Key:** `ui:compare:a-version-is-named-by-what-changed`
- **Layers:** unit
- **WHEN** one version changes a field of the version it came from and another changes only its seeds
- **THEN** the first's large view is headed a revision and the second's a re-roll

#### Scenario: Compare pairs a seed with its newest older version
- **Key:** `ui:compare:a-seed-pairs-with-its-newest-older-version`
- **Layers:** unit
- **WHEN** a seed is rendered under versions one, two and three
- **THEN** version three's pick opens focused on version two

#### Scenario: Compare shows the pair and the changed fields
- **Key:** `ui:compare:compare-shows-the-pair-and-the-change`
- **Layers:** e2e
- **WHEN** `⇧C` is pressed on a revised image, then `↵`
- **THEN** the older version is on the left and the revised image on the right, each under its head alone
- **AND** a pick of another flow's image compares it, saying the seeds differ

#### Scenario: the photograph's pick sets it beside the image
- **Key:** `ui:compare:side-by-side-sets-the-image-beside-its-photograph`
- **Layers:** e2e
- **WHEN** `⇧C` is pressed on an image's large view, then `k` to the photograph's row and `↵`
- **THEN** the photograph is on the left and the image on the right, at equal height, with no fields

#### Scenario: Compare takes any two images of a source
- **Key:** `ui:compare:any-two-images-of-a-cell`
- **Layers:** unit
- **WHEN** Compare is asked for a summon image of v4 against a flat summon image of v1 with another seed
- **THEN** it serves both images' heads, and no changed field
- **AND** the image picked is on the left, the image compare started from on the right

#### Scenario: the pick moves by row and column
- **Key:** `ui:compare:the-pick-moves-by-row-and-column`
- **Layers:** unit
- **WHEN** `j` is pressed on the photograph's row, then `l` twice, then `j` onto a shorter row
- **THEN** the focus moves to the first flow's first image, then its third, then the shorter row's last

#### Scenario: the pick names the focused tile
- **Key:** `ui:compare:the-pick-names-the-focused-tile`
- **Layers:** unit
- **WHEN** the focus moves to the second of two seeds of one version
- **THEN** its caption reads the version alone, and the pick's head names its flow, version and seed

#### Scenario: the pick holds its width
- **Key:** `ui:compare:the-pick-holds-its-width`
- **Layers:** e2e
- **WHEN** the focus moves in the pick from an image to the photograph
- **THEN** the pick's width does not change

### Requirement: The viewer shows an image fitted or at full size, by the mouse or the keys

The system SHALL show an image in the viewer fitted to the window, and SHALL toggle it to full size and back by a
click or `↵`; at full size `j` `k` and `↓` `↑` SHALL scroll it, `h` `l` and the arrows SHALL step to the next image,
fitted, and `Esc` SHALL close the viewer. On a pair, which is fitted alone, `↵` SHALL do nothing.

```
fitted ──click or ↵──▶ full size ──j k ↓ ↑──▶ scrolled
   ▲                       │
   └──click or ↵ · h l ────┘          Esc closes either
```

Whether a likeness holds is read at full size, and a hand that left the mouse should not need it back.

#### Scenario: ↵ toggles full size
- **Key:** `ui:viewer:enter-toggles-full-size`
- **Layers:** unit
- **WHEN** `↵` is pressed on a fitted image, then again
- **THEN** the image shows at full size, then fitted
- **AND** on a pair `↵` changes nothing

#### Scenario: full size scrolls by the keys
- **Key:** `ui:viewer:full-size-scrolls-by-the-keys`
- **Layers:** unit
- **WHEN** `j` is pressed on an image at full size, then `l`
- **THEN** the image scrolls down, then the next image shows fitted

### Requirement: The app offers five themes, and the choice is kept

The system SHALL offer five themes: Nocturne, the default, then Catppuccin's Latte, Frappé, Macchiato and Mocha.
`⇧T` SHALL open, on every screen, a modal theme dialog listing them in that order, each name drawn in its own
theme's colours, the current one focused. `j` `k` and `↓` `↑` SHALL move the focus and apply the focused theme at
once; `↵` SHALL keep it and close; `Esc` and a click on the backdrop SHALL restore the theme the dialog opened on and
close. The kept theme SHALL be stored in the browser, per origin, and applied before the first paint; a stored name
no theme has SHALL open on Nocturne. A theme SHALL set every colour token the app and the sheet declare. Each
Catppuccin theme SHALL meet WCAG AA: `ink`, `ink-2`, `accent-ink` and the sheet's text 4.5:1, and `ink-3`,
`ink-muted` and `focus` 3:1, on the grounds they are drawn on.

A look is the person's, so the browser keeps it, not the library
([D48](../../../docs/decisions.md#d48--a-theme-is-a-token-set-chosen-in-the-browser)). A theme seen before it is
chosen is chosen once, and `Esc` is a clean undo. Contrast is the one way a token set can break the app.

```
⇧T ─▶ dialog, the current theme focused
        j k ↓ ↑ ─▶ the focused theme applied ──┐
        ↵ ────────▶ kept, closed               │ repeat
        esc ──────▶ the opening theme, closed ◀┘
reload ─▶ <head> reads the kept name ─▶ data-theme ─▶ first paint
```

#### Scenario: each Catppuccin theme meets AA
- **Key:** `ui:themes:each-catppuccin-theme-meets-aa`
- **Layers:** unit
- **WHEN** each Catppuccin theme's tokens are read
- **THEN** every text token reaches its ratio on each ground it is drawn on

#### Scenario: a theme sets every colour token
- **Key:** `ui:themes:a-theme-sets-every-colour-token`
- **Layers:** unit
- **WHEN** each Catppuccin theme's block is read beside Nocturne's tokens
- **THEN** it sets every colour token Nocturne declares, each to a hex value

#### Scenario: the dialog previews, keeps and restores
- **Key:** `ui:themes:the-dialog-previews-keeps-and-restores`
- **Layers:** unit
- **WHEN** the chooser previews one theme, then restores, then keeps another
- **THEN** each preview applies its theme and writes nothing
- **AND** the restore applies the opening theme, and the keep writes its theme

#### Scenario: the first paint shows the kept theme
- **Key:** `ui:themes:the-first-paint-shows-the-kept-theme`
- **Layers:** unit
- **WHEN** the page's head script runs over each kept name, an unknown one and none
- **THEN** each theme's name is applied as it was kept
- **AND** an unknown name or none applies nothing, which is Nocturne

#### Scenario: a chosen theme survives a reload
- **Key:** `ui:themes:a-chosen-theme-survives-a-reload`
- **Layers:** e2e
- **WHEN** `⇧T` opens the dialog, `↓` moves to Latte and `↵` keeps it
- **THEN** the page is drawn in Latte
- **AND** after a reload it still is

### Requirement: Both tag lists are the photograph's, shown beside the prose, read-only, and neither is editable there

The system SHALL show, beside the caption, the scored list the local tagger produced for the photograph and the
committable tags the hosted tagger offered for it, the same for every flow, and SHALL make neither list a way to change
a sheet.

**The two lists are narrowed differently, and the asymmetry is measured rather than chosen.** The local
tagger is scored against the vocabulary it emits, so every tag it returns is committable by
construction and all of them are shown, with the confidence beside each — a wrong tag sorted below a
right one refutes itself. The hosted tagger free-associates: on the acceptance collection roughly nine in
ten of its tags were outside the vocabulary, could not be committed to any field, and the operator's
verdict was that only the marked ones carried any value. So its list is **filtered to what the
vocabulary carries** before it is shown.

**Filtered on the way to the page, never on the way to disk.** The artifact keeps every tag the model
returned — that is `tagging`'s requirement and it is untouched — because narrowing what is *stored*
would make the record disagree with what the model said, and the reason the artifact exists is to be
able to look behind the sorter. What changes is only which of those tags the surface spends the
operator's attention on.

#### Scenario: the local list is shown whole and the hosted list is shown filtered
- **Key:** `ui:source:both-tag-lists-are-shown-raw-and-read-only`
- **Layers:** unit
- **WHEN** an input whose tag artifacts contain tags outside the flow's vocabulary is opened
- **THEN** every tag the local tagger scored is present in the response the surface renders
- **AND** only the hosted tags the vocabulary contains are present in it
- **AND** no interaction on either list writes to a draft

#### Scenario: filtering the panel does not filter the artifact
- **Key:** `ui:source:the-artifact-keeps-what-the-panel-drops`
- **Layers:** unit
- **WHEN** a hosted tag outside the vocabulary is withheld from the payload
- **THEN** that tag is still present in the stored artifact, unchanged

#### Scenario: every flow shows the photograph's lists
- **Key:** `ui:source:every-flow-shows-the-photographs-lists`
- **Layers:** unit
- **WHEN** two flows of one run are opened, one of them drafted from the other
- **THEN** both show the photograph's two lists

### Requirement: A photograph with no caption is shown with the command that writes it

The system SHALL show in the source pane the photograph's caption, the same for every flow, and, when the photograph
holds none, that there is none and the command that writes it, naming the run and the runs root and no flow. It SHALL
NOT refuse to open the surface for the absence.

**The prose is the one artifact a skipped verb leaves missing on a page under review.** The tag lists keep
their silence: a list is missing because a tagger failed, because the run predates it, or because the flow
declares no tagger. Skipping `tag` never reaches review, because the sheet refuses without a tag list the
flow declares.

The caption is now its own verb and nothing downstream needs it, so an input can reach review having never
been read. A blank pane cannot be told from a photograph with nothing to say, and the one-verb design kept
the caption bundled for exactly that reason; naming the command keeps the reason without the bundle.

The server builds the command, as it builds every other command a refusal prints, and it names the run and its
runs root so it works when pasted: a collection's runs root in the library is never the default.

#### Scenario: an input with no caption names the command that writes it
- **Key:** `ui:source:a-missing-caption-names-its-command`
- **Layers:** unit
- **WHEN** an input whose photograph holds no caption is opened
- **THEN** the payload carries no prose and the command that writes it, naming the run and the runs root and no flow
- **AND** the surface serves the input without a refusal

#### Scenario: every flow shows the photograph's caption
- **Key:** `ui:source:every-flow-shows-the-photographs-caption`
- **Layers:** unit
- **WHEN** two flows of one run are opened, one of them drafted from the other
- **THEN** both payloads carry the photograph's one caption
- **AND** neither names a flow it came from

### Requirement: The large view deletes its render after asking, and the Hub opens on its cell

The system SHALL offer *Delete* on a render's large view, on `⇧⌫`, after *Compare with…*, opening a modal dialog,
*Delete this render?*, naming under it each bake and video that goes with the render, and no name where there
is none, whose *No* comes first and holds the focus; `h` `l` and `←` `→` SHALL move between *No* and
*Yes*, `↵` SHALL press the focused one, and `Esc` SHALL answer *No*. *Yes* SHALL delete the render's own thumbnails from
the library's cache, discard the render through the render stage — its approval going with its last render, and a flow
left with no approval keeping only its assignment — and open the Hub focused on the render's cell, from whichever screen
opened the view. The server SHALL refuse the delete while a render session runs for the collection, deleting nothing,
and the dialog SHALL show the refusal.

A failed render is deleted where it is seen. *No* first makes a stray `↵` harmless, and a write beside a running session
is refused, as *Cancel approve* is. The cell is where the delete shows: one image fewer, an older approval's images once
the newest's last image goes, or *tagged* once the flow's last approval goes, with nothing to review. A thumbnail is
told from another collection's of the same photograph and seed by its image's digest, so only the render's own goes.

```
large view ──⇧⌫──▶ Delete this render?  [No] [Yes]
                     │ Esc · No              │ Yes
                     ▼                       ▼
                 large view           thumbnails ─▶ discard ─▶ its approval, if emptied ─▶ the Hub on the cell
```

#### Scenario: the dialog opens on No
- **Key:** `ui:delete-render:the-dialog-opens-on-no`
- **Layers:** e2e
- **WHEN** `⇧⌫` is pressed on a large view, then `l`, `h` and `Esc`
- **THEN** *Delete this render?* opens with *No* focused, `l` focusing *Yes* and `h` *No*
- **AND** `Esc` closes it, the image still shown

#### Scenario: Yes deletes the render and opens the Hub on its cell
- **Key:** `ui:delete-render:yes-opens-the-hub-on-the-cell`
- **Layers:** e2e
- **WHEN** `⇧⌫`, `l` and `↵` are pressed on the large view of a cell's only image, opened at its address
- **THEN** the Hub opens focused on that cell, reading *tagged*
- **AND** the image, its approval's prompt and the flow's sheet are gone from the run

#### Scenario: the Hub opens without the deleted render
- **Key:** `ui:delete-render:the-hub-opens-without-the-deleted-render`
- **Layers:** e2e
- **WHEN** `⇧⌫`, `l` and `↵` are pressed on the large view of a cell's only image
- **THEN** the Hub is read again before it opens, and no thumbnail of the deleted render is asked for

#### Scenario: the route deletes the render and its thumbnail
- **Key:** `ui:delete-render:the-route-deletes-the-render-and-its-thumbnail`
- **Layers:** unit
- **WHEN** a render whose thumbnail is cached is deleted at its address
- **THEN** its image, its record and its thumbnail are gone
- **AND** the other render and its thumbnail stay, and so does another collection's thumbnail of the same photograph
  and seed

#### Scenario: the delete is refused while a render runs
- **Key:** `ui:delete-render:refused-while-a-render-runs`
- **Layers:** unit
- **WHEN** a render is deleted while a render session runs for its collection
- **THEN** the delete is refused, saying a render session is running
- **AND** no file is deleted

#### Scenario: the delete is refused while a session of another process renders
- **Key:** `ui:delete-render:refused-while-another-process-renders`
- **Layers:** unit
- **WHEN** a render is deleted while a render session of another process holds its collection, and the app's render
  slot is empty
- **THEN** the delete is refused, saying a render session is running
- **AND** no file is deleted, and a session held in another collection refuses nothing

#### Scenario: a reload that lands after leaving moves nothing
- **Key:** `ui:delete-render:a-reload-that-lands-after-leaving-moves-nothing`
- **Layers:** unit
- **WHEN** a render is deleted, the operator leaves the large view, and the Hub's read that followed the deletion ends
- **THEN** the Hub is not opened, whether that read was answered or refused
- **AND** a read that ends while the view stays opens the Hub on the render's cell

#### Scenario: a dismissed dialog still opens the Hub
- **Key:** `ui:delete-render:a-dismissed-dialog-still-opens-the-hub`
- **Layers:** unit
- **WHEN** *Yes* is pressed, the dialog is dismissed before the deletion answers, and the deletion succeeds
- **THEN** the Hub is read again and opens on the render's cell
- **AND** a deletion that is refused opens nothing

#### Scenario: the dialog names the bakes and videos
- **Key:** `ui:delete-render:the-dialog-names-bakes-and-videos`
- **Layers:** unit
- **WHEN** *Delete this render?* opens on a render with a bake and two videos, and on one with neither
- **THEN** the first names `edit 1`, `video 1` and `video 2`, and the second names nothing

### Requirement: A dialog holds the focus from its first control while it is open

The system SHALL open every confirming dialog — Render, Revise, Delete, and New collection or Add sources — and the key
list as a modal dialog, the page behind it inert, the focus on its first control and held inside it, and SHALL return
the focus to where it was when it closes. The Render dialog's first control SHALL be its first photograph's tile, on
which `↵` does nothing, and `Tab` SHALL move on from the tiles in the dialog's order, past each later collection's tick,
to *Keep the volume open*, which `Space` toggles and `↵` leaves alone; with no tile, the checkbox SHALL be first. The
Revise dialog's first control SHALL be its confirm button, and the Delete dialog's its *No*. The key list SHALL stand
centred over most of the window, its keys in columns by scope — everywhere, then the screen's — and `⌃/`, `Esc` and
the backdrop SHALL close it.

A key goes where the eye is. A dialog over a grid that leaves the focus on the grid sends `↵` and `Tab` to what it
covers. The Render dialog asks first which photographs render, so its first focus is on them, the checkbox one stop
after; only `Mod+↵` spends money, so `↵` on a tile or the checkbox never renders.

#### Scenario: the Render dialog opens on its first photograph
- **Key:** `ui:dialogs:the-render-dialog-opens-on-its-first-photograph`
- **Layers:** e2e
- **WHEN** the Render dialog opens on the hub, then `↵`, then `Tab` until the focus has passed every control
- **THEN** the first photograph's tile held the focus first, `↵` rendered nothing, and the focus never left the dialog
- **AND** `Esc` returns the focus to the hub cell it left

#### Scenario: the key list is a dialog
- **Key:** `ui:dialogs:the-key-list-is-a-dialog`
- **Layers:** unit
- **WHEN** `⌃/` opens the key list on a screen
- **THEN** it is a modal dialog holding the focus, the everywhere keys in one column and the screen's in another
- **AND** `⌃/`, `Esc` and a click on the backdrop each close it

#### Scenario: the key list holds the focus in a browser
- **Key:** `ui:dialogs:the-key-list-holds-the-focus-in-a-browser`
- **Layers:** e2e
- **WHEN** the key list opens on Review, then `Tab` and `⇧Tab` are pressed
- **THEN** the focus never reaches the page behind it
- **AND** `⌃/`, `Esc` and a click on the backdrop each close it, the focus returning to where it was

### Requirement: An image's large view shows its sheet and walks the photograph's row, and its thumbnail is made once

The system SHALL open an image's large view, with the sheet it was rendered from, from the hub's cell modal. `h` `l` and
the arrows on a large view SHALL walk the photograph's row — its flows in the hub's column order, each version oldest
first, each version's seeds in numeric order — replacing its address, held at either end, its head naming the step, `2
of 5`. `Esc` and *Back to Hub* on a large view SHALL open the hub focused on the cell of the image it closed, scrolled
to the window's centre, whatever opened the view. The large view of an image whose approval no hand can read SHALL be
headed damaged, naming the file, and count nothing. It SHALL refuse an address whose version is not `v` and ASCII
digits. It SHALL serve each thumbnail, a render's or a source's, from a cache in the library's `.cache/`, made on first
request and named by the image's own bytes, a source's upright. It SHALL refuse an image it cannot read, one past
Pillow's pixel bound among them, naming the file. It SHALL serve a photograph, a source or a run's copy, as the image
its bytes are, whatever its name ends in, and a source in a format the render does not read as an upright JPEG of it.

A cache the library can lose costs only its rebuild. Two collections can hold one source rendered at one seed, so only
the bytes say which image a thumbnail shows. One damaged file costs only its own image's heading. A source keeps the
name it arrived with, and one ending `.html` served by its name would run as a page on the surface's own origin; one
placed by hand in another format is still shown, as its thumbnail is. One order on every screen keeps a render's place,
and the image a large view closes may be another flow's than the one it opened on, so the hub lands on that image's
cell; the hub is the one screen of images, so a pasted address goes back there too.

#### Scenario: an address naming no version is refused
- **Key:** `ui:renders:an-address-naming-no-version-is-refused`
- **Layers:** unit
- **WHEN** an image is asked for at a version spelled in digits outside ASCII
- **THEN** the request is refused naming the version, never failed

#### Scenario: a thumbnail is made once
- **Key:** `ui:renders:a-thumbnail-is-made-once`
- **Layers:** unit
- **WHEN** an image's thumbnail is asked for twice
- **THEN** the second answer is read from `.cache/` without decoding the image

#### Scenario: a thumbnail is its own image's
- **Key:** `ui:renders:a-thumbnail-is-its-own-images`
- **Layers:** unit
- **WHEN** two collections hold different images of one source, flow, version and seed
- **THEN** each image's thumbnail is made from that image

#### Scenario: a source's thumbnail is upright
- **Key:** `ui:renders:a-source-thumbnail-is-upright`
- **Layers:** unit
- **WHEN** a source's thumbnail is asked for and its file declares a turning orientation
- **THEN** the thumbnail is drawn upright
- **AND** a second request reads it from `.cache/`

#### Scenario: the large view shows its sheet
- **Key:** `ui:renders:the-large-view-shows-its-sheet`
- **Layers:** e2e
- **WHEN** an image is opened from the cell modal
- **THEN** its large view shows the approval it was rendered from
- **AND** `Esc` returns to the hub focused on that image's cell, and that cell in view

#### Scenario: a damaged approval marks its own version
- **Key:** `ui:renders:a-damaged-approval-marks-its-version`
- **Layers:** unit
- **WHEN** one of a cell's two approvals holds a count no render takes
- **THEN** its image's large view is headed damaged, naming the file, and counts nothing
- **AND** the other version's large view is not damaged

#### Scenario: a photograph is served as the image its bytes are
- **Key:** `ui:renders:a-photograph-is-served-as-its-bytes`
- **Layers:** unit
- **WHEN** a source whose name ends `.html` holds a PNG and is asked for whole
- **THEN** it is served as `image/png`, and the browser is told not to guess another type
- **AND** a run's photograph is served the same way
- **AND** a source in another format is served as an upright JPEG of it

#### Scenario: a photograph in a third format is refused
- **Key:** `ui:renders:a-photograph-in-a-third-format-is-refused`
- **Layers:** unit
- **WHEN** a run's photograph holds bytes that are neither JPEG nor PNG and is asked for
- **THEN** the request is refused, not served
- **AND** the refusal says the bytes are neither

#### Scenario: an image it cannot read is refused
- **Key:** `ui:renders:an-unreadable-image-is-refused`
- **Layers:** unit
- **WHEN** an image past Pillow's pixel bound is read for a thumbnail, or served whole
- **THEN** it is refused, naming the file

#### Scenario: the large view walks the photograph's row
- **Key:** `ui:renders:the-large-view-walks-the-photographs-row`
- **Layers:** unit
- **WHEN** `l` is pressed on the large view of a source's first image
- **THEN** it shows the row's next image, then the next flow's first image, in the hub's column order
- **AND** at the last image `l` holds

### Requirement: Each command has one key, declared once, and none fires while typing

The system SHALL declare each keyboard command once, with its key and its label, on the screen or overlay that offers
it, and SHALL draw every key hint and the key list from those declarations, the list opening on `⌃/` on every screen
and on the app bar's `?` button; no screen SHALL carry a key bar. It SHALL match a key by the physical key, whatever
the keyboard layout, and SHALL treat Mod as `⌘` on macOS and `Ctrl` elsewhere. An open overlay SHALL take every key
before the screen beneath it, and the screen before the keys offered everywhere. While focus is in a text field, no
command SHALL fire but `Esc`, `Mod+↵`, `Mod+Z`, `⇧Mod+Z`, `Mod+K`, `⌃/` and `⌃;`, Review's `⌃P`, and on macOS Review's
`⌃H` and `⌃L`, which move between its panes, and `⌃J` and `⌃K`, which move between its fields as `↓` and `↑` do, and
in ④'s seed slots `j` `k` `↓` `↑`, which move between the slots; the field SHALL keep its own editing keys. On a grid,
a move between rows SHALL keep the column it is in, held at a shorter row's end. On the hub, in the session drawer and
where a video plays, a focused button or link SHALL keep `↵` and `Space`. An `Esc` that ends an input method's
composition SHALL be the input method's, closing nothing. `Esc` SHALL close an open suggestion list first, then leave
the field, then close the top overlay, then go back on the screen, and SHALL never close a billing alert. On macOS
Review's panes SHALL move by `⌃H` and `⌃L` alone, from a field or not, and `h` `l` and `←` `→` SHALL move within a
pane; elsewhere `h` `l` and `←` `→` SHALL move between the panes. A plain letter SHALL move the focus, and a command
SHALL take `⇧` and a letter, but for `⌫` on a chosen file, which removes it before anything is committed, and `⌫` on a
video dialog's tile, which takes the video out of that session alone, and `⇧⌫` on a large view, which asks before it
deletes the render or the video shown. No key SHALL spend money but the `Mod+↵` of the Render dialog and of the video
dialog, each confirming the price it quotes.

A key typed into a field is text, never a command; a list drawn from the declarations cannot disagree with the keys.
Option is the window manager's on Linux and types characters on macOS, and a layout moves letters but not keys.
On Linux `Ctrl+J` is the browser's and `Ctrl+K` is `Mod+K`, so the field moves are macOS's alone. A shifted letter is
not pressed in passing, so it guards what writes.

```
keydown ─▶ in a text field? ─ yes ─▶ Esc · Mod+↵ · Mod+Z · ⇧Mod+Z · Mod+K · ⌃/ · ⌃;, Review's ⌃P,
               │                     on macOS Review's ⌃H ⌃L ⌃J ⌃K, else the field's own
               │ no
               ▼
           top overlay ─▶ screen ─▶ everywhere        the first that declares the key runs
```

#### Scenario: a key is matched by the physical key
- **Key:** `ui:keys:a-key-is-matched-by-the-physical-key`
- **Layers:** unit
- **WHEN** `⇧H` is pressed on a Cyrillic layout
- **THEN** the command declared for `⇧H` runs

#### Scenario: Mod is Command or Control
- **Key:** `ui:keys:mod-is-command-or-control`
- **Layers:** unit
- **WHEN** a command declared for `Mod+K` is offered
- **THEN** `⌘K` and `Ctrl+K` each run it

#### Scenario: no command fires in a text field
- **Key:** `ui:keys:no-command-fires-in-a-text-field`
- **Layers:** unit
- **WHEN** a declared letter is pressed with focus in a text field
- **THEN** no command runs
- **AND** `Esc`, `Mod+↵`, `Mod+Z` and `Mod+K` still do

#### Scenario: a command waits until the field is left
- **Key:** `ui:keys:a-command-waits-until-the-field-is-left`
- **Layers:** e2e
- **WHEN** `⇧H` is typed into a tag field, then `Esc` and `⇧H` are pressed
- **THEN** the field holds the typed text and Review stays open
- **AND** the second `⇧H` opens the hub

#### Scenario: a focused control keeps Enter and Space
- **Key:** `ui:keys:a-focused-control-keeps-enter-and-space`
- **Layers:** unit
- **WHEN** `↵` or `Space` is pressed on the hub or in the session drawer with focus on a button or a link
- **THEN** the control answers it and the cell's command does not run

#### Scenario: an overlay takes the keys first
- **Key:** `ui:keys:an-overlay-takes-the-keys-first`
- **Layers:** unit
- **WHEN** an overlay and the screen beneath it both declare a key
- **THEN** only the overlay's command runs

#### Scenario: a screen takes the keys before everywhere
- **Key:** `ui:keys:a-screen-takes-the-keys-before-everywhere`
- **Layers:** unit
- **WHEN** a screen and the keys offered everywhere both declare a key
- **THEN** only the screen's command runs

#### Scenario: Esc closes the nearest thing first
- **Key:** `ui:keys:esc-closes-the-nearest-thing-first`
- **Layers:** unit
- **WHEN** `Esc` is pressed with a suggestion list open in a field inside an overlay
- **THEN** the list closes, and the next `Esc` leaves the field, and the next closes the overlay

#### Scenario: the key list and the hints come from the declarations
- **Key:** `ui:keys:hints-come-from-the-declarations`
- **Layers:** unit
- **WHEN** a screen declares its commands
- **THEN** its button hints and the key list name each command's key and label
- **AND** no key bar is drawn

#### Scenario: Review moves between its panes
- **Key:** `ui:keys:review-moves-between-its-panes`
- **Layers:** unit
- **WHEN** on macOS `⌃L` is pressed from the rail three times, then `l` once
- **THEN** focus moves through the source pane and the sheet to ④
- **AND** `l` moves within ④, and no pane changes

#### Scenario: a row move keeps the column
- **Key:** `ui:keys:a-row-move-keeps-the-column`
- **Layers:** unit
- **WHEN** `j` is pressed on the cell modal's third image of a row whose next row holds two
- **THEN** the focus moves to that row's second image

#### Scenario: an Esc that ends a composition closes nothing
- **Key:** `ui:keys:an-esc-ending-a-composition-closes-nothing`
- **Layers:** unit
- **WHEN** `Esc` ends an input method's composition in a field inside an overlay
- **THEN** the field keeps the focus and the overlay stays open

#### Scenario: Review's panes move from a field on macOS
- **Key:** `ui:keys:review-panes-move-from-a-field-on-macos`
- **Layers:** unit
- **WHEN** `⌃L` is pressed with focus in a tag field, on macOS and then on Linux
- **THEN** on macOS the next pane takes the focus, and on Linux nothing moves

#### Scenario: the key list opens from a field
- **Key:** `ui:keys:the-key-list-opens-from-a-field`
- **Layers:** unit
- **WHEN** `?` and then `⌃/` are pressed with focus in a text field
- **THEN** `?` is typed into the field and `⌃/` opens the key list

#### Scenario: Review's fields move from a field on macOS
- **Key:** `ui:keys:review-fields-move-from-a-field-on-macos`
- **Layers:** unit
- **WHEN** Review's commands are declared on macOS and then on Linux
- **THEN** on macOS `⌃J` and `⌃K` move to the next and the previous field from a text field
- **AND** on Linux neither is declared

#### Scenario: a letter typed in a tag field is text
- **Key:** `ui:keys:a-letter-typed-in-a-tag-field-is-text`
- **Layers:** e2e
- **WHEN** `h`, `j`, `k` and `l` are typed into a tag field on Review
- **THEN** the field holds them and no pane moves
- **AND** `Esc` closes a suggestion list first, then leaves the field

#### Scenario: the pane keys move the focus in a browser
- **Key:** `ui:keys:the-pane-keys-move-the-focus-in-a-browser`
- **Layers:** e2e
- **WHEN** the pane key — `⌃L` on macOS, `l` outside a field elsewhere — is pressed from the rail three times
- **THEN** the focus moves to the source pane, the sheet and ④
- **AND** the key for the other way returns it to the sheet

### Requirement: A render's large view shows its photograph and its bakes, and each bake has its own address

The system SHALL show on an image's large view the photograph it was rendered from as a thumbnail and, when the
render has bakes, the chain of them: the render first, then each bake of its seed by its number, each one level
further in for each bake it descends through, a row naming its number and, baked, its time, or, queued, that
it waits for the next session. A baked row SHALL open that bake's large view at `…/<seed>/edit/<k>`, showing
the bake's image, the approval's fields the render has, and the bake's record: its edit, the image it was
placed on and its time. A queued bake's view SHALL show the image it is placed on, marked queued. A bake's view
SHALL offer no *Draft from this*, no *Compare with…* and no *Delete*; `Esc`, *Back to Hub*, `h` and `l` SHALL
act as on its render's. The server SHALL serve a bake's record, its image and its thumbnail, made in the
library's cache once, and SHALL refuse a number the seed has no edit for and the image of a queued bake,
naming the render session that bakes it. A bake whose record cannot be read SHALL be listed damaged, naming
its file, and open no view, and SHALL not hide the render's other bakes. Deleting a render SHALL delete its
bakes' thumbnails with its own.

A bake is not a render: it holds no sheet of its own and no seed, so its view borrows its render's, and a
delete there would take the render and every bake with it
([D4](../../../docs/decisions.md#d4--the-ui-runs-stages-only-as-the-clis-children),
[D50](../../../docs/decisions.md#d50--the-last-render-takes-its-approval-and-a-flow-holds-only-its-own-files)).
A bake's files are named by the run's own functions, never by the surface
([D3](../../../docs/decisions.md#d3--the-hand-path-stays)).

```
the render      ·  seed 42              the large view of the render
  ↳ edit 1      ·  baked 21:52:40       opens …/42/edit/1
      ↳ edit 2  ·  queued               waits for the next session
```

#### Scenario: the chain lists the bakes in order
- **Key:** `ui:bakes:the-chain-lists-the-bakes-in-order`
- **Layers:** unit
- **WHEN** a render's seed holds a baked edit placed on the render and a queued edit placed on it
- **THEN** the render's detail lists both by number, each with its state and what it was placed on
- **AND** the page draws the second one level in from the first

#### Scenario: a bake's image and thumbnail are served
- **Key:** `ui:bakes:a-bakes-image-and-thumbnail-are-served`
- **Layers:** unit
- **WHEN** a baked edit's image and thumbnail are asked for, the thumbnail twice
- **THEN** the image is served as its bytes, and the thumbnail is a JPEG
- **AND** the second thumbnail is read from `.cache/` without decoding the image

#### Scenario: a bake's record names its edit and what it was placed on
- **Key:** `ui:bakes:a-bakes-record-names-its-edit`
- **Layers:** unit
- **WHEN** the record of an edit placed on another edit's image is asked for
- **THEN** it names the edit, that other edit's number and the state

#### Scenario: a queued bake has no image
- **Key:** `ui:bakes:a-queued-bake-has-no-image`
- **Layers:** unit
- **WHEN** the image of an edit with no image is asked for
- **THEN** the request is refused, naming the render session that bakes it

#### Scenario: a number the seed has no edit for is refused
- **Key:** `ui:bakes:an-unknown-bake-is-refused`
- **Layers:** unit
- **WHEN** a bake's record, image or thumbnail is asked for at a number the seed has no edit for, or one that
  is no number
- **THEN** the request is refused, naming the number and the render, never failed

#### Scenario: a damaged record marks its own bake
- **Key:** `ui:bakes:a-damaged-record-marks-its-bake`
- **Layers:** unit
- **WHEN** a render's seed holds a baked edit and an edit whose record is not valid JSON
- **THEN** the render's detail lists the first as baked and the second as damaged, naming its file
- **AND** the second's record, image and thumbnail routes are refused, naming the file

#### Scenario: deleting a render deletes its bakes' thumbnails
- **Key:** `ui:bakes:deleting-a-render-deletes-its-bakes-thumbnails`
- **Layers:** unit
- **WHEN** a render with a baked edit whose thumbnail is cached is deleted
- **THEN** the render's thumbnail and the bake's are deleted
- **AND** another collection's thumbnail of the same seed stays

#### Scenario: a bake's view offers no writes
- **Key:** `ui:bakes:a-bakes-view-offers-no-writes`
- **Layers:** unit
- **WHEN** the large view is opened on a bake's address, and on a render's
- **THEN** the bake's offers no *Draft from this*, no *Compare with…* and no *Delete*
- **AND** the render's offers each

### Requirement: The large view of a render offers Place a tattoo

The large view of a render SHALL offer *Place a tattoo* as a button and as the command `⇧P`,
declared once in the key store, and SHALL open the placement screen's first step on that render.

The placement screen is reached from the image it places on. `⇧T` stays the theme's
([D48](../../../docs/decisions.md#d48--a-theme-is-a-token-set-chosen-in-the-browser)).

#### Scenario: the button opens the picker on the render
- **Key:** `ui:place-offer:the-button-opens-the-picker`
- **Layers:** unit
- **WHEN** *Place a tattoo* is chosen on a render's large view
- **THEN** the route is the render's `place` route at the first step

#### Scenario: the command is declared once
- **Key:** `ui:place-offer:the-command-is-declared-once`
- **Layers:** unit
- **WHEN** the large view's commands are read
- **THEN** `place` is declared on `⇧P` and no other command takes that key

### Requirement: The placement screen has a route of its own per step

The system SHALL give the placement screen the route
`/c/<collection>/renders/<run>/<flow>/<version>/<seed>/place/<step>`, with the tattoo's name after the step where the
step needs one, and SHALL not mount the screen again when only its step or name changes. The steps SHALL be `tattoo`,
`outline`, `photo`, `render` and `review`. A step the screen does
not know SHALL redirect to its first, and a step the tattoo's mode skips SHALL redirect to the step the mode takes in
its place.

A route under a render's path would collide with `compare` unless it is its own segment, and the screen keeps its
state across steps.

#### Scenario: a step change keeps the screen mounted
- **Key:** `ui:place-route:a-step-change-keeps-the-screen-mounted`
- **Layers:** unit
- **WHEN** the route moves from the first step to the outline step of one tattoo
- **THEN** the view's key is the same

#### Scenario: an unknown step redirects to the first
- **Key:** `ui:place-route:an-unknown-step-redirects-to-the-first`
- **Layers:** unit
- **WHEN** the route names a step the screen does not know
- **THEN** it redirects to the first step of the same render

#### Scenario: the route does not collide with compare
- **Key:** `ui:place-route:the-route-does-not-collide-with-compare`
- **Layers:** unit
- **WHEN** a render's `compare` and `place` paths are resolved
- **THEN** each resolves to its own route

#### Scenario: a skipped step redirects to the step in its place
- **Key:** `ui:place-route:a-skipped-step-redirects-to-the-step-in-its-place`
- **Layers:** unit
- **WHEN** the route names `photo` for a cut, or for a tattoo that is not on this photo
- **THEN** it redirects to the step that mode takes, `render` for both

### Requirement: The panel zooms at the pointer, pans by a drag, and fits or shows 1:1

The panel SHALL show one image in a viewport, zoom it at the pointer by the wheel between the declared floor
and ceiling, pan it by a drag on the image while Shift is up, and offer *Fit* and *1:1*.
A zoom SHALL keep the image point under the pointer under it. A pan SHALL keep part of the image in the viewport.
The panel SHALL show its zoom as a percentage.

A press SHALL be one of three gestures. With Shift held it places, and a press that travels past the declared slop
does nothing. With Shift up on a point that the screen's editor names it moves that point, and with Shift up
elsewhere it pans. The cursor SHALL be a crosshair while Shift is held, the hand otherwise, and the grabbing hand while
a
pan or a move is under way.

The ink is judged at 1:1, so the panel keeps the pixel under the pointer where it was.

#### Scenario: a zoom keeps the point under the pointer
- **Key:** `ui:panel:a-zoom-keeps-the-point-under-the-pointer`
- **Layers:** unit
- **WHEN** the view is zoomed at a pointer position
- **THEN** the image point that was under the pointer is still under it

#### Scenario: a zoom is held between the floor and the ceiling
- **Key:** `ui:panel:a-zoom-is-held-between-the-floor-and-the-ceiling`
- **Layers:** unit
- **WHEN** the view is zoomed in past the ceiling, or out past the floor
- **THEN** its scale is the ceiling, or the floor

#### Scenario: a pan keeps part of the image in view
- **Key:** `ui:panel:a-pan-keeps-part-of-the-image-in-view`
- **Layers:** unit
- **WHEN** the view is panned far past an edge
- **THEN** some of the image is still in the viewport

#### Scenario: fit and 1:1
- **Key:** `ui:panel:fit-and-one-to-one`
- **Layers:** unit
- **WHEN** the view is fitted, and then set to 1:1
- **THEN** fit shows the whole image centred, and 1:1 shows one image pixel for one screen pixel about the
  viewport's centre

#### Scenario: a point converts both ways
- **Key:** `ui:panel:a-point-converts-both-ways`
- **Layers:** unit
- **WHEN** a screen point is turned into an image point and back
- **THEN** it is the screen point

#### Scenario: shift places and a plain press pans
- **Key:** `ui:panel:shift-places-and-a-plain-press-pans`
- **Layers:** unit
- **WHEN** a press is read with Shift held, with Shift up on a point, and with Shift up elsewhere
- **THEN** the gestures are place, move and pan, in that order

#### Scenario: the cursor follows Shift and the pan
- **Key:** `ui:panel:the-cursor-follows-shift-and-the-pan`
- **Layers:** unit
- **WHEN** the cursor is read with Shift held, with Shift up, and with Shift up while a pan is under way
- **THEN** it is the crosshair, the hand and the grabbing hand

### Requirement: An outline is clicked, closed on its first point and edited by dragging

With Shift held the outline editor SHALL close the outline on a click within the declared radius of the first vertex
once
it holds the declared floor of vertices, insert a vertex on an edge within the radius, and otherwise add a vertex at the
click while the outline is open. A click within the radius of a vertex SHALL never add a vertex there: on the first it
closes when the outline can, and on any other it does nothing. With Shift up the editor SHALL pan by a drag, move a
vertex
by a drag on it and remove a vertex by a double click on it. It SHALL close an open outline that holds the floor on `↵`,
undo its last change, redo what was undone until a new change, and clear itself.
A closed outline SHALL need at least the declared floor of vertices and SHALL take no more than the ceiling.
The radius SHALL be the same on screen at every zoom. Once the outline can close, the first vertex SHALL grow and read
*close* while the pointer is within the radius of it.

A press that moves is a pan or a drag, not a vertex.

#### Scenario: a click adds a vertex and the first closes
- **Key:** `ui:outline-edit:a-click-adds-a-vertex-and-the-first-closes`
- **Layers:** unit
- **WHEN** vertices are shift-clicked and then the first is shift-clicked
- **THEN** each click added a vertex, and the last closed the outline without adding one

#### Scenario: the closing radius is the same on screen at every zoom
- **Key:** `ui:outline-edit:the-radius-is-the-same-on-screen`
- **Layers:** unit
- **WHEN** a click lies the radius's screen distance from the first vertex at two zooms
- **THEN** it closes at both

#### Scenario: a drag moves a vertex
- **Key:** `ui:outline-edit:a-drag-moves-a-vertex`
- **Layers:** unit
- **WHEN** a vertex is dragged
- **THEN** it moves to the pointer's image point and the others stay

#### Scenario: a shift-click inserts on the nearest edge
- **Key:** `ui:outline-edit:a-shift-click-inserts-on-the-nearest-edge`
- **Layers:** unit
- **WHEN** a closed outline is shift-clicked near one edge
- **THEN** a vertex lies on that edge, between its ends

#### Scenario: a double click removes a vertex
- **Key:** `ui:outline-edit:a-double-click-removes-a-vertex`
- **Layers:** unit
- **WHEN** a vertex is double-clicked and the outline then has fewer than the floor
- **THEN** the vertex is gone and the outline reads as not ready

#### Scenario: undo and clear
- **Key:** `ui:outline-edit:undo-and-clear`
- **Layers:** unit
- **WHEN** a vertex is added, moved and removed, then undone three times, then cleared
- **THEN** each undo restores the state before its change, and clear leaves no vertex and an open outline

#### Scenario: the ceiling is held
- **Key:** `ui:outline-edit:the-ceiling-is-held`
- **Layers:** unit
- **WHEN** an outline of the ceiling's vertices is clicked once more
- **THEN** no vertex is added

#### Scenario: a shift-click places by where it lands
- **Key:** `ui:outline-edit:a-shift-click-places-by-where-it-lands`
- **Layers:** unit
- **WHEN** an open outline is shift-clicked on its first vertex, on another vertex, on an edge and on bare image, and a
  closed outline on bare image
- **THEN** the first closes it, another vertex changes nothing, the edge takes a vertex on it, bare image adds one, and
  a closed outline takes none

#### Scenario: a near miss never adds a vertex
- **Key:** `ui:outline-edit:a-near-miss-never-adds-a-vertex`
- **Layers:** unit
- **WHEN** an outline below the floor is shift-clicked within the radius of its first vertex, and one at the floor is
  shift-clicked a few image pixels from it
- **THEN** the first adds no vertex and the second closes

#### Scenario: redo restores what undo took
- **Key:** `ui:outline-edit:redo-restores-what-undo-took`
- **Layers:** unit
- **WHEN** a change is undone and redone, and a new change follows an undo
- **THEN** the redo restores the change, and the new change leaves nothing to redo

#### Scenario: closing needs the floor
- **Key:** `ui:outline-edit:closing-needs-the-floor`
- **Layers:** unit
- **WHEN** an open outline holds one vertex fewer than the floor, and then the floor
- **THEN** it cannot close and then can, and closing it leaves it closed

### Requirement: The outline step shows the ink and keeps its white point and tone

The outline step SHALL show the tattoo in the panel and let its outline be drawn, saving it as it changes.
Its head SHALL read the tattoo's state as the last save answered it: *outlined* once a closed outline is saved, and
*not outlined* while the saved outline is open.
Once the outline is closed it SHALL offer the ink view beside the photograph or image,
drawn from the server's answer on the crop's offset.
It SHALL show the automatic white point as an 8-bit grey and let the operator set one by hand,
stored as the scale on the automatic point, and return to automatic.
It SHALL offer *neutral* and *depth* from 1.0 to 2.0, and *Reset* to the kind's defaults once either differs.
On a cut it SHALL show the photograph with the ink at full strength inside the outline
and the photograph dimmed around it, and the size of the ink on the photograph,
and offer *Upload a tattoo instead*, which keeps a new tattoo under its own name and leaves the cut kept.
While the outline is open the controls SHALL be disabled, and one line above them SHALL say how to close it:
*add N more points to close · K of F* while the outline holds K points, fewer than the floor F of `outline_min`, and
*close the outline on its first point · K points* from the floor on; once it is closed the line SHALL go.
The step SHALL carry no line that explains its gestures.

The ink view is the judge: nothing on the screen grades the cut. The head reads what the server kept, so a close shows
at once and not at the next visit.

#### Scenario: the white grey converts to a scale and back
- **Key:** `ui:outline-step:the-white-grey-converts-to-a-scale-and-back`
- **Layers:** unit
- **WHEN** an 8-bit grey is set by hand against an automatic grey
- **THEN** the stored scale is their ratio, and the grey shown is the automatic grey times the scale, rounded

#### Scenario: a scale of one is automatic
- **Key:** `ui:outline-step:a-scale-of-one-is-automatic`
- **Layers:** unit
- **WHEN** the white scale is 1.0
- **THEN** the state reads *auto*, and any other scale reads *set by hand*

#### Scenario: reset appears when the tone differs from the default
- **Key:** `ui:outline-step:reset-appears-when-the-tone-differs`
- **Layers:** unit
- **WHEN** a cut's depth is changed from 1.6
- **THEN** *Reset* is offered, and choosing it restores neutral on and depth 1.6

#### Scenario: the controls wait for a closed outline
- **Key:** `ui:outline-step:the-controls-wait-for-a-closed-outline`
- **Layers:** unit
- **WHEN** the outline is open
- **THEN** the ink view, the white point and the tone are disabled

#### Scenario: one line says how to close
- **Key:** `ui:outline-step:one-line-says-how-to-close`
- **Layers:** unit
- **WHEN** an outline of three vertices and of five vertices is open under a floor of 3, and then closed
- **THEN** the line reads *close the outline on its first point · 3 points* and then *· 5 points*, and a closed outline
  has none

#### Scenario: the line names the floor while the outline is short of it
- **Key:** `ui:outline-step:the-line-names-the-floor-while-the-outline-is-short`
- **Layers:** unit
- **WHEN** an outline of no vertex, one vertex and two vertices is open under a floor of 3
- **THEN** the line reads *add 3 more points to close · 0 of 3*, then *add 2 more points to close · 1 of 3*, then
  *add 1 more point to close · 2 of 3*

#### Scenario: the size of the cut's ink is the outline's box
- **Key:** `ui:outline-step:the-size-of-the-cuts-ink-is-the-outlines-box`
- **Layers:** unit
- **WHEN** a cut's closed outline spans a box of the photograph
- **THEN** the source line gives that box's width and height in photograph pixels

#### Scenario: uploading instead keeps the cut
- **Key:** `ui:outline-step:uploading-instead-keeps-the-cut`
- **Layers:** unit
- **WHEN** a tattoo is uploaded instead of a cut named `bow`
- **THEN** its name starts as `bow_closeup`, and `bow` is still kept

#### Scenario: the head reads the save's answer
- **Key:** `ui:outline-step:the-head-reads-the-saves-answer`
- **Layers:** unit
- **WHEN** a closed outline is saved on a tattoo read as not outlined, and then an open one is saved
- **THEN** the head's state reads *outlined* after the first answer and *not outlined* after the second

### Requirement: Pairs are placed by clicks on two images

With Shift held the pair editor SHALL place the next point on the image clicked and let the other image wait for its
match,
complete the pair by a click on the waiting image, and move the lone point by a click on the image that holds it. A
click
within the declared radius of a point SHALL select its pair and place nothing, with Shift held or not. With Shift up a
drag
SHALL move a point that it starts on and otherwise pan. The editor SHALL delete the selected pair so that the later
pairs
renumber, undo the last placement, move or delete, redo what was undone until a new change, and clear every pair. The
radius SHALL be the same on screen at every zoom, and the pairs SHALL have no maximum. A stage SHALL go forward only
with
its floor of pairs and no lone point, and SHALL say why it waits, by the pairs it lacks or the point that has no match.
The
pairs SHALL stay when the screen moves from one step to another.

Either image may go first, so the operator clicks where the tattoo is clearest. The floors are declared once and read
by the page and the server alike.

#### Scenario: a click places a point and the other image waits
- **Key:** `ui:pairs:a-click-places-a-point-and-the-other-image-waits`
- **Layers:** unit
- **WHEN** a point is shift-clicked on the tattoo's image
- **THEN** the pair holds it as point 1, and the photograph is the waiting image

#### Scenario: a click on the waiting image completes the pair
- **Key:** `ui:pairs:a-click-on-the-waiting-image-completes-the-pair`
- **Layers:** unit
- **WHEN** the waiting image is shift-clicked
- **THEN** the pair is complete and no image waits

#### Scenario: a click on the image that holds the lone point moves it
- **Key:** `ui:pairs:a-click-on-the-image-that-holds-the-lone-point-moves-it`
- **Layers:** unit
- **WHEN** the image that holds the lone point is shift-clicked again
- **THEN** the lone point is at the new place, and the other image still waits

#### Scenario: a click near a point selects its pair
- **Key:** `ui:pairs:a-click-near-a-point-selects-its-pair`
- **Layers:** unit
- **WHEN** a click lies within the radius of a placed point
- **THEN** that point's pair is selected, and no point is placed

#### Scenario: the radius is the same on screen at every zoom
- **Key:** `ui:pairs:the-radius-is-the-same-on-screen-at-every-zoom`
- **Layers:** unit
- **WHEN** a click lies the radius's screen distance from a point at two zooms
- **THEN** it selects the pair at both

#### Scenario: a drag moves a point
- **Key:** `ui:pairs:a-drag-moves-a-point`
- **Layers:** unit
- **WHEN** a placed point is dragged
- **THEN** it is at the pointer's image point, and the other points stay

#### Scenario: a delete renumbers the later pairs
- **Key:** `ui:pairs:a-delete-renumbers-the-later-pairs`
- **Layers:** unit
- **WHEN** the second of four pairs is deleted
- **THEN** three pairs stand, numbered 1 to 3, in their old order

#### Scenario: undo and clear
- **Key:** `ui:pairs:undo-and-clear`
- **Layers:** unit
- **WHEN** a point is placed, moved and then deleted, and each is undone, and then every pair is cleared
- **THEN** each undo restores the state before its change, and clear leaves no pair

#### Scenario: there is no maximum
- **Key:** `ui:pairs:there-is-no-maximum`
- **Layers:** unit
- **WHEN** forty pairs are placed
- **THEN** all forty stand

#### Scenario: forward waits for the floor and says why
- **Key:** `ui:pairs:forward-waits-for-the-floor-and-says-why`
- **Layers:** unit
- **WHEN** two pairs stand against a floor of six, and then six stand with a lone point 7
- **THEN** forward waits with *6 pairs needed · 2 placed*, and then with *point 7 has no match*

#### Scenario: the pairs stay across steps
- **Key:** `ui:pairs:the-pairs-stay-across-steps`
- **Layers:** unit
- **WHEN** pairs are placed on one step and the screen moves to the next step and back
- **THEN** the same pairs stand

#### Scenario: a plain click selects and places nothing
- **Key:** `ui:pairs:a-plain-click-selects-and-places-nothing`
- **Layers:** unit
- **WHEN** a click with Shift up lies within the radius of a placed point, and another lies on bare image
- **THEN** the first selects that point's pair and the second changes nothing

#### Scenario: redo restores what undo took
- **Key:** `ui:pairs:redo-restores-what-undo-took`
- **Layers:** unit
- **WHEN** a placement is undone and redone, and a new change follows an undo
- **THEN** the redo restores the placement, and the new change leaves nothing to redo

### Requirement: The live preview follows the pairs

The page SHALL ask the server for the preview once the preview's floor of complete pairs stand, a declared time after
the last change, and SHALL draw the newest answer only, by multiplying it over the target at the operator's opacity,
with a way to hide it. While an answer is asked, the last one SHALL stay at half opacity. A refusal SHALL be shown
with its fix and SHALL clear the answer before it.

The preview is what catches a bad click while it is made, so it follows each change and never shows an old warp as a
new one.

#### Scenario: nothing is asked below the floor
- **Key:** `ui:preview:nothing-is-asked-below-the-floor`
- **Layers:** unit
- **WHEN** two complete pairs stand against a floor of three
- **THEN** no preview is asked

#### Scenario: one ask follows a burst of changes
- **Key:** `ui:preview:one-ask-follows-a-burst-of-changes`
- **Layers:** unit
- **WHEN** three changes come within the declared time
- **THEN** one preview is asked, the declared time after the last

#### Scenario: the newest answer wins
- **Key:** `ui:preview:the-newest-answer-wins`
- **Layers:** unit
- **WHEN** an older ask is answered after a newer one
- **THEN** the older answer is dropped and the newer stays drawn

#### Scenario: the last answer is dimmed while the next is asked
- **Key:** `ui:preview:the-last-answer-is-dimmed-while-the-next-is-asked`
- **Layers:** unit
- **WHEN** a preview is drawn and a change asks for another
- **THEN** the drawn one is at half opacity until the new answer comes

#### Scenario: a refusal clears the answer and shows its fix
- **Key:** `ui:preview:a-refusal-clears-the-answer-and-shows-its-fix`
- **Layers:** unit
- **WHEN** an ask is refused
- **THEN** no answer is drawn, and the refusal's words are shown

### Requirement: The outline step goes forward to the stage its tattoo takes

The outline step SHALL go forward, once its outline is closed, to the stage the tattoo takes on this photograph: stage
1 for an uploaded tattoo, the direct stage for a tattoo that is not on this photo, and stage 2 for a cut. The stepper
SHALL list the steps of that mode, each keeping its number, so a number names one screen in every mode. While the
outline is open, forward SHALL wait and say so with the points placed, and with the floor of `outline_min` while the
points are fewer than it.

```
two stages   ① tattoo · ② outline · ③ tattoo ↔ photograph · ④ photograph ↔ render · ⑤ review
direct       ① tattoo · ② outline · ③ tattoo ↔ render · ⑤ review
cut          ① tattoo · ② outline · ④ photograph ↔ render · ⑤ review
```

A number that meant stage 2 in one mode and stage 1 in another would mislead an operator who moves between modes on
one photograph.

#### Scenario: the stepper lists the steps of the mode
- **Key:** `ui:stages:the-stepper-lists-the-steps-of-the-mode`
- **Layers:** unit
- **WHEN** the steps of an uploaded tattoo, a direct tattoo and a cut are listed
- **THEN** each list holds the steps drawn above, with the numbers kept

#### Scenario: forward goes to the stage of the mode
- **Key:** `ui:stages:forward-goes-to-the-stage-of-the-mode`
- **Layers:** unit
- **WHEN** the outline is closed on an uploaded tattoo, a direct tattoo and a cut
- **THEN** forward is stage 1, the direct stage and stage 2

#### Scenario: forward waits for a closed outline
- **Key:** `ui:stages:forward-waits-for-a-closed-outline`
- **Layers:** unit
- **WHEN** the outline is open with 27 points under a floor of 3
- **THEN** forward waits, saying *outline open · 27 points*

#### Scenario: forward names the floor while the outline is short of it
- **Key:** `ui:stages:forward-names-the-floor-while-the-outline-is-short`
- **Layers:** unit
- **WHEN** the outline is open with one point under a floor of 3
- **THEN** forward waits, saying *outline open · 1 of 3 points*

### Requirement: A tattoo not on this photo is paired with the render directly

The direct stage SHALL pair the tattoo's ink view with the render, with a floor of pairs of its own, preview the ink
on the render, and carry the limb and exclusion tools of the render stage. Choosing *not on this photo* SHALL keep the
tattoo's stage-1 pairs, and clearing it SHALL restore them. A cut SHALL not offer the choice.

A tattoo newer than its photograph has no ink to match there, so its pairs go to the render.

#### Scenario: the flag skips stage 1
- **Key:** `ui:direct:the-flag-skips-stage-1`
- **Layers:** unit
- **WHEN** an outlined upload is chosen as *not on this photo*
- **THEN** its mode is direct, and its steps hold no stage 1

#### Scenario: the direct stage has its own floor
- **Key:** `ui:direct:the-direct-stage-has-its-own-floor`
- **Layers:** unit
- **WHEN** five pairs stand on the direct stage against a floor of six
- **THEN** forward waits, saying *6 pairs needed · 5 placed*

#### Scenario: a cut does not offer the flag
- **Key:** `ui:direct:a-cut-does-not-offer-the-flag`
- **Layers:** unit
- **WHEN** a cut's card is read
- **THEN** it offers no *not on this photo*

### Requirement: The render stage draws a limb outline and exclusions

The render stage and the direct stage SHALL let the operator draw one limb outline, which keeps the ink inside it, and
any number of exclusion outlines, each removing the ink inside it, by shift-clicks closed on the first point or on `↵`
as the outline editor does, and edit any of them by its row. While an outline is drawn, the pairs SHALL not take a
click, and `Mod+Z`, `⇧Mod+Z` and `↵` SHALL act on the outline. Each outline SHALL list as a row saying its points and
what
it does. The page SHALL offer no way to remove an outline and SHALL carry no line that explains the gestures.

The hair or the clothing in front of a limb must stay free of ink, and the render's pixels, not the photograph's, show
where it is.

#### Scenario: one limb and any number of exclusions
- **Key:** `ui:render-stage:one-limb-and-any-number-of-exclusions`
- **Layers:** unit
- **WHEN** a limb is drawn and closed, a second limb is begun, and three exclusions are drawn
- **THEN** the second limb edits the first, and four outlines are listed

#### Scenario: a row says what the outline does
- **Key:** `ui:render-stage:a-row-says-what-the-outline-does`
- **Layers:** unit
- **WHEN** a limb of 9 points and an exclusion of 8 points are listed
- **THEN** the rows read *9 points · keeps* and *8 points · removes*

#### Scenario: the pairs take no click while an outline is drawn
- **Key:** `ui:render-stage:the-pairs-take-no-click-while-an-outline-is-drawn`
- **Layers:** unit
- **WHEN** an exclusion is being drawn
- **THEN** the pair editor is held, and the row reads *drawing · n points*

### Requirement: The review shows the tattoo placed and bakes it

The review SHALL show the crop of the image the tattoo is placed on before and after, side by side, each fitted to its
column, the before being the image placed on and the after the image with the tattoo over it, and no other image. It
SHALL summarise the placement: the image it is placed on, the tattoo with its source, its outline's points and its white
point, its tone only where it differs from the tattoo kind's default, the pairs of each stage, and the outlines. The
summary SHALL stand in a column to the right of the crops, with a button to go back to each earlier stage and *Bake* in
one row. *Bake* SHALL ask the server for the bake and then say that the bake is queued for the next render session, with
the edit's number. It SHALL wait while a stage lacks its floor, saying which.

Nothing here spends: the bake is a request and the pod runs it in a later session. The crops fit their columns so that
the before and the after are seen together.

```
┌────────────┬────────────┬─────────────────┐
│ before     │ after      │ summary         │
│            │            │ [Back…] [Bake]  │
└────────────┴────────────┴─────────────────┘
```

#### Scenario: the tattoo row names the source and the white point
- **Key:** `ui:review:the-tattoo-row-names-the-source-and-the-white-point`
- **Layers:** unit
- **WHEN** a cut with 36 outline points, an automatic white of 119 and the photograph's default tone is summarised
- **THEN** the row reads *bow · cut from meadow_02 · outline 36 points · white 119 · neutral · depth 1.6*

#### Scenario: an upload's default tone is left out
- **Key:** `ui:review:an-uploads-default-tone-is-left-out`
- **Layers:** unit
- **WHEN** an upload with neutral off and depth 1.0 is summarised, and then one with depth 1.4
- **THEN** the first row names no tone, and the second names depth 1.4

#### Scenario: the summary lists the pairs of the mode
- **Key:** `ui:review:the-summary-lists-the-pairs-of-the-mode`
- **Layers:** unit
- **WHEN** a two-stage placement, a direct one and a cut are summarised
- **THEN** the first lists stage 1 and stage 2, the second the tattoo ↔ render pairs, and the cut stage 2 alone

#### Scenario: bake waits for a stage and then queues
- **Key:** `ui:review:bake-waits-for-a-stage-and-then-queues`
- **Layers:** unit
- **WHEN** stage 2 holds fewer pairs than its floor, and then the bake is answered with edit 3
- **THEN** *Bake* waits with the pairs lacking, and then the state reads *queued · edit 3 · next render session*

#### Scenario: the crops are fitted to their columns
- **Key:** `ui:review:the-crops-are-fitted-to-their-columns`
- **Layers:** unit
- **WHEN** the crop of a 100 by 50 box at 250, 275 is fitted on a render of 1100 by 600
- **THEN** the frame's aspect ratio is the box's, 100 / 50
- **AND** the render is sized at 1100% and placed at 25% 50%, so the box fills the frame

### Requirement: Leaving with a point unmatched asks first

The page SHALL, when the operator leaves a stage that holds a point with no match, ask first, naming the point and
the image that lacks its match, the pairs that stand and, for stage 1, when they were saved. *Stay* SHALL keep the
stage open. *Leave* SHALL drop the lone point alone and keep every pair. A stage with no lone point SHALL be left
without asking.

A pair is saved as it is made, so the one thing a leave loses is the point that has no match.

#### Scenario: a lone point asks and a clean stage does not
- **Key:** `ui:leave:a-lone-point-asks-and-a-clean-stage-does-not`
- **Layers:** unit
- **WHEN** a stage with a lone point is left, and then one without
- **THEN** the first asks and the second leaves

#### Scenario: the dialog names the point and its missing match
- **Key:** `ui:leave:the-dialog-names-the-point-and-its-missing-match`
- **Layers:** unit
- **WHEN** point 8 lies on the tattoo and has no match on the photograph
- **THEN** the dialog reads *Point 8 has no match on the photograph*, and names the pairs that stand

#### Scenario: leaving drops the lone point and keeps the pairs
- **Key:** `ui:leave:leaving-drops-the-lone-point-and-keeps-the-pairs`
- **Layers:** unit
- **WHEN** *Leave* is chosen with seven pairs and a lone point 8
- **THEN** seven pairs stand and point 8 is gone

### Requirement: A proposed pair is accepted by a button or a drag

A proposed pair SHALL be a pair marked proposed, numbered after the pairs held, drawn with a dashed marker. *Accept*
SHALL accept the selected proposed pair and *Accept all* every proposed pair, a proposed pair accepted being an
ordinary pair. Dragging either point of a proposed pair SHALL accept it. Undo SHALL restore the state before an accept
and never remove the arrival, and delete SHALL remove a proposed pair as it removes any pair. A proposed pair SHALL be
sent to the server as any pair is, with no mark. The component SHALL declare no key.

The operator corrects what the proposal got wrong, and a drag is the correction, so it is also the acceptance.

#### Scenario: proposed pairs arrive numbered after the held ones
- **Key:** `ui:proposal:proposed-pairs-arrive-numbered-after-the-held-ones`
- **Layers:** unit
- **WHEN** a proposal of four pairs arrives while two ordinary pairs are held
- **THEN** pairs 3 to 6 are the proposed ones, in the answer's order

#### Scenario: accept takes the selected pair
- **Key:** `ui:proposal:accept-takes-the-selected-pair`
- **Layers:** unit
- **WHEN** one of four proposed pairs is selected and accepted
- **THEN** that pair is an ordinary pair and three stay proposed

#### Scenario: accept all takes every pair
- **Key:** `ui:proposal:accept-all-takes-every-pair`
- **Layers:** unit
- **WHEN** four proposed pairs and one ordinary pair are accepted all
- **THEN** every pair is ordinary and none is proposed

#### Scenario: a drag accepts the pair it moves
- **Key:** `ui:proposal:a-drag-accepts-the-pair-it-moves`
- **Layers:** unit
- **WHEN** a point of a proposed pair is dragged
- **THEN** the point is at the pointer and the pair is ordinary, and the other proposed pairs stay proposed

#### Scenario: undo restores a proposed pair
- **Key:** `ui:proposal:undo-restores-a-proposed-pair`
- **Layers:** unit
- **WHEN** a proposed pair is accepted and then undone
- **THEN** it is proposed again, at its place

#### Scenario: undo never removes the arrival
- **Key:** `ui:proposal:undo-never-removes-the-arrival`
- **Layers:** unit
- **WHEN** a point is clicked while a proposal is asked, the proposal arrives, and undo is asked twice
- **THEN** the click is undone, and the proposed pairs stand through both

#### Scenario: a proposed pair is sent as an ordinary pair
- **Key:** `ui:proposal:a-proposed-pair-is-sent-as-an-ordinary-pair`
- **Layers:** unit
- **WHEN** the pairs are made ready for a preview while one pair is proposed
- **THEN** each pair is its two points, and none carries a mark

#### Scenario: a deleted proposed pair is gone
- **Key:** `ui:proposal:a-deleted-proposed-pair-is-gone`
- **Layers:** unit
- **WHEN** the second of four proposed pairs is deleted
- **THEN** three pairs stand, numbered 1 to 3, all still proposed

### Requirement: Forward waits while a pair is proposed

Stage 2 SHALL go forward only when no pair is proposed, as well as with the floor and with no lone point of the pairs
editor. While a pair is proposed it SHALL say so as its reason, before the floor and the lone point.

A proposed pair is a guess, and a bake of a guess the operator never read is the failure the screen exists to prevent.

#### Scenario: forward waits while a pair is proposed and says so
- **Key:** `ui:proposal:forward-waits-while-a-pair-is-proposed-and-says-so`
- **Layers:** unit
- **WHEN** four pairs stand, all proposed, against a floor of eight
- **THEN** forward waits, saying *4 proposed · accept or delete them*, and not the floor

#### Scenario: forward goes when every pair is accepted
- **Key:** `ui:proposal:forward-goes-when-every-pair-is-accepted`
- **Layers:** unit
- **WHEN** nine proposed pairs stand against a floor of eight, and are accepted all
- **THEN** forward goes

### Requirement: The placement screen declares undo, redo and close and no other key

The placement screen SHALL declare, through the app's key store, `Mod+Z` to undo, `⇧Mod+Z` to redo and `↵` to close an
outline that can close, on the outline step, on the stages that hold pairs and on the render stage's sketch, and SHALL
declare no other command. The keys SHALL be listed with the app's keys. A text field SHALL keep its own `Mod+Z`,
`⇧Mod+Z`
and `↵`, and a focused control SHALL keep `↵`. Only the panel SHALL listen to the keyboard, for Shift alone, to draw its
cursor. The keys the app answers everywhere SHALL stay, and a dialog SHALL close on `esc` as every dialog does. The
confirmation dialog the screen opens SHALL declare its own overlay keys while it is open, as the app's dialogs do.

A key of the screen is one the hand reaches for while it holds the mouse; every other key waits until the screen has
been
used and shows which are useful. A dialog is an overlay of the app and holds its keys only while it is open.

#### Scenario: the screen declares only undo, redo and close
- **Key:** `ui:place-keys:the-screen-declares-only-undo-redo-and-close`
- **Layers:** unit
- **WHEN** the sources of the screen and its components are read
- **THEN** only the outline step and the two stages that hold pairs declare commands, each only `undo`, `redo` and
  `close`, the confirmation dialog alone declares overlay commands, and only the panel reads `keydown` and `keyup`

#### Scenario: undo, redo and close run from the keys
- **Key:** `ui:place-keys:undo-redo-and-close-run-from-the-keys`
- **Layers:** unit
- **WHEN** `⌘Z`, `⇧⌘Z` and `↵` are pressed on a Mac, and `Ctrl+Z`, `Ctrl+⇧Z` and `↵` elsewhere
- **THEN** undo, redo and close run, once each
- **AND** none runs with focus in a text field, and `↵` does not run with focus on a button

#### Scenario: the keys are listed with the app's keys
- **Key:** `ui:place-keys:the-keys-are-listed-with-the-apps`
- **Layers:** unit
- **WHEN** the three commands are declared on the screen
- **THEN** the key list holds `undo`, `redo` and `close` with their keys

### Requirement: The picker shows the render and lists the kept tattoos, and takes an upload or a cut

The picker, the first step, SHALL show at its top the render and the photograph it was made from, the render left and
the photograph right, each fitted to half the page's width, over the forms and the kept tattoos.
It SHALL list as a card each upload and each cut of this render's photograph, with its image, its name, its state,
*outlined*, *not outlined* or *ready for this photograph*, and what it came from: when it was kept,
the size it came with when downscaled, its stage-1 pairs on this photograph, or the photograph a cut is from.
It SHALL list no cut of another photograph.
A cut's card SHALL show its own crop of the photograph: the outline's box, drawn as the ink view once the cut is
outlined, and the whole photograph while the outline holds no box.
It SHALL take an upload through the import's staging and keep it under a name the operator may change,
and SHALL offer *Cut from this photo*, which keeps a cut of the render's photograph under a name.
Each form SHALL say in a line under its heading what it takes: the upload, the tattoo's design on its own,
a flat image and not a photo of skin; the cut, the tattoo as it shows on this render's photograph.
A card SHALL offer *Remove*, which opens a modal dialog, *Remove this tattoo?*, naming the tattoo, whose *No* comes
first and holds the focus; `h` `l` and `←` `→` SHALL move between *No* and *Yes*, `↵` SHALL press the focused one,
and `Esc` SHALL answer *No*. *Yes* SHALL remove the tattoo and list the rest again, and a refusal SHALL be shown in
the dialog.
A tattoo is ready for this photograph when it is outlined and, if uploaded,
holds the floor of stage-1 pairs on it or is flagged *not on this photo*.
An uploaded card SHALL offer *not on this photo*, a cut's SHALL not.
A refusal SHALL be shown with its fix. Choosing a card SHALL open the step its state asks:
the outline until the tattoo is outlined, then stage 1, the direct stage or stage 2 as its mode takes.

The picker is where a tattoo enters the screen, so it shows state and the way forward,
and a ready tattoo goes straight to the stage that places it.
A cut is the photograph's own, so another render of that photograph lists it and every other render does not.
The render and its photograph are what a tattoo is placed between, and two cuts of one photograph read alike
unless each shows its own crop. *No* first makes a stray `↵` remove nothing, as it does for a render's deletion.

```
render            │ photograph
upload form       │ cut form
kept tattoos      │ each card: its image, name, state, source, Remove
```

#### Scenario: the cards show the state and the source
- **Key:** `ui:picker:the-cards-show-the-state-and-the-source`
- **Layers:** unit
- **WHEN** an outlined upload and a cut that is not outlined are listed
- **THEN** the upload's card reads *outlined* and the cut's reads *not outlined* and *from* its photograph

#### Scenario: an upload's name starts as the file's stem
- **Key:** `ui:picker:an-uploads-name-starts-as-the-files-stem`
- **Layers:** unit
- **WHEN** `IMG_5521.heic` is chosen for upload
- **THEN** its name field starts as `IMG_5521`

#### Scenario: a cut of another photograph cannot be chosen here
- **Key:** `ui:picker:a-cut-of-another-photograph-cannot-be-chosen`
- **Layers:** unit
- **WHEN** the picker asks for the list of a render
- **THEN** the path it asks names the render's photograph digest
- **AND** a card reads a cut as that photograph's own, and carries no state for being another photograph's

#### Scenario: a refusal shows its fix
- **Key:** `ui:picker:a-refusal-shows-its-fix`
- **Layers:** unit
- **WHEN** an upload is refused because its name is taken
- **THEN** the card's form shows the refusal beside the name

#### Scenario: a card is ready for this photograph
- **Key:** `ui:picker:a-card-is-ready-for-this-photograph`
- **Layers:** unit
- **WHEN** an outlined upload holds six stage-1 pairs on this photograph, and an outlined cut is from it
- **THEN** both read *ready for this photograph*, and the upload's sub-line reads *stage 1 · 6 pairs*

#### Scenario: a card opens the step its state asks
- **Key:** `ui:picker:a-card-opens-the-step-its-state-asks`
- **Layers:** unit
- **WHEN** a card is chosen that is not outlined, one that is outlined with no pairs, and one that is ready
- **THEN** they open the outline, stage 1 and stage 2

#### Scenario: not on this photo is offered on an upload alone
- **Key:** `ui:picker:not-on-this-photo-is-offered-on-an-upload-alone`
- **Layers:** unit
- **WHEN** an upload's card and a cut's card are read
- **THEN** the upload's offers *not on this photo*, and the cut's does not

#### Scenario: remove asks in a dialog
- **Key:** `ui:picker:remove-asks-in-a-dialog`
- **Layers:** unit
- **WHEN** *Remove* is pressed on the card `bow`, and *Delete* on a render's large view
- **THEN** the first dialog is titled *Remove this tattoo?* and names `bow`
- **AND** the second is titled *Delete this render?*
- **AND** the second names nothing under its title

#### Scenario: a cut's card shows its own crop
- **Key:** `ui:picker:a-cuts-card-shows-its-own-crop`
- **Layers:** unit
- **WHEN** two cuts of one photograph are outlined in different boxes, and a third holds no point
- **THEN** the first two crops differ, each its box fitted to the card's frame, and the third has no crop

#### Scenario: each form says what it takes
- **Key:** `ui:picker:each-form-says-what-it-takes`
- **Layers:** unit
- **WHEN** the lines under the upload form's and the cut form's headings are read
- **THEN** the upload's says the tattoo's design on its own, a flat image and not a photo of skin
- **AND** the cut's says the tattoo as it shows on this render's photograph

#### Scenario: a dismissed removal still lists the rest
- **Key:** `ui:picker:a-dismissed-removal-still-lists-the-rest`
- **Layers:** unit
- **WHEN** *Yes* is pressed on a tattoo, the dialog is dismissed before the removal answers, and the removal succeeds
- **THEN** the picker is told the tattoo is removed, so the list is read again without it
- **AND** a removal that is refused tells it nothing

#### Scenario: a crop that lands after leaving is dropped
- **Key:** `ui:picker:a-crop-that-lands-after-leaving-is-dropped`
- **Layers:** unit
- **WHEN** a cut's card is left before its ink view answers, and the answer then lands
- **THEN** no object URL is made for it
- **AND** an answer that lands while the card stays is shown

### Requirement: Stage 2 proposes its pairs when it opens with none, once the saved outline is read

The photograph-to-render stage, for a tattoo placed in two stages and for a cut, SHALL ask the server for proposed pairs
once, when it opens on a tattoo and render with no pair held, sending the tattoo's points on the photograph: the
photograph side of the stage-1 pairs, or a cut's outline. It SHALL ask only once the tattoo's saved outline is read,
and SHALL ask nothing for a tattoo with no point to send. It SHALL show that it is asking, and SHALL show a refusal as
one plain line, with the pair editor still taking clicks. An answer with no pair SHALL say so. A stage that holds a
pair, the direct stage, and a stage already asked on this tattoo and render while the tattoo is held SHALL ask nothing.
Leaving the tattoo for another SHALL forget the ask, with any answer still on its way, so that returning to the tattoo
with no pair held asks again.

Proposing is a convenience on top of clicking, so it never blocks the editor and never asks twice for the same work.
The pairs of a tattoo that was left are gone, and so is the ask that made them. A stage that opens before the saved
outline arrives would send the outline it held before, and the server refuses a request with no point.

#### Scenario: a stage with no pairs asks once
- **Key:** `ui:proposal:a-stage-with-no-pairs-asks-once`
- **Layers:** unit
- **WHEN** stage 2 opens on a two-stage tattoo with no pair held, and is opened again after the answer
- **THEN** the first opening asks and the second does not

#### Scenario: a stage with pairs asks nothing
- **Key:** `ui:proposal:a-stage-with-pairs-asks-nothing`
- **Layers:** unit
- **WHEN** stage 2 opens with one pair held
- **THEN** no proposal is asked

#### Scenario: the direct stage asks nothing
- **Key:** `ui:proposal:the-direct-stage-asks-nothing`
- **Layers:** unit
- **WHEN** the stage between a tattoo and a render opens with no pair held
- **THEN** no proposal is asked

#### Scenario: the points sent are the tattoo's on the photograph
- **Key:** `ui:proposal:the-points-sent-are-the-tattoos-on-the-photograph`
- **Layers:** unit
- **WHEN** a proposal is asked for an upload with stage-1 pairs, and then for a cut with an outline
- **THEN** the first sends the stage-1 pairs' photograph points and the second sends the outline's points

#### Scenario: the page shows that it is asking
- **Key:** `ui:proposal:the-page-shows-that-it-is-asking`
- **Layers:** unit
- **WHEN** a proposal is asked and not yet answered
- **THEN** the view is asking, and after the answer it is not

#### Scenario: a refusal says so in a plain line and the clicks still work
- **Key:** `ui:proposal:a-refusal-says-so-in-a-plain-line-and-the-clicks-still-work`
- **Layers:** unit
- **WHEN** the proposal is refused, whatever its words, and a point is then clicked
- **THEN** the view shows one plain line and none of the words, and the click places the point

#### Scenario: an empty answer says so
- **Key:** `ui:proposal:an-empty-answer-says-so`
- **Layers:** unit
- **WHEN** the proposal is answered with no pair
- **THEN** the view says nothing was proposed, and no pair is added

#### Scenario: returning to a tattoo asks again
- **Key:** `ui:proposal:returning-to-a-tattoo-asks-again`
- **Layers:** unit
- **WHEN** a tattoo's proposal is answered, another tattoo is held, and the first is held again
- **THEN** the first is due again, and an answer still on its way from before is not applied

#### Scenario: an ask waits for the saved outline
- **Key:** `ui:proposal:an-ask-waits-for-the-saved-outline`
- **Layers:** unit
- **WHEN** stage 2 opens on a cut while its tattoo is read again, and then on a tattoo with no point
- **THEN** no ask is due while the read is on its way or with no point, and one is due once a saved outline has arrived

### Requirement: A video of an image is made on a screen of its own

The system SHALL offer *Make a video* and `⇧V` on the large view of a render, of a baked bake and of a queued video,
opening a screen of its own address that shows the still, the recipes' motions in a *loop* and a *one-way* group, the
chosen motion's composed prompt, a seed, a seconds field with *−* and *+* beside it on `-` and `=`, the video's size,
frame rate, frame count and length, and *Queue* on `Mod+↵`. The seconds SHALL hold the offer's bounds, a loop motion
SHALL cap them at a loop's most, and choosing a loop motion SHALL clamp them to it. A prompt the operator edits SHALL be
kept for its motion while the screen stays and SHALL be restorable to the composed one, and leaving with an edit held
SHALL ask first. *Queue* SHALL send what the screen shows and then open the queued video's view, and a refusal SHALL
stand on the screen with nothing lost.

Queueing is free, so the screen is where a person looks and words a clip, and a later session spends the money. The
bounds are the offer's, so the screen holds no copy of them to drift from the verb's. An edited prompt is work, so
neither a change of motion nor a stray key loses it.

```
  416×608 · 32 fps · 320 frames · 10 s          seconds  [ − ] 10 [ + ]     − and + on - and =
```

#### Scenario: Make a video is offered on an image with a file
- **Key:** `ui:make-video:offered-on-an-image-with-a-file`
- **Layers:** unit
- **WHEN** the large view is opened on a render, a baked bake, a queued bake and a queued video
- **THEN** each but the queued bake offers *Make a video*

#### Scenario: the motions are grouped
- **Key:** `ui:make-video:the-motions-are-grouped`
- **Layers:** unit
- **WHEN** the screen's offer holds loop motions and one-way motions
- **THEN** the loop's stand under *loop* and the others under *one-way*
- **AND** `j` and `k` walk from one group into the other

#### Scenario: each motion keeps its own edit
- **Key:** `ui:make-video:each-motion-keeps-its-edit`
- **Layers:** unit
- **WHEN** a motion's prompt is edited, another motion is chosen, then the first again
- **THEN** the first shows the edit and the other its composed prompt

#### Scenario: the composed prompt comes back
- **Key:** `ui:make-video:the-composed-prompt-comes-back`
- **Layers:** unit
- **WHEN** *Use the composed prompt* is chosen on an edited motion
- **THEN** its prompt reads as composed, and is no edit

#### Scenario: the seconds step within the bounds
- **Key:** `ui:make-video:the-seconds-step-within-the-bounds`
- **Layers:** unit
- **WHEN** `=` is pressed at the offer's most, then `-` at its least
- **THEN** the seconds stay at the most, then at the least, and each press between moves them by one

#### Scenario: a loop motion caps the seconds
- **Key:** `ui:make-video:a-loop-motion-caps-the-seconds`
- **Layers:** unit
- **WHEN** a one-way motion is chosen at 10 s, then a loop motion
- **THEN** the seconds read a loop's most, and `=` does not raise them

#### Scenario: the shape line follows the seconds
- **Key:** `ui:make-video:the-shape-line-follows-the-seconds`
- **Layers:** unit
- **WHEN** the seconds read 10 on a 416×608 offer at 32 fps
- **THEN** the line reads `416×608 · 32 fps · 320 frames · 10 s`

#### Scenario: Queue sends what the screen shows
- **Key:** `ui:make-video:queue-sends-what-shows`
- **Layers:** unit
- **WHEN** *Queue* is chosen on a bake's screen with an edited prompt
- **THEN** the request holds the motion, that prompt, the edited mark, the seed, the seconds and the bake's number

#### Scenario: leaving with an edit asks
- **Key:** `ui:make-video:leaving-with-an-edit-asks`
- **Layers:** unit
- **WHEN** the screen is left while a prompt is edited
- **THEN** it asks, *Stay* holding the screen and *Leave* leaving it
- **AND** with no edit held it is left at once

### Requirement: The app queues and takes back a video through the CLI's child

The system SHALL serve an image's offer, which is each motion's composed prompt and recipe, the size, the frame rate,
the default seconds with their least, most and a loop's most, and a fresh seed, writing nothing. It SHALL queue a video
by running `isekai video` with the seconds sent and take one back by running `isekai discard`, each as a child of the
server, answering the verb's refusal in its own words. It SHALL take back only a queued video with no paid clip waiting,
and only while its number holds the image, prompt and seed the view showed: a freed number goes to the next video.

The CLI is the one path
([D4](../../../docs/decisions.md#d4--the-ui-runs-stages-only-as-the-clis-children)), so a video queued from the page is
the video the terminal queues, with the same refusals. A queued video costs nothing to take back, so it takes no
question; a paid clip is money, so it goes only after one.

#### Scenario: the offer is served
- **Key:** `ui:video:the-offer-is-served`
- **Layers:** unit
- **WHEN** the offer is asked for a render and for a baked edit
- **THEN** each answers its motions' prompts and recipes, size, frame rate, seconds with their bounds and a seed
- **AND** no file is written

#### Scenario: Queue runs the verb
- **Key:** `ui:video:queue-runs-the-verb`
- **Layers:** unit
- **WHEN** a video is queued through the app
- **THEN** `isekai video` writes the record holding what was sent, seconds included, and the answer names its number

#### Scenario: a refusal is the verb's
- **Key:** `ui:video:a-refusal-is-the-verbs`
- **Layers:** unit
- **WHEN** the same image, prompt and seed are queued again, or seconds the verb refuses are sent
- **THEN** the request is refused in the verb's words, and no second record is written

#### Scenario: Take back deletes a queued video
- **Key:** `ui:video:take-back-deletes-a-queued-video`
- **Layers:** unit
- **WHEN** a queued video is taken back
- **THEN** its record is gone, and its render stays

#### Scenario: Take back refuses a made or paid video
- **Key:** `ui:video:take-back-refuses-a-made-or-paid-video`
- **Layers:** unit
- **WHEN** a made video, a failed one, and a queued one with a raw clip are taken back
- **THEN** each is refused, naming what to run instead, and every file stays

### Requirement: A render's large view lists its videos, and a queued video has a view of its own

The system SHALL show in a render's chain each video of its seed by its number, one level in from the image it was made
from, with its motion and state, and SHALL show the chain when the render has a bake or a video. Each video's row but a
damaged one SHALL open its view at `…/<seed>/video/<n>`, showing the still, motion, prompt, marked where it was edited,
seed, size, state and time, and none of the render's writes; a queued one's SHALL offer *Take back*. A video whose
record cannot be read SHALL be listed damaged, naming its file, and open no view. On the large view `j` and `k` SHALL
walk the chain's rows that have a view, held at its ends.

A video is made from one image, so it is listed under it, and its own view is where it is watched, queued again or
deleted.

#### Scenario: the render's detail lists its videos
- **Key:** `ui:videos:the-detail-lists-the-videos`
- **Layers:** unit
- **WHEN** a render has a video of its own and one of its bake's
- **THEN** its detail lists each by number with its state, motion and the bake's number or none

#### Scenario: a damaged record marks its row
- **Key:** `ui:videos:a-damaged-record-marks-its-row`
- **Layers:** unit
- **WHEN** one video's record is not valid JSON
- **THEN** it is listed damaged, naming its file, and the other videos are listed whole

#### Scenario: the chain nests each video under its image
- **Key:** `ui:videos:the-chain-nests-each-video`
- **Layers:** unit
- **WHEN** a render holds a video of its own, a bake and a video of that bake
- **THEN** the render's video stands one level in from the render, and the bake's one level in from the bake

#### Scenario: j and k walk the chain's views
- **Key:** `ui:videos:j-and-k-walk-the-views`
- **Layers:** unit
- **WHEN** `j` and `k` are pressed on a chain holding a baked bake, a queued bake, a queued video, a made one and a
  damaged one
- **THEN** they step through the render, the baked bake and each video but the damaged one, held at the ends

#### Scenario: a video's view offers no writes
- **Key:** `ui:videos:a-videos-view-offers-no-writes`
- **Layers:** unit
- **WHEN** the large view is opened on a video's address
- **THEN** it offers no *Draft from this*, *Place a tattoo* or delete of the render
- **AND** *Compare with…* is offered on a made video alone

#### Scenario: a queued video's view shows its record
- **Key:** `ui:videos:a-queued-video-shows-its-record`
- **Layers:** unit
- **WHEN** a queued video is read
- **THEN** its motion, prompt, seed, size, source and state are answered

### Requirement: The Hub and the cell modal say how many videos a render has

The system SHALL mark a render's tile on the Hub and in the cell modal with the number of videos of its seed, and
SHALL mark none for a render with no video.

A video is kept with its render, so the grid says where videos are without opening each image.

#### Scenario: a render carries its count
- **Key:** `ui:videos:a-render-carries-its-count`
- **Layers:** unit
- **WHEN** a group holds two videos of seed 7 and none of seed 9
- **THEN** the hub carries 2 for seed 7 and 0 for seed 9

#### Scenario: the badge reads the count
- **Key:** `ui:videos:the-badge-reads-the-count`
- **Layers:** unit
- **WHEN** the counts 0, 1 and 2 are drawn
- **THEN** they read nothing, `1 video` and `2 videos`

### Requirement: A made video's clip is served, whole and by byte range

The system SHALL serve a made video's clip at `…/<seed>/videos/<n>/clip` as `video/mp4`, answering a byte range with
that range alone, and SHALL ask the browser to check the clip again before it reuses it. It SHALL refuse the clip of a
video that is not made, and of one whose clip is gone.

A browser seeks and loops a clip by ranges, and Safari plays nothing without them. A freed number goes to the next
video, so a copy kept at its address could be another video's clip.

#### Scenario: the clip is served whole and by range
- **Key:** `ui:video:the-clip-is-served-by-range`
- **Layers:** unit
- **WHEN** a made video's clip is asked for whole, then by a byte range
- **THEN** the whole clip answers as `video/mp4`, and the range answers its bytes alone
- **AND** each answer asks the browser to check again

#### Scenario: a video with no clip to play is refused
- **Key:** `ui:video:a-clip-of-no-made-video-is-refused`
- **Layers:** unit
- **WHEN** the clip of a queued video, of a failed one and of a made one whose clip is gone is asked for
- **THEN** each is refused, saying why

### Requirement: A made video's view plays it

The system SHALL show on a made video's view a player of its clip in place of the still it was made from, the still
standing as its poster, muted, looped and playing as the view opens, with a chip on it reading `playing` or `paused`.
`space`, the chip and a click on the player SHALL pause it and play it again, a focused button or link keeping
`space`. Under the browser's *reduce motion* the view SHALL open paused on the still.

A video is judged by watching it, and its loop by watching it come round. Motion a person asked their system to reduce
starts only when they ask for it.

#### Scenario: a made video plays as its view opens
- **Key:** `ui:videos:a-made-video-plays`
- **Layers:** e2e
- **WHEN** a made video's view is opened
- **THEN** a player holds its clip as source and the still as poster, muted and looped
- **AND** the chip reads `playing`

#### Scenario: space pauses and plays
- **Key:** `ui:videos:space-pauses-and-plays`
- **Layers:** e2e
- **WHEN** `space` is pressed on a made video's view, then again
- **THEN** the chip reads `paused`, then `playing`

#### Scenario: reduced motion opens paused
- **Key:** `ui:videos:reduced-motion-opens-paused`
- **Layers:** e2e
- **WHEN** a made video's view is opened under the browser's *reduce motion*
- **THEN** the player does not start by itself, and the chip reads `paused`

### Requirement: A made video whose clip is gone reads missing

The system SHALL list and show as `missing` a video recorded made whose clip is gone, its view showing the still, no
player, and the command that deletes it. The record SHALL stay as it is.

The record still says made, so without the word a row would offer a clip that cannot play.

#### Scenario: a gone clip reads missing
- **Key:** `ui:videos:a-gone-clip-reads-missing`
- **Layers:** unit
- **WHEN** a made video's clip is deleted by hand, then its render and the video are read
- **THEN** its row and its view read `missing`, the view naming the `discard` that deletes it
- **AND** its record is unchanged

### Requirement: A made, failed or missing video is deleted from its view after asking

The system SHALL offer *Delete* on the view of a made, failed or missing video, on `⇧⌫`, opening *Delete this video?*
over the video's number and motion, *No* first and focused. *Yes* SHALL delete the video by `isekai discard` and open
the large view of the image it was made from, and the verb's refusal SHALL stand in the dialog. It SHALL delete only
while the video's number holds the image, prompt and seed the view showed, and never a queued video, which *Take back*
takes.

A made clip was paid for, so it goes only after a question. The CLI's `discard` keeps its own refusals beside a
running session.

#### Scenario: Delete is offered on a finished video
- **Key:** `ui:delete-video:offered-on-a-finished-video`
- **Layers:** unit
- **WHEN** the views of a queued, a made, a failed and a missing video are opened
- **THEN** each but the queued one offers *Delete*

#### Scenario: the dialog names the video
- **Key:** `ui:delete-video:the-dialog-names-the-video`
- **Layers:** unit
- **WHEN** `⇧⌫` is pressed on the view of video 2, of the motion breathing
- **THEN** *Delete this video?* names `video 2 · breathing`

#### Scenario: Yes discards the video
- **Key:** `ui:delete-video:yes-discards-the-video`
- **Layers:** unit
- **WHEN** a made video is deleted from its view
- **THEN** its record and clip are gone, and its render stays

#### Scenario: a queued or changed video is refused
- **Key:** `ui:delete-video:a-queued-or-changed-video-is-refused`
- **Layers:** unit
- **WHEN** a queued video is deleted, and one whose number now holds another video than the view showed
- **THEN** each is refused, and every file stays

### Requirement: A failed video's view says why and queues it again

The system SHALL show on a failed video's view its reason and *Queue again*, which SHALL queue it again by
`isekai video --again` under its number, prompt and seed, and SHALL then show it queued, a refusal standing on the view.
It SHALL queue it again only while its number holds the image, prompt and seed the view showed.

Queueing is free, so it takes no question.

#### Scenario: Queue again queues the failed video
- **Key:** `ui:videos:queue-again-queues-the-video`
- **Layers:** unit
- **WHEN** a failed video is queued again from its view
- **THEN** its record reads queued under its number, prompt and seed, its reason gone

#### Scenario: Queue again is refused for another video
- **Key:** `ui:videos:queue-again-is-refused`
- **Layers:** unit
- **WHEN** a video that is not failed is queued again, and one whose number now holds another video
- **THEN** each is refused, and every record is unchanged

#### Scenario: Queue again is on a failed video's view alone
- **Key:** `ui:videos:queue-again-is-offered-on-a-failed-video`
- **Layers:** unit
- **WHEN** the views of a queued, a made, a failed and a missing video are opened
- **THEN** only the failed one offers *Queue again*

### Requirement: Make another opens the make-a-video screen filled from a video

The system SHALL offer *Make another*, on `⇧V`, on the view of a made, failed or missing video, opening the
make-a-video screen of the image it was made from with its motion chosen and a fresh seed. Where the video's prompt was
edited, or its motion is not offered, its prompt SHALL stand as the chosen motion's edit; else the composed prompt
SHALL show. *Back* and `Esc` there SHALL return to the video's view.

A video that is nearly right is remade by changing one thing, so the screen opens holding what made it.

#### Scenario: the screen is filled from the video
- **Key:** `ui:make-video:make-another-is-filled-from-the-video`
- **Layers:** unit
- **WHEN** *Make another* is chosen on a video whose prompt was edited
- **THEN** its motion is chosen, its prompt shows as that motion's edit, and the seed is the offer's

#### Scenario: an unedited video shows the composed prompt
- **Key:** `ui:make-video:an-unedited-video-shows-the-composed-prompt`
- **Layers:** unit
- **WHEN** *Make another* is chosen on a video whose prompt was not edited
- **THEN** its motion is chosen with the composed prompt, and nothing reads as edited

#### Scenario: Back returns to the video
- **Key:** `ui:make-video:make-another-goes-back-to-the-video`
- **Layers:** unit
- **WHEN** `Esc` is pressed on a screen opened by *Make another*
- **THEN** the video's view opens

### Requirement: Compare sets a video beside an image or a video, played together

The system SHALL hold in Compare's pick, after each image, a tile per video of its seed that has a clip, captioned
`v<n> · video <k>`, and SHALL offer `⇧C` on a made video's view too, that video marked and the focus on the video of its
seed before it, else its image. A video SHALL be named with its number, in the pick's head as over its side, and its
side SHALL play its clip, muted. Two videos
SHALL start once both can play and start again together once both have ended, and one beside an image SHALL loop.
`space` SHALL pause every video, or play them all when none plays, and under *reduce motion* they SHALL stand paused.
A video whose clip fails to load SHALL be left out, the other playing as if alone in the pair.
`h` `l` on a large view SHALL still step through images alone.

Every video is the same length, so two started together stay together.

#### Scenario: the pick holds each made video
- **Key:** `ui:compare:the-pick-holds-each-made-video`
- **Layers:** unit
- **WHEN** an image's seed has a made video, a queued one and a made one whose clip is gone
- **THEN** the pick holds the made video's tile after the image, and no other video's

#### Scenario: a video's pick starts on the video before it
- **Key:** `ui:compare:a-videos-pick-starts-on-the-video-before-it`
- **Layers:** unit
- **WHEN** `⇧C` is pressed on the view of a seed's second made video, then on its first's
- **THEN** the focus opens on the first video, then on the image

#### Scenario: a video is served as a side
- **Key:** `ui:compare:a-video-is-served-as-a-side`
- **Layers:** unit
- **WHEN** an image is compared with its own video, and a video with itself and with a queued one
- **THEN** the first pair is served, the video's side naming its number
- **AND** the others are refused

#### Scenario: two videos start and loop together
- **Key:** `ui:compare:two-videos-start-and-loop-together`
- **Layers:** unit
- **WHEN** both videos of a pair can play, and later one ends before the other
- **THEN** both start at once, and both start again only once both have ended

#### Scenario: space pauses both
- **Key:** `ui:compare:space-pauses-both`
- **Layers:** unit
- **WHEN** `space` is pressed with two videos playing, then again
- **THEN** both pause, then both play

#### Scenario: back opens the view compare started from
- **Key:** `ui:compare:back-opens-the-view-it-started-from`
- **Layers:** unit
- **WHEN** `Esc` is pressed on a compare started from a video's view
- **THEN** that video's view opens

### Requirement: The app runs a video session as the CLI's child

The system SHALL run a confirmed video session in a video slot of its own, beside the Prepare and the render: it SHALL
open the video project's volume with gpunit in `video/`, run `isekai render --videos --limit … --session …
--progress json` over the chosen collections with a `--without` per video taken out, and close the volume unless kept,
opening none when every video is already on disk. Stop SHALL interrupt the child, a stopping server SHALL wait for it
as for a render and name the video volume's `volume down` when its window is not closed, and each line the child
reports SHALL move its video. While it runs, a delete of a render with videos, an approval's cancel and a
video's take-back, discard and queue-again in its collections SHALL be refused.

The app runs stages only as the CLI's children, so a session from a page does what the terminal does. A video pod and
a render pod are separate, so neither job waits for the other, and a clip already paid for costs no volume.

#### Scenario: the volume opens around the session
- **Key:** `ui:video-job:the-volume-opens-around-the-session`
- **Layers:** unit
- **WHEN** a video session with one video taken out runs to its end
- **THEN** the video volume is opened, the child runs `render --videos` with that `--without`, and the volume is closed
- **AND** with the volume kept it is not closed

#### Scenario: free work opens no volume
- **Key:** `ui:video-job:free-work-opens-no-volume`
- **Layers:** unit
- **WHEN** a video session holds only videos whose clips are already on disk
- **THEN** the child runs and gpunit is asked for no volume

#### Scenario: a line moves its video
- **Key:** `ui:video-job:a-line-moves-its-video`
- **Layers:** unit
- **WHEN** the child reports one video made and the next left unmade
- **THEN** the slot's first video reads made
- **AND** its second reads failed, with the child's message

#### Scenario: a running job holds its collections
- **Key:** `ui:video-job:a-running-job-holds-its-collections`
- **Layers:** unit
- **WHEN** a delete of a render with a video is asked in a collection of a video job whose volume is still coming up
- **THEN** it is refused, a video session named

#### Scenario: a video session runs beside a render
- **Key:** `ui:video-job:a-video-session-runs-beside-a-render`
- **Layers:** unit
- **WHEN** a video session is confirmed while a render runs
- **THEN** each runs in its own slot
- **AND** a second video session is refused

#### Scenario: Stop ends the session and closes the volume
- **Key:** `ui:video-job:stop-closes-the-volume`
- **Layers:** unit
- **WHEN** Stop is asked of a running video session
- **THEN** its child is interrupted and the video volume is closed

#### Scenario: a stopping server names the video volume
- **Key:** `ui:video-job:a-stopping-server-names-the-video-volume`
- **Layers:** unit
- **WHEN** the server stops mid video session and the video volume does not close
- **THEN** the terminal names the video project's `volume down` command

### Requirement: A video session is quoted and confirmed in a dialog

The system SHALL open, on `⇧V` on a hub with videos queued, a dialog over the Hub, holding no URL, of every collection
with queued videos in the Library's order, each ticked, with a tile per video captioned by its source's name and
motion; `×` or `⌫` SHALL take a video out of this session alone, and each untick or take-out SHALL quote again. The
quote SHALL be free and made by the verb's own checks, estimate, limit and price, and the button SHALL be disabled,
its reason beside it, while a video session runs, no key stands, a video is refused, the limit would pass the ceiling,
nothing is ticked or a video session of any process holds a named collection. Its `Mod+↵` SHALL confirm, refused when
the limit grew or the count of videos changed. A session whose every clip is on disk SHALL be quoted at no cost, and
the dialog SHALL say nothing is rented. A refusal of the whole quote SHALL keep the hub's counts of queued videos, as
its reason.

The price is agreed where it is read. One function prices the dialog and the session, so they cannot disagree, and a
video taken out stays queued for a later session.

#### Scenario: the quote is the verb's
- **Key:** `ui:video-quote:the-quote-is-the-verbs`
- **Layers:** unit
- **WHEN** videos queued in two collections are quoted
- **THEN** each is listed with its source and motion
- **AND** the limit and the price are those `render --videos` prints over the same roots

#### Scenario: a video taken out is not quoted
- **Key:** `ui:video-quote:a-video-taken-out-is-not-quoted`
- **Layers:** unit
- **WHEN** a quote names one queued video in `without`
- **THEN** it is left out of the videos and the estimate
- **AND** its record stays `queued`

#### Scenario: a refused video disables the button
- **Key:** `ui:video-quote:a-refused-video-disables`
- **Layers:** unit
- **WHEN** a queued video's source is gone
- **THEN** the quote is disabled with the CLI's refusal
- **AND** taking that video out lifts it

#### Scenario: a changed quote is refused
- **Key:** `ui:video-quote:a-changed-quote-is-refused`
- **Layers:** unit
- **WHEN** a confirmation names a shorter limit or another count than a fresh quote
- **THEN** it is refused and no job starts

#### Scenario: the dialog opens over queued videos
- **Key:** `ui:video-quote:the-dialog-opens-over-queued-videos`
- **Layers:** unit
- **WHEN** `⇧V` is pressed on a hub with no video queued in any collection, then with one queued
- **THEN** the first press opens nothing and the second opens the dialog

#### Scenario: the dialog confirms what it shows
- **Key:** `ui:video-quote:the-dialog-confirms-what-it-shows`
- **Layers:** unit
- **WHEN** `Mod+↵` is pressed in the dialog after a video is taken out and the volume kept
- **THEN** the confirmation carries the shown limit and count, the ticks, that video and the volume choice

#### Scenario: an emptied row reads all removed
- **Key:** `ui:video-quote:an-emptied-row-reads-all-removed`
- **Layers:** unit
- **WHEN** every video of a collection's row is taken out
- **THEN** the row reads `all removed` and cannot be ticked

### Requirement: A video session opens in the drawer

The system SHALL draw the video slot's session in the session drawer: its time against its limit, the videos made of
those asked, the steps volume up, pod boot, models, videos, teardown and volume down, and a grid per collection with a
tile per video in the order made, waiting, running, made or failed with the CLI's words. A tile of a chain SHALL read
`running 2/2` while the child reports its second of two segments, and a tile of one pass SHALL name none. `h` `l` SHALL
move among tiles, `j` `k` among collections and `↵` open a made video's player, and confirming a session SHALL open it.
It SHALL offer Stop while it runs; ended, it SHALL say when and how many of how many, after a stop mark the rest queued
again, and say `Nothing is billing.` only when teardown and volume down are confirmed and no pod or volume is recorded.
When a render and a video session both run, `⇧G` and `⇧V` SHALL switch between them.

The slot holds what is still to come, which no record does, and it keeps the ended session until another video session
starts or the server stops. A chain runs for minutes a segment, so its tile says how far it has come.

#### Scenario: the steps and tiles follow the job
- **Key:** `ui:video-drawer:the-steps-and-tiles-follow-the-job`
- **Layers:** unit
- **WHEN** the pod is ready, the models are landed and one of two videos is made
- **THEN** the videos step runs, the first tile reads made and the second running

#### Scenario: a chain's tile names its segment
- **Key:** `ui:video-drawer:a-chains-tile-names-its-segment`
- **Layers:** unit
- **WHEN** the child reports the second of two segments of the running video, and then of a video of one pass
- **THEN** the first tile reads `running 2/2`, and the other reads `running`

#### Scenario: a failed video shows the CLI's words
- **Key:** `ui:video-drawer:a-failed-video-shows-the-cli-words`
- **Layers:** unit
- **WHEN** a video is reported unmade with a message
- **THEN** its tile reads failed and the message stands under the grids

#### Scenario: a stop queues the rest again
- **Key:** `ui:video-drawer:a-stop-queues-the-rest-again`
- **Layers:** unit
- **WHEN** a session is stopped with one of two videos made
- **THEN** the other reads `queued again`
- **AND** the foot says it stopped with 1 of 2 made

#### Scenario: nothing billing needs known absence
- **Key:** `ui:video-drawer:nothing-is-billing-needs-known-absence`
- **Layers:** unit
- **WHEN** a session ends done, first with its volume kept, then with it closed and nothing recorded
- **THEN** `Nothing is billing.` is said only the second time

#### Scenario: a made video plays
- **Key:** `ui:video-drawer:a-made-video-plays`
- **Layers:** unit
- **WHEN** `↵` is pressed on a made tile, then `Esc`
- **THEN** the video's player opens over the drawer and then closes, the drawer staying

#### Scenario: both sessions switch
- **Key:** `ui:video-drawer:both-sessions-switch`
- **Layers:** unit
- **WHEN** a render and a video session run and `⇧V`, then `⇧G`, are pressed in the drawer
- **THEN** it shows the video session, then the render

#### Scenario: the drawer opens on the session shown last
- **Key:** `ui:video-drawer:the-drawer-opens-on-the-last-shown`
- **Layers:** unit
- **WHEN** `⌃;` opens the drawer after it showed one kind of session, and before it showed any
- **THEN** it opens on that kind, and else on the session started last

### Requirement: The shell shows both sessions

The system SHALL, while a video session runs, give the app bar a video clock beside the render's, opening the drawer on
it, have the job strip read the video job's number of videos, its time against its limit and `models` while they land,
and hold on the hub's bar a video group after the render's: the queued videos with *Make videos*, or the running
session's totals. *Make videos* SHALL take the accent only when the bar's *Render* does not.

A running session bills by the minute wherever the operator is, so every screen says so, and one screen keeps one
accent.

```
● render 06:41   ● video 12:05                          app bar
job · video   video 2 of 2 · 14:10 of ≤28:30            job strip
2 images ready to render   Render ⇧G │ 2 videos queued  Make videos ⇧V     hub bar
```

#### Scenario: each running session has a clock
- **Key:** `ui:video-shell:each-running-session-has-a-clock`
- **Layers:** unit
- **WHEN** a render and a video session run
- **THEN** the app bar holds a clock for each

#### Scenario: the job strip reads the video job
- **Key:** `ui:video-shell:the-strip-reads-the-video-job`
- **Layers:** unit
- **WHEN** a video session lands its models, makes its second video and ends
- **THEN** the strip reads `video 0 of 2 · models`, then `video 2 of 2`, each with its time against the limit
- **AND** idle it reads the video job's outcome

#### Scenario: the hub's bar holds a video group
- **Key:** `ui:video-shell:the-bar-holds-a-video-group`
- **Layers:** unit
- **WHEN** videos are queued with no image short, then with images ready to render
- **THEN** *Make videos* carries the accent the first time and not the second

### Requirement: Review offers the flow's models and saves the pick with the draft

The system SHALL answer a review input with the models its flow offers, each as an id and a label in the manifest's
order, and with the model its draft or approval holds, or null where it holds none. A draft update SHALL take the
model as an optional key, SHALL leave the draft's model as it was where the update names none, and SHALL refuse an
id the flow does not offer, naming the ids it offers and leaving the draft as it was. The token budget the input and
the update answer SHALL count the prompt of the model the draft holds, or of the flow's first where the flow does
not offer it. Review SHALL show the models in ④ as a select of labels, the draft's model chosen or, where it holds
none, the flow's first; SHALL save a pick with the draft in the one update, outside the undo history; and SHALL show
a flow that offers one model, an approved sheet and a model the flow no longer offers as text, never as a select.

```
GET review input ─▶ models [{id, label}…], model | null
PUT draft        ─▶ fields, renders, model?     refused: an id the flow lacks
④ renders block  ─▶ model   [ MoriiMee Gothic Niji ▾ ]   images [−] 1 [+] …
```

A pick is what the operator approves, as the count and the seeds are, so it travels with them. A sheet that holds no
model renders the flow's first choice, and the select says so by showing it. A model the flow no longer offers is shown
by its id, since a label would be a guess.

#### Scenario: an input carries the flow's models
- **Key:** `ui:model-pick:an-input-carries-the-flows-models`
- **Layers:** unit
- **WHEN** the review input of a flow that offers two models is read
- **THEN** its `models` hold each id and label in the manifest's order
- **AND** its `model` is null while the draft holds none, and the draft's id once it does

#### Scenario: an update saves the model
- **Key:** `ui:model-pick:an-update-saves-the-model`
- **Layers:** unit
- **WHEN** a draft update names a model the flow offers
- **THEN** the draft holds that id
- **AND** an update naming none leaves it as it was

#### Scenario: an update naming a model the flow does not offer is refused
- **Key:** `ui:model-pick:an-unoffered-model-is-refused`
- **Layers:** unit
- **WHEN** a draft update names an id the flow does not offer
- **THEN** it is refused naming that id and the ids the flow offers
- **AND** the draft on disk is unchanged

#### Scenario: the budget counts the chosen model's words
- **Key:** `ui:model-pick:the-budget-counts-the-chosen-models-words`
- **Layers:** unit
- **WHEN** a draft update names a model whose trailer is longer than the flow's first
- **THEN** the budget the update answers is the first model's budget and the trailer's added tokens
- **AND** an update naming none counts over the model the draft already holds

#### Scenario: an input holding an unoffered model still opens
- **Key:** `ui:model-pick:an-input-holding-an-unoffered-model-still-opens`
- **Layers:** unit
- **WHEN** the review input of a draft whose file holds an id the flow does not offer is read
- **THEN** it is answered, its `model` that id
- **AND** its budget counts the flow's first model

#### Scenario: an update over an unoffered model counts the flow's first
- **Key:** `ui:model-pick:an-update-over-an-unoffered-model-counts-the-first`
- **Layers:** unit
- **WHEN** a draft update names no model and its draft's file holds an id the flow does not offer
- **THEN** it is accepted, and its budget counts the flow's first model

#### Scenario: the select lists the models by label
- **Key:** `ui:model-pick:the-select-lists-the-models-by-label`
- **Layers:** unit
- **WHEN** ④ is drawn for a draft of a flow that offers two models
- **THEN** it holds a select whose options are the labels in the manifest's order
- **AND** the model the draft holds is selected, the first where it holds none

#### Scenario: one model, an approval or an unoffered model is text
- **Key:** `ui:model-pick:one-model-an-approval-or-an-unoffered-model-is-text`
- **Layers:** unit
- **WHEN** ④ is drawn for a flow that offers one model, for an approved sheet, or for a draft holding an id the flow
  lacks
- **THEN** it holds no select
- **AND** it shows the model's label, or the id where the flow lacks it

#### Scenario: a pick is saved with the draft
- **Key:** `ui:model-pick:a-pick-is-saved-with-the-draft`
- **Layers:** unit
- **WHEN** the operator picks a model on Review
- **THEN** the draft update the page sends names it beside the fields and the renders
- **AND** a draft whose model was never picked sends none

### Requirement: A render's large view names the model it was made with

The system SHALL answer a render's detail with the id of the model its record names and with the label the flow now
gives that id, each null where there is none, and the large view's side panel SHALL carry a line naming the model:
the label, the id where the flow no longer offers it, and no line where the record names none. A record it cannot
read SHALL leave the line out and fail nothing else.

A render made before models were recorded names none, and a guess would be a claim. The id is what ran; the label is
the flow's present words for it.

```
render record: model "sinozick"   flow offers it ─▶ "Sinozick"
                                  flow lacks it  ─▶ "sinozick"
                                  record has none ─▶ no line
```

#### Scenario: the detail names the model and its label
- **Key:** `ui:model-pick:a-detail-names-the-model-and-its-label`
- **Layers:** unit
- **WHEN** the detail of a render whose record names a model the flow offers is read
- **THEN** its `model` is the id and its `model_label` is the flow's label for it

#### Scenario: a model the flow no longer offers has no label
- **Key:** `ui:model-pick:a-model-the-flow-no-longer-offers-has-no-label`
- **Layers:** unit
- **WHEN** the detail of a render whose record names an id the flow lacks is read
- **THEN** its `model` is the id and its `model_label` is null

#### Scenario: a render with no model record names none
- **Key:** `ui:model-pick:a-render-with-no-model-names-none`
- **Layers:** unit
- **WHEN** the detail of a render whose record holds no `model`, or cannot be read, is read
- **THEN** its `model` and its `model_label` are null
- **AND** the rest of the detail is answered as it was

#### Scenario: the side panel's line is the label, the id or none
- **Key:** `ui:model-pick:the-side-panels-line-is-the-label-the-id-or-none`
- **Layers:** unit
- **WHEN** the line is made for a detail with a label, for one with an id and no label, and for one with neither
- **THEN** the line reads the label, the id, and nothing

### Requirement: Render is disabled for a queue naming a Civitai file when the surface holds no Civitai key

The system SHALL disable Render, naming the file and the key, when a collection's queued renders include one whose
choice names a Civitai file and the surface's environment holds no key for Civitai, and SHALL count the time to land
such files in the boot seconds the dialog quotes, so that its parts add up to its estimate.

The session refuses the same queue before it rents, and the app refuses first because its Render opens the window's
volume before its child asks ([D36](../../../docs/decisions.md#d36--a-render-session-is-isekai-render)). The key is read
from `.env` at each quote, so adding it needs no restart.

#### Scenario: without a Civitai key Render is disabled for such a queue
- **Key:** `ui:render-civitai:without-a-key-render-is-disabled`
- **Layers:** unit
- **WHEN** the quote holds a render whose choice names a Civitai file and the environment holds no Civitai key
- **THEN** Render is disabled, naming the file and the key

#### Scenario: the quote's boot holds the landing
- **Key:** `ui:render-civitai:the-quote-boot-holds-the-landing`
- **Layers:** unit
- **WHEN** the quote holds a render whose choice names a Civitai file, and the environment holds the key
- **THEN** the quoted boot seconds are the configured boot plus the configured time to land the files
- **AND** the estimate is the sum of the boot, the images and the teardown
