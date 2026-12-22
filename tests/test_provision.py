import hashlib
import http.client
import io
import urllib.error
import urllib.request
from collections.abc import Callable
from http.client import HTTPMessage
from pathlib import Path
from types import TracebackType
from typing import Any

import pytest

from isekai.boundary import provision
from isekai.boundary.provision import (
    ATTEMPTS,
    WAITS,
    DigestMismatch,
    Entry,
    HuggingFaceFetcher,
    Manifest,
    decide,
    digest_of,
    fetch,
    graph_model_files,
    land,
    unclassified_node_classes,
    undeclared_files,
    verify,
)
from tests.fakes import FakeFetcher

PAYLOAD = b"the intended bytes"
DIGEST = hashlib.sha256(PAYLOAD).hexdigest()
OTHER = hashlib.sha256(b"somebody else's bytes").hexdigest()

PRIMARY = "https://huggingface.co/a/mirror/resolve/" + "0" * 40 + "/model.onnx"
ALTERNATE = "https://huggingface.co/a/publisher/resolve/" + "1" * 40 + "/model.onnx"


def _entry(sources: list[str] | None = None) -> Entry:
    return {
        "dest": "controlnet/model.onnx",
        "sha256": DIGEST,
        "bytes": len(PAYLOAD),
        "sources": sources if sources is not None else [PRIMARY, ALTERNATE],
    }


def _manifest(entries: list[Entry]) -> Manifest:
    return {"pinned": "2026-09-04", "publishers": [], "entries": entries}


def _no_wait(seconds: float) -> None:
    pass


def _partial(target: Path) -> Path:
    return target.with_name(f"{target.name}.partial")


def _place(models_dir: Path, entry: Entry, payload: bytes) -> Path:
    dest = models_dir / entry["dest"]
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(payload)
    return dest


@pytest.mark.spec("model-provisioning:byte-verification:mismatched-bytes-are-rejected")
def test_verify_accepts_bytes_whose_digest_matches(tmp_path: Path) -> None:
    path = tmp_path / "model.onnx"
    path.write_bytes(PAYLOAD)
    verify(path, DIGEST)


@pytest.mark.spec("model-provisioning:byte-verification:mismatched-bytes-are-rejected")
def test_verify_rejects_bytes_whose_digest_differs(tmp_path: Path) -> None:
    path = tmp_path / "model.onnx"
    path.write_bytes(b"somebody else's bytes")
    with pytest.raises(DigestMismatch):
        verify(path, DIGEST)


@pytest.mark.spec("model-provisioning:byte-verification:mismatched-bytes-are-rejected")
def test_a_mismatch_names_the_file_the_expected_digest_and_the_computed_one(
    tmp_path: Path,
) -> None:
    path = tmp_path / "model.onnx"
    path.write_bytes(b"somebody else's bytes")
    with pytest.raises(DigestMismatch) as raised:
        verify(path, DIGEST)
    message = str(raised.value)
    assert str(path) in message
    assert DIGEST in message
    assert digest_of(path) in message


@pytest.mark.spec(
    "model-provisioning:byte-verification:a-present-file-is-verified-not-skipped"
)
def test_a_present_file_whose_bytes_match_is_skipped(tmp_path: Path) -> None:
    entry = _entry()
    _place(tmp_path, entry, PAYLOAD)
    assert decide(entry, tmp_path, FakeFetcher()).action == "skip"


@pytest.mark.spec(
    "model-provisioning:byte-verification:a-present-file-is-verified-not-skipped"
)
def test_a_present_file_whose_bytes_were_replaced_is_not_accepted_by_name(
    tmp_path: Path,
) -> None:
    entry = _entry()
    _place(tmp_path, entry, b"somebody else's bytes")
    decision = decide(entry, tmp_path, FakeFetcher())
    assert decision.action == "abort"
    assert entry["dest"] in decision.reason


@pytest.mark.spec(
    "model-provisioning:byte-verification:a-present-file-is-verified-not-skipped"
)
def test_a_present_file_is_hashed_rather_than_pre_flighted(tmp_path: Path) -> None:
    entry = _entry()
    _place(tmp_path, entry, PAYLOAD)
    fetcher = FakeFetcher()
    decide(entry, tmp_path, fetcher)
    assert fetcher.asked == []


