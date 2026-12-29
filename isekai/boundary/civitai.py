"""Civitai: the link this machine asks for each file a session lands, and the landing.

Civitai answers its download address with a redirect to a link that grants one
file. The redirect is taken and not followed, so the key reaches Civitai alone and
only the link crosses to a pod (D80), on the standard input `landing_input` writes.

Stdlib and `foundation` only.
"""

import http.client
import json
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Sequence
from email.message import Message
from typing import IO

from isekai.foundation.civitai import CivitaiFile
from isekai.foundation.refusal import Refusal

# The environment variable the key is read from, on this machine alone.
KEY_NAME = "CIVITAI_API_KEY"
DOWNLOAD = "https://civitai.com/api/download/models/{version}"
# The client both requests name: Civitai's storage refuses the standard library's own.
CLIENT = "isekai"
ASK_S = 30.0
# A link the pod reads as one line: none of these, and no control character.
UNSAFE = frozenset(" \"'\\")
# Hosts that serve Civitai's pages: a grant points at storage, never at these.
PAGE_HOSTS = frozenset({"civitai.com", "www.civitai.com"})


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Stop urllib from following a redirect, so the 307 reaches the caller."""

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: IO[bytes],
        code: int,
        msg: str,
        headers: Message,
        newurl: str,
    ) -> None:
        """Never produce a follow-up request."""
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def _no_grant(link: str, key: str) -> str | None:
    """Return why `link` is no grant a pod may be sent, or None when it is one."""
    parts = urllib.parse.urlsplit(link)
    if parts.scheme != "https" or not parts.netloc:
        return "is not https"
    if parts.hostname in PAGE_HOSTS:
        return "points at Civitai's own pages, so the key is likely not accepted"
    if key and key in link:
        return "holds the key"
    if any(char in UNSAFE or not char.isprintable() for char in link):
        return "holds a space, a quote, a backslash or a control character"
    return None


def ask_link(
    file: CivitaiFile, key: str, *, opener: urllib.request.OpenerDirector = OPENER
) -> str:
    """Return Civitai's link for `file`, refusing naming the file and never the key.

    One GET of the download address for the file's version, with the key as a
    bearer token; the 307's `Location` is the link.
    e.g. 307 to "https://b2.civitai.com/file/a.safetensors?grant=g" -> that link
    """
    request = urllib.request.Request(
        DOWNLOAD.format(version=file.version),
        headers={"Authorization": f"Bearer {key}", "User-Agent": CLIENT},
    )
    again = "render again, which asks once more and rents nothing first"
    try:
        with opener.open(request, timeout=ASK_S) as answer:
            status, link = answer.status, None
    except urllib.error.HTTPError as redirected:
        status, link = redirected.code, redirected.headers.get("Location")
        redirected.close()
    except (OSError, http.client.HTTPException) as unanswered:
        raise Refusal(
            f"Civitai did not answer the ask for {file.dest} "
            f"({type(unanswered).__name__}); {again}"
        ) from None
    if status in (401, 403):
        raise Refusal(
            f"Civitai refused the key for {file.dest} (status {status}); set "
            f"{KEY_NAME} in .env to a key of an account that may download it, then "
            "render again"
        )
    if status == 404:
        raise Refusal(
            f"Civitai no longer offers {file.dest} (status 404, version "
            f"{file.version}); a choice naming it cannot render until "
            "config/civitai_models.json declares a file Civitai offers"
        )
    if status != 307:
        raise Refusal(
            f"Civitai answered {status} to the ask for {file.dest}, not a link; {again}"
        )
    if not link:
        raise Refusal(f"Civitai gave no link for {file.dest} (status 307); {again}")
    if (why := _no_grant(link, key)) is not None:
        raise Refusal(
            f"Civitai's link for {file.dest} {why}, so no pod is sent it; {again}"
        )
    return link


def unkeyed(dests: Sequence[str]) -> str:
    """Return why a queue naming the Civitai files `dests` needs the key, and the fix.

    e.g. ("loras/a.safetensors",) -> "loras/a.safetensors comes from Civitai, …"
    """
    return (
        f"{dests[0]} comes from Civitai, which serves it only with a key, and "
        f"{KEY_NAME} is not set; set it in .env to a key from Civitai's account "
        "settings, then render again"
    )


# Where the pod's ComfyUI reads its models; a test lands in a scratch folder instead.
MODELS_ROOT = "/opt/ComfyUI/models"

# Run by the pod's Python after `ROOT`, `FILES` and `CLIENT`, with the standard
# library alone. It prints a file's destination and never its link (D80).
LANDING_SCRIPT = """
import hashlib
import os
import sys
import urllib.request

CHUNK = 1 << 20


def held(place, sha256, size):
    try:
        if os.path.getsize(place) != size:
            return False
        hashed = hashlib.sha256()
        with open(place, "rb") as kept:
            for block in iter(lambda: kept.read(CHUNK), b""):
                hashed.update(block)
    except OSError:
        return False
    return hashed.hexdigest() == sha256


def fetched(link, partial, sha256, size):
    hashed, read = hashlib.sha256(), 0
    named = urllib.request.Request(link, headers={"User-Agent": CLIENT})
    with urllib.request.urlopen(named, timeout=60) as answer:
        with open(partial, "wb") as out:
            for block in iter(lambda: answer.read(CHUNK), b""):
                hashed.update(block)
                read += len(block)
                out.write(block)
    if read < size:
        raise EOFError("short")  # a cut transfer, which may succeed again
    if read != size:
        return f"{read} bytes, not {size}"
    if hashed.hexdigest() != sha256:
        return "its digest is not the manifest's"
    return None


for dest, sha256, size, link in FILES:
    place = os.path.join(ROOT, dest)
    if held(place, sha256, size):
        print(f"{dest}: present")
        continue
    partial = place + ".partial"
    code = 2  # the bytes arrived and are not the manifest's: the same link will again
    try:
        os.makedirs(os.path.dirname(place), exist_ok=True)
        why = fetched(link, partial, sha256, size)
        if why is None:
            os.replace(partial, place)
    except Exception as failed:
        why, code = type(failed).__name__, 1  # a transfer that failed may succeed
    if why is None:
        print(f"{dest}: landed")
        continue
    if os.path.lexists(partial):
        os.remove(partial)
    print(f"{dest}: refused: {why}")
    sys.exit(code)
"""


def landing_input(root: str, rows: Sequence[tuple[CivitaiFile, str]]) -> str:
    """Return the pod's standard input: `ROOT`, `FILES`, `CLIENT`, then the script.

    `FILES` holds a line a file.
    A JSON string or whole number is a Python literal, so the script needs no parser.
    `CLIENT` is the name the script's requests carry, the one `ask_link` sends.
    e.g. ("/opt/ComfyUI/models", [(file, link)]) -> 'ROOT = "/opt/ComfyUI/models"',
         'FILES = [', '  ["loras/a.safetensors", "<sha256>", 10, "<link>"],', ']',
         'CLIENT = "isekai"', …
    """
    lines = [f"ROOT = {json.dumps(root)}", "FILES = ["]
    lines += [
        f"  {json.dumps([file.dest, file.sha256, file.bytes, link])},"
        for file, link in rows
    ]
    return "\n".join([*lines, "]", f"CLIENT = {json.dumps(CLIENT)}", LANDING_SCRIPT])
