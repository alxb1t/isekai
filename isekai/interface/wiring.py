"""How the verbs reach the outside world, and the one refusal that bounds where.

The composition root, split out of `__main__.py` because it has a second consumer
that never sees an argv: the suite builds a `Wiring` directly, with no parser at
all, in three test modules. A parser is one way to fill this
dataclass; it is not the only one, and the module that owns the parser is not the
right home for something composed without it.

`_check_run_root` travels with `wiring()`, its only caller. It is the guard that
keeps a run directory -- which holds a copy of the photograph by construction --
from sitting inside the working tree and outside the ignored data root.
`trackable` is that rule's decision, and the evaluator asks it of its record.

Stdlib only, and on `python -m isekai`'s import graph.
"""

import argparse
import dataclasses
import os
import random
import sys
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

from isekai.boundary import gpu, ollama
from isekai.boundary.comfy import ComfyClient, ComfyTransport
from isekai.boundary.pose import PoseFinder, open_pose
from isekai.boundary.provision import DigestMismatch
from isekai.boundary.sam2 import Segmenter, open_segmenter
from isekai.boundary.unpack import PLACEMENT_REMEDY
from isekai.boundary.wd14 import LocalTagger, open_session
from isekai.foundation.caption_config import CaptionConfig, load_caption_config
from isekai.foundation.flow import FLOWS_DIR
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import DATA_ROOT, REPOSITORY, RUNS_ROOT
from isekai.pipeline.caption import OllamaReader, Reader
from isekai.pipeline.proposing import Proposer
from isekai.pipeline.tagging import OllamaTagger, Tagger
from isekai.shared.field_map import FieldMap
from isekai.shared.field_map import load as load_field_map
from isekai.shared.vocabulary import (
    DEFAULT_MODELS_DIR,
    VOCABULARY_DEST,
    VOCABULARY_REMEDY,
    Vocabulary,
    undeclared,
)
from isekai.shared.vocabulary import load as read_vocabulary


@dataclass
class Wiring:
    """Everything the verbs reach the outside world through, in one place.

    A parameter is a seam only if something else is actually passed through it,
    and something is passed through every one of these: the reader takes its
    offline double, the transport takes the fake the existing suite
    already drives `pipeline.run` with, and the roots take a temporary directory.
    That is what makes the resume assertion -- run everything twice, and nothing
    moved and nothing was called -- provable without a GPU or a network.
    """

    # `reader` follows `client`'s precedent and may be absent. A front
    # end that only serves stage ③ reaches no hosted model at all, and fabricating
    # an `OllamaReader()` it never calls would be a lie in the code -- so the
    # verbs that do reach one say so at their own call site instead.
    #
    # **Resolvers rather than values**, which is the shape `vocabulary` already
    # has one line below and for its reason: a resolver constructs nothing until
    # a verb asks.
    reader: Callable[[], Reader] | None
    # The two tagging seams, and they are deliberately not one. `tagger` is the
    # local tagger this build pins, which no manifest key names; `hosted_tagger`
    # resolves on the model the reader runs, the one `config/caption.json` names.
    #
    # Both are `| None` on the dataclass for `reader`'s reason: a front end that
    # serves stage (3) alone reaches neither, and fabricating a tagger it never
    # calls would open a 467 MB file to be thrown away.
    tagger: Callable[[], LocalTagger] | None
    hosted_tagger: Callable[[], Tagger] | None
    client: ComfyTransport | None
    # A thunk, not a value. Only `sheet` and `approve` read the vocabulary, and
    # parsing the 308 KB tag list costs ~50 ms -- but the real cost is that an
    # eager read would make `python -m isekai show` impossible on a clone that has
    # not provisioned it. The doubles still inject one; they inject a lambda.
    vocabulary: Callable[[], Vocabulary]
    # Lazy for the same reason, and it **takes** the vocabulary rather than
    # finding its own: the table is only meaningful held against one, and every
    # caller already has the invocation's. A zero-argument thunk would re-verify
    # 308 KB against the manifest and re-parse 8,106 rows to answer a question
    # the caller's own vocabulary answers.
    field_map: Callable[[Vocabulary], FieldMap]
    runs_root: Path = RUNS_ROOT
    flows_dir: Path = FLOWS_DIR
    rng: random.Random = dataclasses.field(default_factory=random.Random)
    out: TextIO = sys.stdout
    err: TextIO = sys.stderr
    # The image the render session booted; `None` outside one, so a render
    # against an endpoint the operator named declares itself unpinned (D28).
    image: str | None = None
    # Whether the local model server answers, asked before a job starts; it
    # refuses as a call to it would.
    probe: Callable[[], None] = ollama.probe
    # What a render session rents through, and the window volume around it, so a
    # render child and the render job run on doubles under `ISEKAI_WIRING` (D41).
    # `video_volume` is the video project's, which the video job opens and closes.
    session: gpu.Seams = dataclasses.field(default_factory=gpu.Seams)
    volume: gpu.Volume = dataclasses.field(default_factory=gpu.Volume)
    video_volume: gpu.Volume = dataclasses.field(default_factory=gpu.video_volume)
    # The pose finder and the segmenter behind the proposed pairs, as a thunk: the
    # models open on the first ask. Absent for a front end that proposes nothing.
    proposer: Callable[[], Proposer] | None = None


