"""A flow: a directory whose manifest declares, and never computes.

**Declaration, not computation, is the whole point.** A manifest with no derived
value is fully checkable without executing anything, which is what lets a broken
flow be caught by the suite rather than after a pod boot and several minutes of
waiting. That property is also the standing argument against anyone later adding
a computed field.

**A flow is flat, and its files are the manifest and its siblings.** The manifest
names none of them -- a key that can only ever hold one value is not a
declaration -- and they all sit directly in the directory, because the digest that
freezes a flow covers regular files only. The rule names its files rather than
tallying them: a rule carrying a numeral is a rule that goes stale.

**A flow never changes silently.** A divergence -- a dial, a prompt fragment, the
graph or the schema, while the old configuration is still wanted --
is a new identifier. A configuration that is abandoned is re-pinned in place, with
what moved recorded. A tuned dial is not a variant of a flow, it is an untested
flow, and an output's path identifies a configuration only if a flow identifier
never silently means something else. The suite holds each tracked directory
against a committed digest, the same mechanism this repository already uses to pin
its committed prompts.

**The dials are the measured ones, not the graph file's.** `summon-anime-wai`'s
graph carries a guidance scale of 7 and an identity control strength of 0.5, and every
measured run overrode them to 5 and 0.8. A manifest transcribed from the graph
would ship a configuration nothing measured, so the two disagree
on purpose and a test says so.

Stdlib only.
"""

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Any

from isekai.foundation.refusal import Refusal

# A ComfyUI graph in API format: node id to node.
Workflow = dict[str, Any]

FLOWS_DIR = Path(__file__).resolve().parent.parent.parent / "flows"

# The only version of `flow.json`'s own format this build reads. It is the
# manifest's format, not the schema document's -- the schema carries no version
# at all, because inside a frozen directory a version protects nothing.
MANIFEST_VERSION = 6

# The files a flow is, none of them named by the manifest: a key that can only
# ever hold one value is not a declaration. They sit directly in the directory
# because `manifest_digest` covers regular files only, so a nested layout would
# leave the schema outside the freeze while the gate stayed
# green (D14).
#
# **Named, not counted.** A rule that tallies is a rule that goes stale, and
# `tests/test_flow.py` asserts the length here so a sibling cannot be added
# silently.
MANIFEST_NAME = "flow.json"
GRAPH_NAME = "graph.json"
SCHEMA_NAME = "schema.json"
SIBLINGS = (GRAPH_NAME, SCHEMA_NAME)

# Every key a flow must declare. Checked as a set, so a flow missing one is named
# rather than crashing three frames later on a `KeyError`.
REQUIRED = (
    "flow",
    "manifest_version",
    "inputs",
    "vocabulary",
    "prompt",
    "dials",
    "nodes",
    "models",
    "model_choices",
    "draft",
    "tagger",
)
REQUIRED_PROMPT = ("prefix", "trailer", "negative", "separator")

# A model choice's keys, and the prompt fragments one may replace. `id` and
# `label` are required of every choice; the rest a choice names as it needs.
CHOICE_KEYS = ("id", "label", "checkpoint", "lora", "prompt", "dials")
CHOICE_PROMPT = ("prefix", "trailer", "negative")
LORA_KEYS = ("name", "strength")

# The draft rules, in the order they apply.
RULE_KINDS = ("replace", "add", "drop")

# Every top-level key this build knows, and a manifest carrying any other is
# refused naming it -- `load_flow` is where that reason lives.
#
# **It is exactly `REQUIRED`: there is no optional key.**
KNOWN = REQUIRED

# The node roles every image flow has, checked at load the way the prompt's
# fragments already are. Every other role is optional and guarded at the patch
# site: a photograph, an identity adapter and a pose preprocessor are absent from
# a sheet-only flow, and a hires resize and a hires sampler from any ordinary
# cheaper one. Unchecked, a flow declaring fewer passes the whole gate and dies on
# a rented GPU -- after the photograph is uploaded.
REQUIRED_NODES = ("positive", "negative", "latent", "sampler")