@pytest.mark.spec(
    "model-provisioning:byte-verification:a-present-file-that-fails-is-not-deleted"
)
def test_a_present_file_that_fails_verification_survives_the_abort(
    tmp_path: Path,
) -> None:
    entry = _entry()
    dest = _place(tmp_path, entry, b"somebody else's bytes")
    assert decide(entry, tmp_path, FakeFetcher()).action == "abort"
    assert dest.exists()
    assert dest.read_bytes() == b"somebody else's bytes"


@pytest.mark.spec("model-provisioning:byte-verification:a-failed-download-never-lands")
def test_an_interrupted_transfer_leaves_nothing_at_the_destination(
    tmp_path: Path,
) -> None:
    entry = _entry()
    partial = tmp_path / "model.onnx.partial"
    partial.write_bytes(PAYLOAD[:6])
    with pytest.raises(DigestMismatch):
        land(entry, tmp_path / entry["dest"], partial)
    assert not (tmp_path / entry["dest"]).exists()
    assert not partial.exists()


@pytest.mark.spec("model-provisioning:byte-verification:a-failed-download-never-lands")
def test_after_a_failed_transfer_the_next_run_sees_the_file_as_absent(
    tmp_path: Path,
) -> None:
    entry = _entry()
    partial = tmp_path / "model.onnx.partial"
    partial.write_bytes(PAYLOAD[:6])
    with pytest.raises(DigestMismatch):
        land(entry, tmp_path / entry["dest"], partial)
    assert decide(entry, tmp_path, FakeFetcher()).action == "fetch"


@pytest.mark.spec_exempt(
    "structural: the landing happy path the failure scenarios are read against"
)
def test_a_verified_transfer_lands_under_the_final_name(tmp_path: Path) -> None:
    entry = _entry()
    partial = tmp_path / "model.onnx.partial"
    partial.write_bytes(PAYLOAD)
    land(entry, tmp_path / entry["dest"], partial)
    dest = tmp_path / entry["dest"]
    assert dest.read_bytes() == PAYLOAD
    assert not partial.exists()


@pytest.mark.spec(
    "model-provisioning:preflight:published-digest-mismatch-aborts-before-transfer"
)
def test_a_source_publishing_a_different_digest_is_rejected_and_the_next_offered(
    tmp_path: Path,
) -> None:
    entry = _entry()
    fetcher = FakeFetcher({PRIMARY: OTHER, ALTERNATE: DIGEST})
    decision = decide(entry, tmp_path, fetcher)
    assert decision.action == "fetch"
    assert decision.urls[0] == ALTERNATE
    assert fetcher.asked == [PRIMARY, ALTERNATE]


@pytest.mark.spec(
    "model-provisioning:preflight:published-digest-mismatch-aborts-before-transfer"
)
def test_every_source_publishing_a_different_digest_aborts_before_any_transfer(
    tmp_path: Path,
) -> None:
    entry = _entry()
    decision = decide(entry, tmp_path, FakeFetcher({PRIMARY: OTHER, ALTERNATE: OTHER}))
    assert decision.action == "abort"
    assert PRIMARY in decision.reason
    assert ALTERNATE in decision.reason


@pytest.mark.spec(
    "model-provisioning:preflight:published-digest-mismatch-aborts-before-transfer"
)
def test_a_source_publishing_no_digest_is_downloaded_and_post_verified(
    tmp_path: Path,
) -> None:
    entry = _entry()
    decision = decide(entry, tmp_path, FakeFetcher())
    assert decision.action == "fetch"
    assert decision.urls[0] == PRIMARY


@pytest.mark.spec(
    "model-provisioning:preflight:published-digest-mismatch-aborts-before-transfer"
)
def test_a_source_publishing_the_declared_digest_is_offered_first(
    tmp_path: Path,
) -> None:
    entry = _entry()
    decision = decide(entry, tmp_path, FakeFetcher({PRIMARY: DIGEST}))
    assert decision.action == "fetch"
    assert decision.urls[0] == PRIMARY


@pytest.mark.spec(
    "model-provisioning:source-fallback:the-plan-carries-every-surviving-source"
)
def test_every_source_surviving_the_pre_flight_is_offered_in_manifest_order(
    tmp_path: Path,
) -> None:
    decision = decide(_entry(), tmp_path, FakeFetcher())
    assert decision.action == "fetch"
    assert decision.urls == (PRIMARY, ALTERNATE)


@pytest.mark.spec(
    "model-provisioning:source-fallback:the-plan-carries-every-surviving-source"
)
def test_a_source_rejected_before_transfer_is_absent_from_the_offered_sources(
    tmp_path: Path,
) -> None:
    decision = decide(_entry(), tmp_path, FakeFetcher({PRIMARY: OTHER}))
    assert decision.action == "fetch"
    assert decision.urls == (ALTERNATE,)