# **What the seams resolve on is the model, not an implementation string.** There
# is one arm (D5): no second arm to fall into and no default to fall back on, so
# a table keyed on the arm a manifest named would be a dispatch mechanism with
# nothing to dispatch.
#
# A model `config/caption.json` names that this build cannot reach still refuses
# by name, and it refuses at the first call rather than here -- `ollama.py` is
# what checks that a host is running and an alias created, and nothing is
# constructed until a verb asks.


def reader_for(config: Callable[[], CaptionConfig] = load_caption_config) -> Reader:
    """Return the reader running the model `config/caption.json` names.

    Every photograph is read by one model, so the seam takes nothing.
    """
    return OllamaReader(model=config().model)


def hosted_tagger_for(
    config: Callable[[], CaptionConfig] = load_caption_config,
) -> Tagger:
    """Return the hosted tagger, on the same alias the reader runs.

    **One model answers both prompts**, which is exactly why `TAG_PROMPT` is not
    chat-framed: two calls to the same alias must not arrive framed differently.
    `config/caption.json` names that model once, for both.

    It is not optional: what can still go wrong is the alias not being created,
    and that is a refusal at the first call naming the one command that fixes it.
    """
    return OllamaTagger(model=config().model)


def tagger_for(open_session: Callable[[], LocalTagger] = open_session) -> LocalTagger:
    """Open the local tagger and read its label index.

    The manifest's `tagger` key decides *whether* a flow is tagged; nothing in
    the manifest says *which* model tags, because the local tagger is a file this
    build pins, it costs nothing, it reaches no network, and there is no tagged
    flow for which it would be wrong (D31).

    **Both digests are verified and 467 MB is opened here**, so nothing calls this
    until a verb asks -- and `cli.py` calls it once per invocation rather than
    once per photograph, which is the difference between 0.89 s and 0.89 s times
    the batch.

    A file whose bytes disagree with its pin is a refusal naming the file and the
    fetch, so the verb reports it and the hosted tagger still runs.
    """
    try:
        return open_session()
    except DigestMismatch as swapped:
        raise Refusal(
            f"{swapped}; delete that file, run `{VOCABULARY_REMEDY}`, then this "
            "command again"
        ) from swapped


class Proposers:
    """The pose finder and segmenter behind the proposed pairs, opened once and kept.

    Each verifies its files against the placement manifest before a session opens, and
    refuses naming the fetch when a file is absent. A refusal is not kept: the next
    ask opens again. The check and the opening share one lock, since the route runs in
    a thread each and two first asks must not open the models twice.
    """

    def __init__(
        self,
        *,
        open_pose: Callable[[], PoseFinder] = open_pose,
        open_segmenter: Callable[[], Segmenter] = open_segmenter,
    ) -> None:
        """Hold the two openers; nothing opens until the first ask."""
        self.open_pose = open_pose
        self.open_segmenter = open_segmenter
        self._lock = threading.Lock()
        self._proposer: Proposer | None = None

    def __call__(self) -> Proposer:
        """Return the proposer, opening the models on the first ask."""
        with self._lock:
            if self._proposer is None:
                self._proposer = Proposer(self.open_pose(), self.open_segmenter())
            return self._proposer