# Every role that names a transfer as well as a patch, and so has to be declared
# on both sides of the manifest. The photograph is uploaded because `inputs`
# names it and read because `nodes` names it, and those two gates live in
# different modules -- nothing holds them in agreement but this check. Declared
# under `nodes` alone, the flow uploads nothing and the load node keeps the
# filename committed inside `graph.json`: a paid render of whoever that file
# names, with the whole gate green. Declared under `inputs` alone, the
# photograph is transferred and read nowhere.
TRANSFERRED_INPUTS = ("photo",)

# The dials the sampler reads, and the ones the second pass reads on top of its
# own. Declared here rather than at the patch site because `load_flow` has to
# check them: a manifest missing `steps` would pass the gate, rent the pod,
# upload the photograph, and then raise a bare `KeyError` out of `patch()` -- not
# a `Refusal`, so `across` would never collect it and the rest of the batch would
# die with it.
SAMPLER_DIALS = ("steps", "cfg", "sampler_name", "scheduler", "denoise")
SECOND_PASS_DIALS = ("cfg", "sampler_name", "scheduler")

# What each role costs in dials, **role-conditional and never a flat list**. A
# flat "every dial in a fixed list is present" check rejects
# `conjure-anime-wai`, which legitimately declares no `ip_weight`, no
# `identity_cn_strength`, no `openpose_strength` and no `identity` or `openpose`
# role at all. This mirrors `generate.patch()`'s own guards, and
# `hires_resize` is in it because `_hires_target` reads `hires_scale`
# unconditionally whenever that role is declared -- a dependency no reader of
# `patch()` alone would see, which is why the mapping is encoded here rather
# than inferred anywhere.
ROLE_DIALS: Mapping[str, tuple[str, ...]] = {
    "sampler": SAMPLER_DIALS,
    "identity": ("ip_weight", "identity_cn_strength"),
    "openpose": ("openpose_strength",),
    "clip_skip": ("clip_skip",),
    "hires_resize": ("hires_scale",),
    "hires_sampler": ("hires_steps", "hires_denoise", *SECOND_PASS_DIALS),
    "grid_down": ("grid_cell", "grid_method"),
    "grid_up": (),
}

# The grid snap's roles, declared both or neither: the node scaling down and the
# one scaling back up share the canvas, so one alone saves a small image or
# resizes nothing, with the suite green.
GRID_ROLES = ("grid_down", "grid_up")

# The form every flow this build carries produces. It is answered by the flow
# rather than written into the resume predicate, so "which of my outputs are
# already produced" is a question asked of the flow and not of an extension
# somebody typed. A flow whose output is not a still image is unscheduled, and
# this is the one line it changes when it arrives.
OUTPUT_SUFFIX = ".png"


# --- what a sheet declares ----------------------------------------------------

# The schema's type lives here, beside the flow, because a flow is what decides
# which schema a run is sorted against: the document sits in the flow's own
# directory, and both ends of prompt assembly -- the field order and the prompt
# fragments -- are read off this module. Held in `sheet.py`, it would make the
# sorter a dependency of the renderer.


# What the API enforces on a tool input schema's property keys. Held beside the
# reader that checks it, because a name that fails it fails every call rather
# than one.
IDENTIFIER_SAFE = re.compile(r"^[a-zA-Z0-9_.-]{1,64}$")


@dataclass(frozen=True)
class Field:
    """One field of a sheet: its name, whether it is scored, and its suffix."""

    name: str
    scored: bool
    suffix: str | None


