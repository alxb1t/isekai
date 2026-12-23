"""The rented GPU: one session through gpunit, its window volume, and the `.env`.

`gpunit` is imported inside each function that calls it, so `python -m isekai`
imports no third-party package at module scope (D20).
"""

import dataclasses
import functools
import os
import re
import signal
import socket
import subprocess
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from isekai.boundary.civitai import KEY_NAME, ask_link
from isekai.boundary.comfy import ComfyClient, ComfyTransport
from isekai.boundary.ffmpeg import Codec, Ffmpeg
from isekai.foundation.civitai import CivitaiFile
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import REPOSITORY

# The folder gpunit runs in for a video session, holding its spec and its records.
VIDEO_PROJECT = REPOSITORY / "video"

# How long ComfyUI gets to answer through the tunnel, and how often it is asked.
WAIT_S = 300
POLL_S = 5.0

# How often a landing on the pod is sent, and the seconds between two tries.
LAND_TRIES = 3
RETRY_S = 15.0
# The exit of the Civitai landing script for bytes that are not the manifest's.
MISMATCH_EXIT = 2

# Run over SSH with the manifest on standard input: the image's own fetcher lands it.
# An SSH session does not carry the image's PATH, so the Python is named whole.
LAND_SCRIPT = """set -e
cat > /opt/isekai/video_models.json
/opt/ComfyUI/.venv/bin/python -u /opt/isekai/isekai/boundary/provision.py \\
  fetch --models-dir /opt/ComfyUI/models /opt/isekai/video_models.json
"""

# Run over SSH with `landing_input`'s script and files on standard input.
CIVITAI_COMMAND = "/opt/ComfyUI/.venv/bin/python -u -"


class Pod(Protocol):
    """What a session reads of gpunit's open session."""

    @property
    def image(self) -> str:
        """Return the image the pod booted."""
        ...

    @property
    def ssh(self) -> tuple[str, ...]:
        """Return the `ssh` argv that reaches the pod."""
        ...

    def port(self, remote: int) -> int:
        """Return the local port `remote` is forwarded to."""
        ...


# What `gpunit.session` takes and yields, as `isekai render` calls it: the
# repository, the environment, where its lines go, and the session's limit.
OpenSession = Callable[
    [Path, Mapping[str, str], Callable[[str], None], int], AbstractContextManager[Any]
]


def read_env(path: Path) -> dict[str, str]:
    """Return a `.env` file's `KEY=VALUE` lines as the shell reads them; none if absent.

    A leading `export ` and an unquoted ` #` comment are cut, quotes stripped, and
    an empty value left out, so it cannot blank a key the environment holds.
    e.g. `export RUNPOD_API_KEY="k" # mine` -> {"RUNPOD_API_KEY": "k"}
    """
    if not path.is_file():
        return {}
    pairs = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        text = line.strip().removeprefix("export ")
        if not text or text.startswith("#") or "=" not in text:
            continue
        key, value = text.split("=", 1)
        stripped = value.strip()
        close = stripped.find(stripped[:1], 1) if stripped[:1] in ('"', "'") else -1
        if close > 0:
            value = stripped[1:close]
        else:
            value = value.split(" #", 1)[0].strip()
        if value:
            pairs[key.strip()] = value
    return pairs


@dataclass(frozen=True)
class Bounds:
    """What `gpunit.toml` bounds, `None` where it sets none.

    A session's seconds, a card's hourly price, and the window volume's seconds.
    """

    ceiling_s: int
    max_hourly: float | None
    volume_ceiling_s: int | None


def bounds(cwd: Path) -> Bounds:
    """Return the bounds `cwd`'s `gpunit.toml` sets."""
    import gpunit

    spec = gpunit.load_spec(cwd / "gpunit.toml")
    return Bounds(spec.ceiling_s, spec.max_hourly, spec.volume_ceiling_s)


def open_session(
    cwd: Path, environ: Mapping[str, str], say: Callable[[str], None], limit_s: int
) -> AbstractContextManager[Any]:
    """Return gpunit's session on `cwd`'s `gpunit.toml`, stopping at `limit_s`.

    The limit is the pod's own stop, `GPUNIT_CEILING`; its lines go to `say`.
    """
    import gpunit

    spec = gpunit.load_spec(cwd / "gpunit.toml")
    limited = dataclasses.replace(spec, ceiling_s=limit_s)
    return gpunit.session(limited, environ=environ, cwd=cwd, say=say)


