"""The Civitai manifest and the ask: what is read, what is refused, and the links."""

import io
import json
import urllib.error
import urllib.parse
import urllib.request
import urllib.response
from email.message import Message
from pathlib import Path
from typing import Any

import pytest

from isekai.boundary.civitai import OPENER, NoRedirect, ask_link
from isekai.foundation.civitai import (
    CIVITAI_PATH,
    CivitaiFile,
    civitai_dest,
    civitai_files_of,
    load_civitai_models,
)
from isekai.foundation.flow import Choice, LoraChoice
from isekai.foundation.refusal import Refusal

DIGEST = "ab" * 32
ENTRY: dict[str, Any] = {
    "dest": "loras/a.safetensors",
    "sha256": DIGEST,
    "bytes": 10,
    "version": 3,
    "file": 4,
}


def _written(tmp_path: Path, entries: list[Any], version: object = 1) -> Path:
    """Return a scratch manifest holding `entries`."""
    path = tmp_path / "civitai_models.json"
    path.write_text(json.dumps({"manifest_version": version, "entries": entries}))
    return path


@pytest.mark.spec("model-provisioning:civitai:the-manifest-is-read")
def test_the_civitai_manifest_is_read() -> None:
    files = load_civitai_models()

    assert files
    assert CIVITAI_PATH.is_file()
    assert [file.dest for file in files] == sorted(file.dest for file in files)
    for file in files:
        assert file.dest.startswith(("loras/", "checkpoints/"))
        assert len(file.sha256) == 64
        assert file.bytes > 0
        assert file.version > 0
        assert file.file > 0


@pytest.mark.spec("model-provisioning:civitai:an-entry-that-cannot-be-read-is-refused")
@pytest.mark.parametrize(
    ("entries", "named"),
    [
        pytest.param(
            [{k: v for k, v in ENTRY.items() if k != "file"}],
            ["entry 1", "loras/a.safetensors", "file"],
            id="lacks-a-key",
        ),
        pytest.param(
            [{**ENTRY, "sources": []}],
            ["entry 1", "sources"],
            id="carries-an-unread-key",
        ),
        pytest.param(
            [ENTRY, {**ENTRY, "file": 5}],
            ["entry 2", "loras/a.safetensors", "repeats"],
            id="repeats-a-destination",
        ),
        pytest.param(
            [{**ENTRY, "dest": "vae/a.safetensors"}],
            ["entry 1", "vae/a.safetensors", "dest"],
            id="destination-outside-the-folders",
        ),
        pytest.param(
            [{**ENTRY, "dest": "loras/../a.safetensors"}],
            ["entry 1", "dest"],
            id="destination-that-climbs",
        ),
        pytest.param(
            [{**ENTRY, "dest": "/loras/a.safetensors"}],
            ["entry 1", "dest"],
            id="destination-that-is-absolute",
        ),
        pytest.param(
            [{**ENTRY, "sha256": "g" * 64}], ["entry 1", "sha256"], id="digest-not-hex"
        ),
        pytest.param(
            [{**ENTRY, "sha256": DIGEST.upper()}],
            ["entry 1", "sha256"],
            id="digest-in-capitals",
        ),
        pytest.param(
            [{**ENTRY, "sha256": "ab" * 31}],
            ["entry 1", "sha256"],
            id="digest-too-short",
        ),
        pytest.param(
            [{**ENTRY, "bytes": "10"}], ["entry 1", "bytes"], id="size-not-a-number"
        ),
        pytest.param(
            [{**ENTRY, "bytes": 1.5}], ["entry 1", "bytes"], id="size-not-whole"
        ),
        pytest.param(
            [{**ENTRY, "bytes": True}], ["entry 1", "bytes"], id="size-a-flag"
        ),
        pytest.param([{**ENTRY, "bytes": 0}], ["entry 1", "bytes"], id="size-zero"),
        pytest.param(
            [{**ENTRY, "version": 0}], ["entry 1", "version"], id="version-zero"
        ),
        pytest.param([{**ENTRY, "file": -2}], ["entry 1", "file"], id="file-negative"),
        pytest.param(
            ["loras/a.safetensors"], ["entry 1", "not an object"], id="not-an-entry"
        ),
    ],
)
def test_an_entry_that_cannot_be_read_is_refused(
    tmp_path: Path, entries: list[Any], named: list[str]
) -> None:
    with pytest.raises(Refusal) as refused:
        load_civitai_models(_written(tmp_path, entries))

    message = str(refused.value)
    assert "civitai_models.json" in message
    for part in named:
        assert part in message