@dataclass(frozen=True)
class Schema:
    """A field list, in prompt order. No version, and no vocabulary of its own.

    No version, because inside a frozen flow directory one protects nothing: the
    flow's digest proves the field list byte for byte, and a changed field list is
    a new flow rather than a new schema version. No vocabulary, because the flow
    declares it -- where two things could own a declaration the flow owns it.
    """

    name: str
    fields: tuple[Field, ...]

    @property
    def names(self) -> tuple[str, ...]:
        """Return the field names, in the one order a prompt is assembled in."""
        return tuple(field.name for field in self.fields)

    @property
    def scored(self) -> tuple[str, ...]:
        """Return the names of the fields a measurement is taken over."""
        return tuple(field.name for field in self.fields if field.scored)

    def field(self, name: str) -> Field:
        """Return the named field, or refuse naming what the schema does declare."""
        for field in self.fields:
            if field.name == name:
                return field
        raise Refusal(
            f"{name!r} is not a field of schema {self.name}; this schema declares "
            f"{', '.join(self.names)} -- correct the field name, or write a flow "
            "whose schema declares it"
        )


def load_schema(path: Path) -> Schema:
    """Read a schema document out of a flow's own directory.

    There is no version to check and no migration ladder: the flow's digest proves
    the field list byte for byte, so a changed field list is a new flow rather than
    a new schema version. It lives here, beside `Schema` itself, because a schema
    belongs to a flow -- there is no tracked schema document outside a flow
    directory for a stage to default to.
    """
    document: Any = json.loads(path.read_text())
    fields = tuple(
        Field(str(entry["name"]), bool(entry["scored"]), entry["suffix"])
        for entry in document["fields"]
    )
    unsafe = [field.name for field in fields if not IDENTIFIER_SAFE.match(field.name)]
    if unsafe:
        raise Refusal(
            f"{path.name}: {', '.join(unsafe)} cannot be a structured-output "
            "property key, which must match "
            f"{IDENTIFIER_SAFE.pattern}; rename the field in the schema document"
        )
    return Schema(name=str(document["name"]), fields=fields)


@dataclass(frozen=True)
class Model:
    """One model artifact a flow's render is pinned to: where it goes, and its bytes.

    The digest is here as well as in `config/models.json` because a destination
    path alone does not pin bytes: re-pinning a checkpoint would make an existing
    flow identifier render differently with the gate green. The duplication is
    only safe because a test holds the two equal, naming the flow.
    """

    dest: str
    sha256: str


@dataclass(frozen=True)
class LoraChoice:
    """A LoRA a choice loads: its file name, and its strength for model and clip."""

    name: str
    strength: float


@dataclass(frozen=True)
class Choice:
    """One model a flow offers: its id, its label, and what it sets over the flow.

    An absent checkpoint or LoRA is the graph's own; `prompt` and `dials` hold only
    the values the choice replaces.
    """

    id: str
    label: str
    checkpoint: str | None
    lora: LoraChoice | None
    prompt: Mapping[str, str]
    dials: Mapping[str, Any]


@dataclass(frozen=True)
class DraftRules:
    """The rules a draft of this flow starts by, each a field to its tags."""

    replace: Mapping[str, tuple[str, ...]]
    add: Mapping[str, tuple[str, ...]]
    drop: Mapping[str, tuple[str, ...]]


NO_RULES = DraftRules({}, {}, {})