def answers(port: int) -> bool:
    """Return whether something on this machine already answers on `port`."""
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            return True
    except OSError:
        return False


def terminate() -> None:
    """Send this process `SIGTERM`; inside a session, gpunit tears down on it."""
    os.kill(os.getpid(), signal.SIGTERM)


@dataclass(frozen=True)
class Seams:
    """What a session reaches the outside world through; a test replaces any of them."""

    open_session: OpenSession = open_session
    # `None` reads this process's environment and the repository's `.env`.
    environ: Mapping[str, str] | None = None
    connect: Callable[[str], ComfyTransport] = ComfyClient
    busy: Callable[[int], bool] = answers
    kill: Callable[[], None] = terminate
    # `None` runs the watchdog at the session's limit.
    watchdog_s: float | None = None
    wait_s: float = WAIT_S
    poll_s: float = POLL_S
    codec: Codec = Ffmpeg()
    ssh_run: Callable[..., subprocess.CompletedProcess[bytes]] = subprocess.run
    retry_s: float = RETRY_S
    ask_link: Callable[[CivitaiFile, str], str] = ask_link


# Where each line of gpunit's output goes, without its newline.
Say = Callable[[str], None]


def _landed(
    ssh: Sequence[str],
    command: str,
    payload: bytes,
    say: Say,
    *,
    run: Callable[..., subprocess.CompletedProcess[bytes]],
    pause_s: float,
    what: str,
    hidden: Sequence[str] = (),
    final: int | None = None,
) -> str | None:
    """Return None once `command` on the pod exits 0 on `payload`, else the last reason.

    It is tried `LAND_TRIES` times, `pause_s` apart, saying each retry as `what`'s;
    an exit of `final` is not tried again.
    `run` is `subprocess.run`, which kills the child when the watchdog interrupts.
    Each line the pod writes reaches `say` with its printable characters alone and
    each of `hidden` in it as `<link>`, and no try waits for a password.
    """
    argv = [ssh[0], *"-o BatchMode=yes -o ConnectTimeout=10".split(), *ssh[1:]]
    reason = ""
    for tried in range(1, LAND_TRIES + 1):
        done = run(
            [*argv, command],
            input=payload,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
        )
        lines = (done.stdout or b"").decode(errors="replace").splitlines()
        for line in lines:
            shown = "".join(char for char in line if char.isprintable())
            for link in (each for each in hidden if each):
                shown = shown.replace(link, "<link>")
            say(shown)
        if done.returncode == 0:
            return None
        reason = f"exit {done.returncode}"
        if done.returncode == final:
            return reason
        if tried < LAND_TRIES:
            say(f"{what} did not land ({reason}); trying again")
            time.sleep(pause_s)
    return reason


def land_models(
    ssh: Sequence[str],
    manifest: bytes,
    say: Say,
    *,
    run: Callable[..., subprocess.CompletedProcess[bytes]],
    pause_s: float,
) -> None:
    """Land `manifest` on the pod through `ssh`; refuse after `LAND_TRIES` failed tries.

    The image's own fetcher lands it, by `LAND_SCRIPT`; `_landed` sends and retries.
    """
    what = "the video's models"
    reason = _landed(
        ssh, LAND_SCRIPT, manifest, say, run=run, pause_s=pause_s, what=what
    )
    if reason is not None:
        raise Refusal(
            f"{what} did not land on the pod in {LAND_TRIES} tries "
            f"({reason}); the session ends, and every video stays queued"
        )


def land_civitai(
    ssh: Sequence[str],
    payload: bytes,
    links: Sequence[str],
    say: Say,
    *,
    run: Callable[..., subprocess.CompletedProcess[bytes]],
    pause_s: float,
) -> None:
    """Land the Civitai files `payload` names through `ssh`; refuse after the last try.

    `payload` is `landing_input`'s, run by `CIVITAI_COMMAND`, so no link is on a
    command line; a line the pod writes says each of `links` as `<link>`, and the
    refusal names none.
    """
    what = "the Civitai files"
    reason = _landed(
        ssh,
        CIVITAI_COMMAND,
        payload,
        say,
        run=run,
        pause_s=pause_s,
        what=what,
        hidden=links,
        final=MISMATCH_EXIT,
    )
    if reason == f"exit {MISMATCH_EXIT}":
        raise Refusal(
            f"{what} landed on the pod with a digest or size that is not the "
            "manifest's; the session ends with nothing rendered; correct the entry "
            "in config/civitai_models.json, since rendering again is refused the same"
        )
    if reason is not None:
        raise Refusal(
            f"{what} did not land on the pod in {LAND_TRIES} tries ({reason}); "
            "the session ends with nothing rendered; render again, which asks for "
            "new links and lands them in a new session"
        )