@pytest.mark.spec(
    "model-provisioning:source-fallback:the-plan-carries-every-surviving-source"
)
def test_fetch_walks_every_surviving_source_in_manifest_order(tmp_path: Path) -> None:
    fetcher = FakeFetcher()
    assert fetch(_manifest([_entry()]), tmp_path, fetcher, _no_wait) == 1
    assert [url for url, _ in fetcher.fetched] == [PRIMARY] * 3 + [ALTERNATE] * 3


@pytest.mark.spec(
    "model-provisioning:source-fallback:a-failed-transfer-advances-to-the-next-source"
)
def test_a_failed_transfer_advances_to_the_next_source(tmp_path: Path) -> None:
    entry = _entry()
    fetcher = FakeFetcher(served={ALTERNATE: PAYLOAD})
    assert fetch(_manifest([entry]), tmp_path, fetcher, _no_wait) == 0
    assert [url for url, _ in fetcher.fetched] == [PRIMARY] * 3 + [ALTERNATE]
    assert (tmp_path / entry["dest"]).read_bytes() == PAYLOAD


@pytest.mark.spec(
    "model-provisioning:source-fallback:a-failed-transfer-advances-to-the-next-source"
)
def test_bytes_that_do_not_verify_advance_to_the_next_source(tmp_path: Path) -> None:
    entry = _entry()
    fetcher = FakeFetcher(served={PRIMARY: b"tampered", ALTERNATE: PAYLOAD})
    waits: list[float] = []
    assert fetch(_manifest([entry]), tmp_path, fetcher, waits.append) == 0
    assert [url for url, _ in fetcher.fetched] == [PRIMARY, ALTERNATE]
    assert waits == []
    assert (tmp_path / entry["dest"]).read_bytes() == PAYLOAD