@dataclass(frozen=True)
class Flow:
    """One flow, loaded: what it needs, what it renders, and the dials it runs at."""

    id: str
    path: Path
    inputs: tuple[str, ...]
    vocabulary: Mapping[str, str]
    prompt: Mapping[str, str]
    dials: Mapping[str, Any]
    nodes: Mapping[str, str]
    models: tuple[Model, ...]
    model_choices: tuple[Choice, ...]
    draft: DraftRules
    tagger: bool

    @property
    def choice_ids(self) -> tuple[str, ...]:
        """Return the ids of the models this flow offers, the default first."""
        return tuple(choice.id for choice in self.model_choices)

    def choice(self, model: str | None) -> Choice:
        """Return the choice `model` names, or the first where it names none.

        An id this flow does not offer is refused naming the ids it does.
        """
        if model is None:
            return self.model_choices[0]
        for choice in self.model_choices:
            if choice.id == model:
                return choice
        raise Refusal(
            f"flow {self.id} offers no model {model!r}; it offers "
            f"{', '.join(self.choice_ids)} -- set the draft's `model` to one of "
            "them, or remove the key to render the first"
        )

    @property
    def graph_path(self) -> Path:
        """Return this flow's graph file. Fixed name; the manifest declares none."""
        return self.path / GRAPH_NAME

    @cached_property
    def schema(self) -> Schema:
        """Return this flow's schema, parsed. Read once per loaded flow.

        Cached for the same reason the flows themselves are loaded once per
        invocation: the document cannot change while a command runs, and a batch
        would otherwise re-read and re-parse it per photograph.
        """
        return load_schema(self.schema_path)

    @property
    def output_suffix(self) -> str:
        """Return the form this flow's renders take, as a filename suffix."""
        return OUTPUT_SUFFIX

    @property
    def schema_path(self) -> Path:
        """Return this flow's schema document."""
        return self.path / SCHEMA_NAME

    def graph(self) -> Workflow:
        """Return a fresh copy of this flow's graph, parsed."""
        parsed: Any = json.loads(self.graph_path.read_text())
        return parsed

    def graph_digest(self) -> str:
        """Return the digest of the graph as it sits on disk, before injection."""
        return hashlib.sha256(self.graph_path.read_bytes()).hexdigest()

    @cached_property
    def digest(self) -> str:
        """Return `manifest_digest` for this flow, read once per loaded flow."""
        return manifest_digest(self.id, self.path.parent)

    def node(self, role: str) -> str:
        """Return the graph id the manifest gives a role, or refuse naming the role."""
        if role not in self.nodes:
            raise Refusal(
                f"flow {self.id} declares no node for {role!r}; add it to "
                f"{MANIFEST_NAME}'s `nodes`, under a new flow identifier"
            )
        return self.nodes[role]


def flow_path(flow: str, flows_dir: Path = FLOWS_DIR) -> Path:
    """Return the directory a flow lives in."""
    return flows_dir / flow


def tracked_flows(flows_dir: Path = FLOWS_DIR) -> list[str]:
    """Return every flow this repository tracks, by identifier."""
    if not flows_dir.is_dir():
        return []
    return sorted(
        path.name for path in flows_dir.iterdir() if (path / MANIFEST_NAME).is_file()
    )


def dials_read(nodes: Mapping[str, Any]) -> set[str]:
    """Return every dial the roles in `nodes` are patched from.

    The production rule, stated once. `load_flow` refuses a manifest missing
    any of these and `tests/test_flow.py` checks the other direction -- that a
    tracked flow declares no dial nothing reads -- and a test that re-derived
    the rule would be checking its own copy of it rather than this one.
    """
    return {
        dial for role, dials in ROLE_DIALS.items() if role in nodes for dial in dials
    }


def _lora(where: str, entry: Mapping[str, Any]) -> LoraChoice:
    """Return a choice's LoRA, refusing one that is not a name and a strength."""
    value: Any = entry["lora"]
    if (
        not isinstance(value, dict)
        or set(value) != set(LORA_KEYS)
        or not isinstance(value["name"], str)
        or isinstance(value["strength"], bool)
        or not isinstance(value["strength"], int | float)
    ):
        raise Refusal(
            f"{where}: `lora` declares {value!r}; a LoRA is "
            f"{', '.join(LORA_KEYS)}, a file name and a number"
        )
    return LoraChoice(value["name"], float(value["strength"]))