PROPOSERS = Proposers()


def proposer_for() -> Proposer:
    """Open the pose finder and the segmenter once, and keep them for the process."""
    return PROPOSERS()


def proposer_of(wired: Wiring) -> Proposer:
    """Return the wiring's proposer, opened on the first ask, or refuse its absence.

    A model whose bytes disagree with its pin is a refusal too, naming the file and both
    digests, so the page shows what to repair and not a bare server error.
    """
    if wired.proposer is None:
        raise Refusal(
            "this wiring has no proposer, so no pairs can be proposed; place the "
            "pairs by clicking"
        )
    try:
        return wired.proposer()
    except DigestMismatch as damaged:
        raise Refusal(
            f"a placement model does not match its pinned digest ({damaged}); "
            "remove that file from the models directory, then run "
            f"`{PLACEMENT_REMEDY}` from the repository root to fetch and verify it "
            "again"
        ) from damaged


# `REPOSITORY` is imported rather than re-derived, so the two halves of the check
# below cannot drift apart. The anchor is deliberate -- `python -m isekai` may be
# run from anywhere, and a CWD-relative answer would make the same run root legal
# or illegal depending on where the operator happened to be standing.


def _identity(path: Path) -> tuple[int, int] | None:
    """Return what the filesystem calls this directory, or `None` if it has none.

    A directory that does not exist has no identity. That is the only reason this
    returns an option rather than a pair.
    """
    try:
        info = path.stat()
    except OSError:
        return None
    return (info.st_dev, info.st_ino)


def _is_within(resolved: Path, ancestor: Path) -> bool:
    """Decide whether `resolved` is that directory, or sits inside it.

    Decided by identity rather than by the text of the two paths. `Path.resolve()`
    follows symlinks and drops `..` segments, but it does **not** fold case -- so
    on a case-insensitive filesystem a differently-cased spelling of a directory
    inside the working tree resolves to a path that *compares* as a different path
    and *is* the same directory. A prefix test would accept it, which is the exact
    outcome the rule exists to refuse, reached by a typing mistake rather than by
    an adversary. `os.path.normcase` does not close this: it is a no-op on
    darwin.

    An ancestor that does not exist yet has no identity to compare against, so the
    textual test stands in for it. That is not a weakening of the rule: where a
    directory has never been created there is no second name for the filesystem to
    open as it.
    """
    target = _identity(ancestor)
    if target is None:
        return resolved.is_relative_to(ancestor)
    return any(
        _identity(candidate) == target for candidate in (resolved, *resolved.parents)
    )


def trackable(
    directory: Path, *, repository: Path = REPOSITORY, data_root: Path = DATA_ROOT
) -> bool:
    """Decide whether `directory` is inside the working tree and outside the data root.

    There, what is written is one `git add` from being published (D18).
    """
    resolved = directory.resolve()
    return _is_within(resolved, repository) and not _is_within(resolved, data_root)


def _check_run_root(runs: Path) -> None:
    """Refuse a run root inside the working tree that is not under `DATA_ROOT`.

    The rule bounds the working tree, not the filesystem. A run directory holds a
    copy of the photograph by construction, so inside the tree and outside the
    ignored root those photographs are trackable and one `git add` from being
    published; outside the repository they are not, whatever path they sit at
    (D18).
    """
    resolved = runs.resolve()
    if trackable(resolved):
        raise Refusal(
            f"--runs {resolved} is inside this repository and outside "
            f"{DATA_ROOT}, the ignored data root; a run holds a copy of "
            "the photograph, so that directory would be trackable and one `git "
            "add` from being published -- point it under .data/ or at a path "
            "outside the repository entirely"
        )