@pytest.mark.spec("model-provisioning:civitai:an-entry-that-cannot-be-read-is-refused")
@pytest.mark.parametrize("version", [0, 2, "1", True, None])
def test_a_manifest_of_another_version_is_refused(
    tmp_path: Path, version: object
) -> None:
    with pytest.raises(Refusal) as refused:
        load_civitai_models(_written(tmp_path, [ENTRY], version))

    assert "manifest_version" in str(refused.value)


@pytest.mark.spec("model-provisioning:civitai:an-entry-that-cannot-be-read-is-refused")
def test_an_entry_that_can_be_read_loads(tmp_path: Path) -> None:
    """The twin: every refusal above holds its fire for an entry that reads."""
    nested = {**ENTRY, "dest": "checkpoints/sub/b-1.safetensors", "file": 9}

    files = load_civitai_models(_written(tmp_path, [ENTRY, nested]))

    assert files == (
        CivitaiFile("loras/a.safetensors", DIGEST, 10, 3, 4),
        CivitaiFile("checkpoints/sub/b-1.safetensors", DIGEST, 10, 3, 9),
    )


@pytest.mark.spec_exempt(
    "structural: a choice's file names, matched as the models manifest's are"
)
def test_the_files_a_choice_names_are_found_by_the_tail_of_a_destination() -> None:
    lora = CivitaiFile("loras/a.safetensors", DIGEST, 10, 3, 4)
    base = CivitaiFile("checkpoints/b.safetensors", DIGEST, 10, 3, 5)
    other = CivitaiFile("loras/sub/c.safetensors", DIGEST, 10, 3, 6)
    files = [lora, base, other]

    assert civitai_dest("a.safetensors", files) == "loras/a.safetensors"
    assert civitai_dest("loras/a.safetensors", files) == "loras/a.safetensors"
    assert civitai_dest("sub/c.safetensors", files) == "loras/sub/c.safetensors"
    assert civitai_dest("c.safetensors", files) == "loras/sub/c.safetensors"
    assert civitai_dest("a.safetensor", files) is None
    assert civitai_dest("ra.safetensors", files) is None
    assert civitai_dest("b.safetensors", []) is None

    named = Choice("x", "X", "b.safetensors", LoraChoice("a.safetensors", 0.5), {}, {})
    assert civitai_files_of(named, files) == (base, lora)
    plain = Choice("y", "Y", None, None, {}, {})
    assert civitai_files_of(plain, files) == ()
    loraless = Choice(
        "z", "Z", "elsewhere.safetensors", LoraChoice("c.safetensors", 1), {}, {}
    )
    assert civitai_files_of(loraless, files) == (other,)


# --- the ask --------------------------------------------------------------------

KEY = "sekret-key-1234"
GRANT = "https://b2.civitai.com/file/a.safetensors?grant=g1"
ASKED = CivitaiFile("loras/a.safetensors", DIGEST, 10, 1549429, 4)


def _host(req: urllib.request.Request) -> str | None:
    """Return the host `req` asks, which a proxy in the environment leaves alone."""
    return urllib.parse.urlsplit(req.full_url).hostname


class _Answer(urllib.response.addinfourl):
    """An answer with the reason phrase urllib's error processor reads."""

    msg = "answered"


class _Civitai(urllib.request.BaseHandler):
    """A stand-in Civitai: every request it is asked, each answered by its host."""

    handler_order = 100

    def __init__(
        self,
        status: int = 307,
        headers: dict[str, str] | None = None,
        fails: Exception | None = None,
    ) -> None:
        self.asked: list[urllib.request.Request] = []
        self.status = status
        self.headers = {"Location": GRANT} if headers is None else headers
        self.fails = fails

    def https_open(self, req: urllib.request.Request) -> urllib.response.addinfourl:
        self.asked.append(req)
        if self.fails is not None:
            raise self.fails
        headers = Message()
        status = self.status if _host(req) == "civitai.com" else 200
        for name, value in (self.headers if status != 200 else {}).items():
            headers[name] = value
        return _Answer(io.BytesIO(b""), headers, req.full_url, status)