def _choice(flow: str, document: Mapping[str, Any], entry: Mapping[str, Any]) -> Choice:
    """Return one model choice, refusing naming the flow and the choice.

    A role the choice patches must be one the flow declares, and a flow with a
    `lora` role needs a LoRA in each choice, or one would render another's file.
    """
    where = f"{flow}/{MANIFEST_NAME}: model choice {dict(entry)!r}"
    choice_id = entry.get("id")
    if not isinstance(choice_id, str) or not IDENTIFIER_SAFE.match(choice_id):
        raise Refusal(
            f"{where}: its id {choice_id!r} is not identifier-safe, which is "
            f"{IDENTIFIER_SAFE.pattern}; rename it"
        )
    where = f"{flow}/{MANIFEST_NAME}: model choice {choice_id!r}"
    unknown = sorted(key for key in entry if key not in CHOICE_KEYS)
    if unknown:
        raise Refusal(
            f"{where} declares {', '.join(unknown)}, which this build does not "
            f"read; a choice's keys are {', '.join(CHOICE_KEYS)}"
        )
    if not isinstance(entry.get("label"), str):
        raise Refusal(f"{where} declares no `label`; add the text a person reads")
    checkpoint = entry.get("checkpoint")
    if checkpoint is not None and not isinstance(checkpoint, str):
        raise Refusal(f"{where}: `checkpoint` declares {checkpoint!r}, not a file name")
    lora = _lora(where, entry) if "lora" in entry else None
    nodes = document["nodes"]
    for role, named in (("checkpoint", checkpoint), ("lora", lora)):
        if named is not None and role not in nodes:
            raise Refusal(
                f"{where} names a {role} and `nodes` declares no {role!r} role; "
                f"add the role to the manifest, or take the {role} out of the choice"
            )
    if "lora" in nodes and lora is None:
        raise Refusal(
            f"{where} names no LoRA and the flow declares the 'lora' role; each "
            "choice of such a flow names the LoRA it loads"
        )
    prompt = entry.get("prompt", {})
    if not isinstance(prompt, dict) or any(
        key not in CHOICE_PROMPT or not isinstance(value, str)
        for key, value in prompt.items()
    ):
        raise Refusal(
            f"{where}: `prompt` declares {prompt!r}; a choice may replace "
            f"{', '.join(CHOICE_PROMPT)}, each with text"
        )
    dials = entry.get("dials", {})
    if not isinstance(dials, dict):
        raise Refusal(f"{where}: `dials` declares {dials!r}, not an object of dials")
    undeclared = sorted(dial for dial in dials if dial not in document["dials"])
    if undeclared:
        raise Refusal(
            f"{where}: `dials` sets {', '.join(undeclared)}, which the flow does "
            "not declare; a choice sets only dials the flow's roles read"
        )
    return Choice(
        id=choice_id,
        label=entry["label"],
        checkpoint=checkpoint,
        lora=lora,
        prompt=dict(prompt),
        dials=dict(dials),
    )


def _choices(flow: str, document: Mapping[str, Any]) -> tuple[Choice, ...]:
    """Return the models a flow offers, the default first, refusing a bad list."""
    entries = document["model_choices"]
    if not isinstance(entries, list) or not entries:
        raise Refusal(
            f"{flow}/{MANIFEST_NAME}: `model_choices` declares {entries!r}; a flow "
            "offers at least one model, and the first is its default"
        )
    loose = [entry for entry in entries if not isinstance(entry, dict)]
    if loose:
        raise Refusal(
            f"{flow}/{MANIFEST_NAME}: `model_choices` holds {loose[0]!r}, not an "
            "object; a choice declares an id and a label"
        )
    choices = tuple(_choice(flow, document, entry) for entry in entries)
    ids = [choice.id for choice in choices]
    repeated = sorted({choice_id for choice_id in ids if ids.count(choice_id) > 1})
    if repeated:
        raise Refusal(
            f"{flow}/{MANIFEST_NAME}: `model_choices` repeats the id "
            f"{', '.join(repeated)}; an id names one choice in its flow"
        )
    return choices