# gpunit's documented line for a refusal, `<UTC> refused: <reason>`, for callers
# to parse; isekai's own `refused:` lines carry no time.
REFUSED = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z (refused: .+)$")


def refused_line(line: str) -> str | None:
    """Return gpunit's `refused: <reason>` in `line`, or None if it is not one.

    e.g. "2026-11-03T09:14:02Z refused: no card in 'gpus' was placed"
    -> "refused: no card in 'gpus' was placed"
    """
    found = REFUSED.match(line)
    return found[1] if found else None


@dataclass(frozen=True)
class GpunitExit:
    """A gpunit verb's exit code, and the last `refused:` line it wrote."""

    code: int
    refused: str | None = None


# gpunit's verb line after `gpunit`, and where its output is said -> its exit.
Gpunit = Callable[[Sequence[str], Say], GpunitExit]


def run_gpunit(argv: Sequence[str], say: Say, folder: Path = REPOSITORY) -> GpunitExit:
    """Run `gpunit <argv>` in `folder` on the repository's `.env`, saying each line.

    gpunit reads no `.env`, where the key lives, so it is handed one, less the
    Civitai key, which it never needs. It runs in
    its own session, so a Ctrl-C at the caller's terminal never cuts a create or
    a delete halfway. Its output is handed on line by line as it comes, so the
    caller decides how each line reads in its log. The exit carries the last
    `refused:` line gpunit wrote.
    """
    refused = None
    with subprocess.Popen(
        [sys.executable, "-m", "gpunit", *argv],
        cwd=folder,
        env=without_civitai_key(_dotenv()),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        start_new_session=True,
    ) as child:
        for raw in child.stdout or ():
            line = raw.removesuffix("\n")
            say(line)
            refused = refused_line(line) or refused
    return GpunitExit(child.returncode, refused)


@dataclass(frozen=True)
class Volume:
    """The window volume and gpunit's records, through gpunit's own verbs.

    Each returns gpunit's exit and its last refused line: 0 done, 1 refused or
    failed, 3 a lost create, 4 no card in stock, 5 no card fits.
    `records` is where gpunit keeps what it created, `.gpunit/` in its directory.
    """

    run: Gpunit = run_gpunit
    records: Path = REPOSITORY / ".gpunit"

    def up(self, say: Say) -> GpunitExit:
        """Open the window, or extend a live one, agreeing to its price."""
        return self.run(["volume", "up", "--yes"], say)

    def down(self, say: Say) -> GpunitExit:
        """Close the window."""
        return self.run(["volume", "down"], say)

    def status(self, say: Say) -> GpunitExit:
        """Ask gpunit what it holds; it sweeps a window past its end."""
        return self.run(["status", "--json"], say)


def video_volume() -> Volume:
    """Return the video project's window volume, through gpunit run in `video/`."""
    return Volume(
        run=functools.partial(run_gpunit, folder=VIDEO_PROJECT),
        records=VIDEO_PROJECT / ".gpunit",
    )


def _dotenv() -> dict[str, str]:
    """Return this process's environment with the repository's `.env` over it."""
    return os.environ | read_env(REPOSITORY / ".env")


def environ_of(seams: Seams) -> Mapping[str, str]:
    """Return the environment a session on `seams` is handed."""
    return _dotenv() if seams.environ is None else seams.environ


def keyed(seams: Seams) -> bool:
    """Return whether a session on `seams` would be handed a RunPod key."""
    return bool(environ_of(seams).get("RUNPOD_API_KEY"))


def civitai_key(seams: Seams) -> str | None:
    """Return the Civitai key a session on `seams` reads; None if absent or empty."""
    return environ_of(seams).get(KEY_NAME) or None


def without_civitai_key(environ: Mapping[str, str]) -> dict[str, str]:
    """Return `environ` without the Civitai key, which gpunit is never handed."""
    return {name: value for name, value in environ.items() if name != KEY_NAME}