def _refused(civitai: _Civitai) -> str:
    """Return the refusal `ask_link` gives over `civitai`, held free of the key."""
    with pytest.raises(Refusal) as refused:
        ask_link(ASKED, KEY, opener=urllib.request.build_opener(NoRedirect, civitai))
    message = str(refused.value)
    assert ASKED.dest in message
    assert KEY not in message
    return message


@pytest.mark.spec(
    "model-provisioning:landing:a-link-is-asked-with-the-key-and-not-followed"
)
def test_a_link_is_asked_with_the_key_and_not_followed() -> None:
    civitai = _Civitai()

    link = ask_link(ASKED, KEY, opener=urllib.request.build_opener(NoRedirect, civitai))

    assert link == GRANT
    (asked,) = civitai.asked
    assert asked.full_url == "https://civitai.com/api/download/models/1549429"
    assert asked.get_method() == "GET"
    assert asked.get_header("Authorization") == f"Bearer {KEY}"


@pytest.mark.spec_exempt("structural: the opener's redirect handler")
def test_the_opener_follows_no_redirect() -> None:
    redirects = [
        type(handler)
        for handler in vars(OPENER)["handlers"]
        if isinstance(handler, urllib.request.HTTPRedirectHandler)
    ]
    assert redirects == [NoRedirect]
    # The twin: an opener that follows asks the storage host, whose 200 is no link.
    civitai = _Civitai()
    followed = urllib.request.build_opener(civitai)
    with pytest.raises(Refusal, match="answered 200"):
        ask_link(ASKED, KEY, opener=followed)
    assert [_host(asked) for asked in civitai.asked] == [
        "civitai.com",
        "b2.civitai.com",
    ]


@pytest.mark.spec("model-provisioning:landing:a-link-that-is-no-grant-is-refused")
@pytest.mark.parametrize(
    ("civitai", "named"),
    [
        pytest.param(_Civitai(headers={}), "gave no link", id="no-location"),
        pytest.param(_Civitai(status=200), "answered 200", id="no-redirect"),
        pytest.param(
            _Civitai(headers={"Location": "http://b2.civitai.com/f"}),
            "is not https",
            id="not-https",
        ),
        pytest.param(
            _Civitai(headers={"Location": "b2.civitai.com/f"}),
            "is not https",
            id="no-scheme",
        ),
        pytest.param(
            _Civitai(headers={"Location": f"https://b2.civitai.com/f?token={KEY}"}),
            "holds the key",
            id="holds-the-key",
        ),
        pytest.param(
            _Civitai(headers={"Location": "https://b2.civitai.com/f g"}),
            "holds a space",
            id="a-space",
        ),
        pytest.param(
            _Civitai(headers={"Location": 'https://b2.civitai.com/f"g'}),
            "a quote",
            id="a-double-quote",
        ),
        pytest.param(
            _Civitai(headers={"Location": "https://b2.civitai.com/f'g"}),
            "a quote",
            id="a-single-quote",
        ),
        pytest.param(
            _Civitai(headers={"Location": "https://b2.civitai.com/f\\g"}),
            "a backslash",
            id="a-backslash",
        ),
        pytest.param(
            _Civitai(headers={"Location": "https://b2.civitai.com/f\x1bg"}),
            "a control character",
            id="a-control-character",
        ),
        pytest.param(
            _Civitai(fails=urllib.error.URLError("unreachable")),
            "did not answer",
            id="no-answer",
        ),
        pytest.param(_Civitai(fails=TimeoutError()), "did not answer", id="timed-out"),
    ],
)
def test_a_link_that_is_no_grant_is_refused(civitai: _Civitai, named: str) -> None:
    assert named in _refused(civitai)
    assert len(civitai.asked) == 1


@pytest.mark.spec(
    "model-provisioning:landing:a-refused-key-or-a-withdrawn-file-is-refused-naming-the-file"
)
@pytest.mark.parametrize(
    ("status", "named"),
    [
        pytest.param(401, "refused the key", id="401"),
        pytest.param(403, "refused the key", id="403"),
        pytest.param(404, "no longer offers", id="404"),
        pytest.param(429, "answered 429", id="429"),
        pytest.param(500, "answered 500", id="500"),
    ],
)
def test_a_refused_key_and_a_withdrawn_file_are_refused_naming_the_file(
    status: int, named: str
) -> None:
    civitai = _Civitai(status=status, headers={})

    message = _refused(civitai)

    assert named in message
    assert str(status) in message
    assert len(civitai.asked) == 1