def _draft_rules(
    flow: str, document: Mapping[str, Any], schema_path: Path
) -> DraftRules:
    """Return the rules a draft starts by, refusing a rule naming no schema field.

    The schema is read only when a rule names a field.
    """
    where = f"{flow}/{MANIFEST_NAME}: `draft`"
    rules = document["draft"]
    if not isinstance(rules, dict) or set(rules) != set(RULE_KINDS):
        raise Refusal(
            f"{where} declares {rules!r}; it holds {', '.join(RULE_KINDS)}, each "
            "an object of a field's tags, empty where the flow has none"
        )
    for kind in RULE_KINDS:
        held = rules[kind]
        if not isinstance(held, dict) or any(
            not isinstance(tags, list) or not all(isinstance(t, str) for t in tags)
            for tags in held.values()
        ):
            raise Refusal(f"{where}: `{kind}` declares {held!r}, not a field's tags")
    named = any(rules[kind] for kind in RULE_KINDS)
    fields = load_schema(schema_path).names if named else ()
    read: dict[str, dict[str, tuple[str, ...]]] = {}
    for kind in RULE_KINDS:
        held = rules[kind]
        unknown = sorted(name for name in held if name not in fields)
        if unknown:
            raise Refusal(
                f"{where}: `{kind}` names {', '.join(unknown)}, which the schema "
                f"does not declare; its fields are {', '.join(fields)}"
            )
        read[kind] = {name: tuple(tags) for name, tags in held.items()}
    return DraftRules(read["replace"], read["add"], read["drop"])