@pytest.mark.spec(
    "model-provisioning:source-fallback:a-failed-transfer-advances-to-the-next-source"
)
def test_fetch_fails_only_once_every_source_is_exhausted(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    entry = _entry()
    fetcher = FakeFetcher(served={PRIMARY: b"tampered"})
    assert fetch(_manifest([entry]), tmp_path, fetcher, _no_wait) == 1
    assert [url for url, _ in fetcher.fetched] == [PRIMARY] + [ALTERNATE] * 3
    target = tmp_path / entry["dest"]
    assert not target.exists()
    assert not _partial(target).exists()
    assert f"every source for {target} failed" in capsys.readouterr().err


@pytest.mark.spec("model-provisioning:source-fallback:a-broken-transfer-is-tried-again")
def test_a_transfer_that_breaks_once_lands_from_the_same_source(
    tmp_path: Path,
) -> None:
    entry = _entry([PRIMARY])
    fetcher = FakeFetcher(served={PRIMARY: PAYLOAD}, breaks={PRIMARY: 1})
    waits: list[float] = []
    assert fetch(_manifest([entry]), tmp_path, fetcher, waits.append) == 0
    assert [url for url, _ in fetcher.fetched] == [PRIMARY, PRIMARY]
    assert waits == [10]
    target = tmp_path / entry["dest"]
    assert target.read_bytes() == PAYLOAD
    assert not _partial(target).exists()


@pytest.mark.spec("model-provisioning:source-fallback:a-broken-transfer-is-tried-again")
def test_a_transfer_that_breaks_every_attempt_moves_to_the_next_source(
    tmp_path: Path,
) -> None:
    entry = _entry()
    fetcher = FakeFetcher(served={ALTERNATE: PAYLOAD})
    waits: list[float] = []
    assert fetch(_manifest([entry]), tmp_path, fetcher, waits.append) == 0
    assert [url for url, _ in fetcher.fetched] == [PRIMARY] * 3 + [ALTERNATE]
    assert waits == [10, 30]
    assert (tmp_path / entry["dest"]).read_bytes() == PAYLOAD


@pytest.mark.spec(
    "model-provisioning:source-fallback:a-refusing-source-is-not-tried-again"
)
def test_a_source_that_answers_404_is_asked_once(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    entry = _entry()
    fetcher = FakeFetcher(served={ALTERNATE: PAYLOAD}, refuses={PRIMARY: 404})
    waits: list[float] = []
    assert fetch(_manifest([entry]), tmp_path, fetcher, waits.append) == 0
    assert [url for url, _ in fetcher.fetched] == [PRIMARY, ALTERNATE]
    assert waits == []
    assert f"{PRIMARY} answered HTTP 404; not tried again" in capsys.readouterr().err
    assert (tmp_path / entry["dest"]).read_bytes() == PAYLOAD


@pytest.mark.spec("model-provisioning:source-fallback:a-broken-transfer-is-tried-again")
def test_a_source_that_answers_503_is_tried_again(tmp_path: Path) -> None:
    entry = _entry()
    fetcher = FakeFetcher(served={ALTERNATE: PAYLOAD}, refuses={PRIMARY: 503})
    waits: list[float] = []
    assert fetch(_manifest([entry]), tmp_path, fetcher, waits.append) == 0
    assert [url for url, _ in fetcher.fetched] == [PRIMARY] * 3 + [ALTERNATE]
    assert waits == [10, 30]


@pytest.mark.spec("model-provisioning:source-fallback:a-broken-transfer-is-tried-again")
def test_every_attempt_after_the_first_has_its_wait() -> None:
    # The budget is written twice; an attempt with no wait would raise mid-download.
    assert len(WAITS) == ATTEMPTS - 1


class _OfflineHuggingFace(HuggingFaceFetcher):
    """The real `get` over a patched `urlopen`, with no pre-flight HEAD request."""

    def published_digest(self, url: str) -> str | None:
        return None


class _BrokenBody(io.BytesIO):
    """A response whose body ends mid-chunk, as `http.client` reports it."""

    def read(self, size: int | None = -1) -> bytes:
        raise http.client.IncompleteRead(b"partial")


def _cut_body(url: str, timeout: float) -> io.BytesIO:
    return _BrokenBody(b"")


def _bad_status(url: str, timeout: float) -> io.BytesIO:
    raise http.client.BadStatusLine("garbage")


@pytest.mark.spec(
    "model-provisioning:source-fallback:a-failed-transfer-advances-to-the-next-source"
)
@pytest.mark.parametrize("failure", [_cut_body, _bad_status])
def test_an_http_layer_failure_advances_to_the_next_source(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    failure: Callable[[str, float], io.BytesIO],
) -> None:
    def urlopen(url: str, timeout: float) -> io.BytesIO:
        return failure(url, timeout) if url == PRIMARY else io.BytesIO(PAYLOAD)

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    entry = _entry()
    assert fetch(_manifest([entry]), tmp_path, _OfflineHuggingFace(), _no_wait) == 0
    target = tmp_path / entry["dest"]
    assert target.read_bytes() == PAYLOAD
    assert not _partial(target).exists()


class _BadStatusOpener:
    """An opener whose HEAD request meets a malformed status line."""

    def open(self, request: object, timeout: float) -> io.BytesIO:
        raise http.client.BadStatusLine("garbage")


@pytest.mark.spec(
    "model-provisioning:source-fallback:a-failed-transfer-advances-to-the-next-source"
)
def test_an_http_layer_failure_on_the_head_request_still_lands_the_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "urllib.request.build_opener", lambda *handlers: _BadStatusOpener()
    )
    monkeypatch.setattr(
        "urllib.request.urlopen", lambda url, timeout: io.BytesIO(PAYLOAD)
    )
    entry = _entry()
    assert fetch(_manifest([entry]), tmp_path, HuggingFaceFetcher()) == 0
    assert (tmp_path / entry["dest"]).read_bytes() == PAYLOAD


def _etag(value: str | None) -> HTTPMessage:
    headers = HTTPMessage()
    if value is not None:
        headers["x-linked-etag"] = value
    return headers


class _Answered:
    """A response carrying headers, as a context manager like urllib's."""

    def __init__(self, headers: HTTPMessage) -> None:
        self.headers = headers

    def __enter__(self) -> "_Answered":
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        raised: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        return None


class _HeadOpener:
    """An opener whose HEAD request raises the outcome, or returns it."""

    def __init__(self, outcome: BaseException | _Answered) -> None:
        self.outcome = outcome

    def open(self, request: object, timeout: float) -> _Answered:
        if isinstance(self.outcome, BaseException):
            raise self.outcome
        return self.outcome


def _redirect(headers: HTTPMessage) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(PRIMARY, 302, "Found", headers, io.BytesIO(b""))


def _head_answers(
    monkeypatch: pytest.MonkeyPatch, outcome: BaseException | _Answered
) -> list[object]:
    """Patch `build_opener` to give `outcome`; return the handlers it was handed."""
    handed: list[object] = []

    def build_opener(*handlers: object) -> _HeadOpener:
        handed.extend(handlers)
        return _HeadOpener(outcome)

    monkeypatch.setattr("urllib.request.build_opener", build_opener)
    return handed


@pytest.mark.spec(
    "model-provisioning:preflight:the-published-digest-is-read-from-the-sources-answer"
)
def test_a_redirect_that_carries_the_digest_is_read(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    handed = _head_answers(monkeypatch, _redirect(_etag(f'"{DIGEST}"')))

    assert HuggingFaceFetcher().published_digest(PRIMARY) == DIGEST
    assert handed == [provision._KeepRedirect]


@pytest.mark.spec(
    "model-provisioning:preflight:the-published-digest-is-read-from-the-sources-answer"
)
def test_a_response_that_carries_the_digest_is_read(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _head_answers(monkeypatch, _Answered(_etag(f'"{DIGEST}"')))

    assert HuggingFaceFetcher().published_digest(PRIMARY) == DIGEST


@pytest.mark.spec(
    "model-provisioning:preflight:the-published-digest-is-read-from-the-sources-answer"
)
@pytest.mark.parametrize(
    "headers", [_etag("a" * 40), _etag(None)], ids=["a-40-hex-value", "no-header"]
)
def test_a_value_that_is_no_digest_is_none(
    monkeypatch: pytest.MonkeyPatch, headers: HTTPMessage
) -> None:
    _head_answers(monkeypatch, _redirect(headers))

    assert HuggingFaceFetcher().published_digest(PRIMARY) is None


@pytest.mark.spec(
    "model-provisioning:preflight:the-published-digest-is-read-from-the-sources-answer"
)
def test_the_redirect_is_kept() -> None:
    request = urllib.request.Request(PRIMARY, method="HEAD")

    kept = provision._KeepRedirect().redirect_request(
        request, io.BytesIO(b""), 302, "Found", _etag(None), "https://example.invalid/"
    )

    assert kept is None


@pytest.mark.spec(
    "model-provisioning:byte-verification:a-present-file-is-verified-not-skipped"
)
def test_fetch_moves_no_byte_for_a_present_and_verified_file(tmp_path: Path) -> None:
    entry = _entry()
    _place(tmp_path, entry, PAYLOAD)
    fetcher = FakeFetcher()
    assert fetch(_manifest([entry]), tmp_path, fetcher) == 0
    assert fetcher.fetched == []


@pytest.mark.spec(
    "model-provisioning:byte-verification:a-present-file-that-fails-is-not-deleted"
)
def test_fetch_moves_no_byte_when_any_entry_aborts(tmp_path: Path) -> None:
    bad = _entry()
    placed = _place(tmp_path, bad, b"somebody else's bytes")
    absent: Entry = {**_entry(), "dest": "controlnet/other.onnx"}
    fetcher = FakeFetcher(served={PRIMARY: PAYLOAD})
    assert fetch(_manifest([absent, bad]), tmp_path, fetcher) == 1
    assert fetcher.fetched == []
    assert placed.read_bytes() == b"somebody else's bytes"


ESCAPES = "../../etc/cron.d/payload"
ABSOLUTE = "/etc/cron.d/payload"


@pytest.mark.spec(
    "model-provisioning:immutable-pins:an-escaping-destination-is-refused"
)
def test_a_destination_climbing_out_of_the_models_root_is_refused(
    tmp_path: Path,
) -> None:
    entry: Entry = {**_entry(), "dest": ESCAPES}
    decision = decide(entry, tmp_path, FakeFetcher())
    assert decision.action == "abort"
    assert ESCAPES in decision.reason


@pytest.mark.spec(
    "model-provisioning:immutable-pins:an-escaping-destination-is-refused"
)
def test_an_absolute_destination_is_refused(tmp_path: Path) -> None:
    entry: Entry = {**_entry(), "dest": ABSOLUTE}
    decision = decide(entry, tmp_path, FakeFetcher())
    assert decision.action == "abort"
    assert ABSOLUTE in decision.reason


@pytest.mark.spec(
    "model-provisioning:immutable-pins:an-escaping-destination-is-refused"
)
def test_an_escaping_destination_is_refused_before_the_pre_flight(
    tmp_path: Path,
) -> None:
    fetcher = FakeFetcher()
    decide({**_entry(), "dest": ESCAPES}, tmp_path, fetcher)
    assert fetcher.asked == []


@pytest.mark.spec(
    "model-provisioning:immutable-pins:an-escaping-destination-is-refused"
)
def test_the_transfer_writes_beside_the_already_resolved_destination(
    tmp_path: Path,
) -> None:
    entry = _entry([PRIMARY])
    fetcher = FakeFetcher(served={PRIMARY: PAYLOAD})
    assert fetch(_manifest([entry]), tmp_path, fetcher) == 0
    target = tmp_path / entry["dest"]
    assert fetcher.fetched == [(PRIMARY, _partial(target))]


MALFORMED = [
    "https://huggingface.co/a/mirror/resolve/main/model.onnx",
    "https://huggingface.co/a/mirror/resolve/" + "0" * 40 + "/mo del.onnx",
    "https://huggingface.co/a/mirror/resolve/" + "0" * 40 + "/m.onnx\nhttp://evil",
    "file:///etc/passwd",
]


@pytest.mark.spec(
    "model-provisioning:immutable-pins:a-malformed-source-is-refused-at-runtime"
)
@pytest.mark.parametrize("source", MALFORMED)
def test_a_source_that_is_not_a_pinned_whitespace_free_url_is_refused(
    tmp_path: Path, source: str
) -> None:
    decision = decide(_entry([source]), tmp_path, FakeFetcher())
    assert decision.action == "abort"
    assert source in decision.reason


@pytest.mark.spec(
    "model-provisioning:immutable-pins:a-malformed-source-is-refused-at-runtime"
)
def test_a_malformed_source_is_never_offered_to_the_pre_flight(
    tmp_path: Path,
) -> None:
    fetcher = FakeFetcher()
    decide(_entry([MALFORMED[0], PRIMARY]), tmp_path, fetcher)
    assert fetcher.asked == [PRIMARY]


@pytest.mark.spec(
    "model-provisioning:immutable-pins:an-entry-with-no-sources-is-refused"
)
def test_an_entry_declaring_no_sources_is_refused_by_name(tmp_path: Path) -> None:
    decision = decide(_entry([]), tmp_path, FakeFetcher())
    assert decision.action == "abort"
    assert "no source" in decision.reason
    # an entry that offered nothing and an entry whose every offer was refused
    # are different failures with different fixes
    assert "rejected" not in decision.reason


# `normpath` collapses each of these to `"."`, whose `.parts` is the empty tuple:
# the models root itself, reached without ever climbing out of it.
ROOT_ITSELF = [".", "./", "a/..", "foo/../"]


@pytest.mark.spec(
    "model-provisioning:immutable-pins:an-escaping-destination-is-refused"
)
def test_a_destination_resolving_to_the_models_root_itself_is_refused(
    tmp_path: Path,
) -> None:
    # The guard's contract is that it returns a decision, and `decide` turns the
    # unresolvable ones into `abort` with a message naming the destination. A
    # destination that is the root rather than a file under it is not a path this
    # may land on, and refusing it is not the same act as crashing on it.
    for dest in ROOT_ITSELF:
        decision = decide({**_entry(), "dest": dest}, tmp_path, FakeFetcher())
        assert decision.action == "abort", dest
        assert dest in decision.reason


# A destination carrying a newline smuggles a second, absolute path past the
# containment rule if anything splits on lines.
SMUGGLED = "checkpoints/a.safetensors\n/etc/cron.d/payload"


@pytest.mark.spec(
    "model-provisioning:immutable-pins:an-escaping-destination-is-refused"
)
def test_a_destination_carrying_whitespace_is_refused(tmp_path: Path) -> None:
    decision = decide({**_entry(), "dest": SMUGGLED}, tmp_path, FakeFetcher())
    assert decision.action == "abort"
    assert "does not resolve" in decision.reason


@pytest.mark.spec("model-provisioning:loras:the-loader-is-classified")
def test_the_loader_is_classified(manifest: Manifest) -> None:
    lora = "MoriiMee_Gothic_Realistic.safetensors"
    graph = _lora_graph("LoraLoader", lora)
    assert unclassified_node_classes(graph) == []
    assert graph_model_files(graph) == [lora]
    assert undeclared_files(graph_model_files(graph), manifest) == []

    other = _lora_graph("LoraLoader", "Another_Style.safetensors")
    assert undeclared_files(graph_model_files(other), manifest) == [
        "Another_Style.safetensors"
    ]
    unknown = _lora_graph("LoraLoaderModelOnly", lora)
    assert unclassified_node_classes(unknown) == ["LoraLoaderModelOnly"]


def _lora_graph(class_type: str, lora: str) -> dict[str, Any]:
    return {"1": {"class_type": class_type, "inputs": {"lora_name": lora}}}