def load_vocabulary(
    models_dir: Path = DEFAULT_MODELS_DIR, *, manifest: Path | None = None
) -> Vocabulary:
    """Return the provisioned vocabulary, its bytes verified against the manifest.

    `manifest` is the manifest's path; `None` reads the tracked one.

    The digest check is the reason the pin is worth anything: the manifest is the
    only evidence the file on disk is the list the sheets were written against.
    Bytes that differ from the pin are a `Refusal` naming the file and the fetch, as
    `tagger_for`'s are.
    `provision` is on `python -m isekai`'s import graph already, through `ollama.py`
    and this module's own `DigestMismatch`; its names are read here, at the call, as
    `wd14.verified_paths` reads its own.
    It lives here because `shared` only parses: the boundary verifies, and the front
    end composes the two.
    """
    from isekai.boundary.provision import (
        VOCABULARY_MANIFEST_PATH,
        UnknownArtifact,
        entry_for,
        load_manifest,
        resolve,
    )

    source = VOCABULARY_MANIFEST_PATH if manifest is None else manifest
    declared = load_manifest(source)
    try:
        path = resolve(VOCABULARY_DEST, models_dir, declared)
    except UnknownArtifact as absent:
        raise undeclared(VOCABULARY_DEST, source) from absent
    except FileNotFoundError as absent:
        # A `FileNotFoundError` is the one failure here that has a remedy this
        # build can perform, and a traceback names a path instead of naming it.
        raise Refusal(
            f"{VOCABULARY_DEST} is not provisioned under {models_dir}/, and no "
            f"sheet can be filled or approved without it; run `{VOCABULARY_REMEDY}` "
            "from the repository root to fetch and verify it against its pinned "
            "manifest"
        ) from absent
    except DigestMismatch as altered:
        raise Refusal(
            f"{altered}; delete that file, run `{VOCABULARY_REMEDY}`, then this "
            "command again"
        ) from altered
    return read_vocabulary(path, entry_for(declared, VOCABULARY_DEST))


def wiring_from(*, runs: Path, server: str | None = None) -> Wiring:
    """Build the real wiring from values, with no `Namespace` anywhere in sight.

    The argv-free half, so that a front end which never parses a command line can
    still only reach a `Wiring` through `_check_run_root`. The UI server is that
    front end: building the dataclass directly, the way the suite does, would walk
    straight past the one guard that bounds where a copy of the photograph may be
    written -- and a server is exactly the thing that should not be able to
    (D19).

    The vocabulary is read here rather than inside a stage, because reading a file
    is I/O and the stages are the part that must stay testable without any. A
    schema is not composed here at all: it sits inside the flow that uses it, so a
    loaded `Flow` already answers for its own.

    `ISEKAI_WIRING`, set, names the factory that builds the wiring instead, after
    the same guard (D41).
    """
    _check_run_root(runs)
    named = os.environ.get("ISEKAI_WIRING")
    if named:
        return _named_wiring(named, runs)
    return Wiring(
        reader=reader_for,
        tagger=tagger_for,
        hosted_tagger=hosted_tagger_for,
        client=ComfyClient(server) if server else None,
        vocabulary=load_vocabulary,
        field_map=load_field_map,
        runs_root=runs,
        proposer=proposer_for,
    )


def _named_wiring(named: str, runs: Path) -> Wiring:
    """Return what the factory `named` builds over `runs`.

    e.g. "tests.e2e.wiring:fake" -> `fake(runs=runs)`. The import happens here and
    only when the variable is set, so production never names `tests/` (D41).
    """
    import importlib

    module, colon, factory = named.partition(":")
    if not colon:
        raise Refusal(
            f"ISEKAI_WIRING={named} names no factory; give it as "
            "<module>:<factory>, or unset it to use the real wiring"
        )
    built: Wiring = getattr(importlib.import_module(module), factory)(runs=runs)
    return built


def wiring(args: argparse.Namespace) -> Wiring:
    """Build the real wiring from a parsed command line.

    `getattr` rather than `args.server`: only `generate` declares the flag, so the
    attribute is genuinely absent on every other verb's namespace. `render` names
    a runs root per collection: each is checked, and the first is the wiring's.
    `migrate` names none unless asked, and then the root is `RUNS_ROOT`.
    """
    runs = RUNS_ROOT if args.runs is None else args.runs
    roots = runs if isinstance(runs, list) else [runs]
    for runs in roots[1:]:
        _check_run_root(runs)
    return wiring_from(runs=roots[0], server=getattr(args, "server", None))