def load_flow(flow: str, flows_dir: Path = FLOWS_DIR) -> Flow:
    """Read one flow's manifest, refusing naming the field that is wrong.

    Nothing here is derived at load time: every value returned is a value the
    manifest states. The refusals are all shape, so a broken flow fails in the
    suite rather than on a rented machine.

    **A key this build does not read is refused too, not ignored**, and with
    every key required the allowlist below is the whole of what closes a
    misspelling: `taggr` is caught as an unknown key *and* as a missing one, in
    the same load, with no check written for it. A nested block would need an
    allowlist of its own, or `{"sortr": "x"}` inside it would load clean.
    """
    directory = flow_path(flow, flows_dir)
    manifest = directory / MANIFEST_NAME
    if not manifest.is_file():
        raise Refusal(
            f"flow {flow} has no {MANIFEST_NAME}; the flows this build carries "
            f"are {', '.join(tracked_flows(flows_dir)) or '(none)'}"
        )
    document: Any = json.loads(manifest.read_text())

    # **The version is checked before any shape check, because it decides what
    # the other keys mean.** A version 2 manifest is a live input -- it declares
    # `hosted` and no `model` -- and under a shape-first order it is refused for a
    # misspelling it does not have, never reaching the one refusal that names the
    # real fix. Version, then the key set, then the values, then the files.
    if "manifest_version" not in document:
        raise Refusal(
            f"{flow}/{MANIFEST_NAME} declares no manifest_version; add the field "
            "to the manifest, which declares every value and derives none"
        )
    declared = document["manifest_version"]
    if declared != MANIFEST_VERSION:
        raise Refusal(
            f"{flow}/{MANIFEST_NAME}: declares manifest version {declared!r} and "
            f"this build reads version {MANIFEST_VERSION}; upgrade isekai, or "
            "point at a flow this build reads"
        )
    # **The allowlist runs before the missing-key check, and the order is the
    # message.** Every key is required, so a misspelling fails twice at once: the
    # key this build reads is absent, and one it does not read is present.
    # Reporting the absence first names `tagger` -- not the key the operator wrote --
    # and sends him to add a second one rather than to fix the one he
    # wrote.
    unknown = [key for key in document if key not in KNOWN]
    if unknown:
        raise Refusal(
            f"{flow}/{MANIFEST_NAME} declares {', '.join(sorted(unknown))}, which "
            f"this build does not read; the keys it reads are "
            f"{', '.join(KNOWN)} -- correct the spelling, or point at a flow this "
            "build reads"
        )
    missing = [key for key in REQUIRED if key not in document]
    if missing:
        raise Refusal(
            f"{flow}/{MANIFEST_NAME} declares no {', '.join(missing)}; add the "
            "field to the manifest, which declares every value and derives none"
        )
    absent = [key for key in REQUIRED_PROMPT if key not in document["prompt"]]
    if absent:
        raise Refusal(
            f"{flow}/{MANIFEST_NAME}: `prompt` declares no {', '.join(absent)}; "
            "every fragment a prompt is assembled from is stated by the flow"
        )
    # A boolean, never coerced: `bool("false")` is true, and a flow that said it
    # needs no tagger would be tagged (D31).
    tagger = document["tagger"]
    if not isinstance(tagger, bool):
        raise Refusal(
            f"{flow}/{MANIFEST_NAME}: `tagger` declares {tagger!r}; a flow declares "
            "whether it needs the tagger as true or false"
        )
    if document["flow"] != flow:
        raise Refusal(
            f"{flow}/{MANIFEST_NAME} calls itself {document['flow']!r}; a flow's "
            "identifier is its directory name, and the two must agree"
        )
    unnamed = [role for role in REQUIRED_NODES if role not in document["nodes"]]
    if unnamed:
        raise Refusal(
            f"{flow}/{MANIFEST_NAME}: `nodes` declares no {', '.join(unnamed)}; "
            "every flow patches those four, so one that names fewer would fail on "
            "a rented machine rather than here"
        )
    for role in TRANSFERRED_INPUTS:
        sides = [
            side
            for side in ("inputs", "nodes")
            if role not in document[side]  # `inputs` is a list, `nodes` a mapping
        ]
        if len(sides) == 1:
            raise Refusal(
                f"{flow}/{MANIFEST_NAME}: `{sides[0]}` declares no {role!r} and the "
                f"other half of the manifest does; a {role} is transferred because "
                "`inputs` names it and read because `nodes` names it, so declaring "
                "one side alone renders what the graph file itself names, or "
                f"transfers a {role} no node reads -- add {role!r} to "
                f"`{sides[0]}`, under a new flow identifier"
            )
    lone = [role for role in GRID_ROLES if role in document["nodes"]]
    if len(lone) == 1:
        (missing,) = (role for role in GRID_ROLES if role not in lone)
        raise Refusal(
            f"{flow}/{MANIFEST_NAME}: `nodes` declares {lone[0]!r} and no "
            f"{missing!r}; a flow declares both grid roles or neither -- add "
            f"{missing!r}, under a new flow identifier"
        )
    if len(lone) == len(GRID_ROLES) and len({document["nodes"][r] for r in lone}) == 1:
        raise Refusal(
            f"{flow}/{MANIFEST_NAME}: `nodes` names one node for both grid roles; "
            "the second patch would write the full canvas over the first and the "
            "render would save no snap -- name two nodes, under a new flow identifier"
        )
    # Role-conditional: only the dials the roles this flow *declares* are read.
    # A flow with no identity adapter and no pose preprocessor declares neither
    # `ip_weight` nor `openpose_strength`, and is correct.
    needed = sorted(dials_read(document["nodes"]) - set(document["dials"]))
    if needed:
        raise Refusal(
            f"{flow}/{MANIFEST_NAME}: `dials` declares no {', '.join(needed)}, "
            "which the roles `nodes` declares are patched from; add the value to "
            "the manifest, under a new flow identifier -- unchecked, this flow "
            "rents the pod and uploads the photograph before it fails"
        )
    choices = _choices(flow, document)
    absent_files = [name for name in SIBLINGS if not (directory / name).is_file()]
    if absent_files:
        raise Refusal(
            f"{flow}/ has no {', '.join(absent_files)}; a flow is "
            f"{MANIFEST_NAME} and {', '.join(SIBLINGS)}, flat in one directory "
            "-- add the file, or point at a flow that is complete"
        )
    # Last, because it is the only check that reads a second file -- and it can
    # only run once the check above has established there is one. Nothing
    # locates a node by class, so a role naming an id the graph does not carry
    # is a manifest that agrees with nothing, and unchecked it would agree with
    # the gate right up to the rented machine.
    committed: Any = json.loads((directory / GRAPH_NAME).read_text())
    dangling = sorted(
        f"{role} -> {node}"
        for role, node in document["nodes"].items()
        if str(node) not in committed
    )
    if dangling:
        raise Refusal(
            f"{flow}/{MANIFEST_NAME}: `nodes` names {', '.join(dangling)}, and "
            f"{GRAPH_NAME} carries no such node; the manifest names every node "
            "the render path edits, by role, so correct the id -- under a new "
            "flow identifier"
        )
    draft = _draft_rules(flow, document, directory / SCHEMA_NAME)
    return Flow(
        id=flow,
        path=directory,
        inputs=tuple(str(name) for name in document["inputs"]),
        vocabulary=dict(document["vocabulary"]),
        prompt={key: str(value) for key, value in document["prompt"].items()},
        dials=dict(document["dials"]),
        nodes={key: str(value) for key, value in document["nodes"].items()},
        models=tuple(
            Model(str(entry["dest"]), str(entry["sha256"]))
            for entry in document["models"]
        ),
        model_choices=choices,
        draft=draft,
        tagger=tagger,
    )


def manifest_digest(flow: str, flows_dir: Path = FLOWS_DIR, *, skip: str = "") -> str:
    """Return the digest of every file in a flow's directory, as bytes on disk.

    All of them, because each one changes what the flow renders: the schema
    decides the sheet, and the sheet decides the render. This is what the suite
    pins by equality -- a changed dial fails the gate naming the flow, rather than
    quietly making an existing identifier mean something else. It covers regular
    files only, which is why a flow is flat. A file named `skip` is left out.
    """
    directory = flow_path(flow, flows_dir)
    digest = hashlib.sha256()
    held = (path.name for path in directory.iterdir() if path.is_file())
    for name in sorted(name for name in held if name != skip):
        digest.update(name.encode())
        digest.update((directory / name).read_bytes())
    return digest.hexdigest()


def graph_digest(graph: Workflow) -> str:
    """Return the digest of the graph as submitted, keys sorted so it is stable."""
    return hashlib.sha256(
        json.dumps(graph, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def assemble(
    fields: Mapping[str, Sequence[str]],
    order: Sequence[str],
    flow: Flow,
    model: str | None = None,
) -> tuple[str, str]:
    """Return the positive and negative prompts, from the sheet and the flow only.

    Pure, local and free, so a malformed sheet costs nothing rather than a boot
    and several minutes. Nothing is taken from the graph's own committed strings:
    the flow states its prefix, its trailer and its negative, and the sheet states
    everything between them, in the order the schema declares. The choice `model`
    names lays its words over the flow's, and an id the flow lacks is refused.
    """
    prompt = {**flow.prompt, **flow.choice(model).prompt}
    separator = prompt["separator"]
    tags = [tag for name in order for tag in fields.get(name, ())]
    positive = separator.join(
        part
        for part in (
            prompt["prefix"],
            separator.join(tags),
            prompt["trailer"],
        )
        if part
    )
    return positive, prompt["negative"]


def apply_rules(
    fields: Mapping[str, Sequence[str]], rules: DraftRules
) -> dict[str, list[str]]:
    """Return the fields with the rules applied: `replace`, then `add`, then `drop`.

    e.g. `{"marks": ["mole"]}` with `add` `{"marks": ("makeup",)}` -> `{"marks":
    ["mole", "makeup"]}`. A field no rule names is copied as it is.
    """
    result = {name: list(tags) for name, tags in fields.items()}
    for name, tags in rules.replace.items():
        result[name] = list(tags)
    for name, tags in rules.add.items():
        held = result.setdefault(name, [])
        held.extend([tag for tag in dict.fromkeys(tags) if tag not in held])
    for name, tags in rules.drop.items():
        if name in result:
            result[name] = [tag for tag in result[name] if tag not in tags]
    return result
