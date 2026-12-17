"""Read a JSON config by the keys a build reads.

Stdlib and `refusal` only.
"""

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from isekai.foundation.refusal import Refusal


def read_keyed(path: Path, keys: Sequence[str]) -> Any:  # noqa: ANN401 -- the caller checks each value
    """Return the document at `path`, refusing a key outside `keys` or one missing."""
    return keyed(json.loads(path.read_text()), keys, path.name)


def keyed(document: Any, keys: Sequence[str], where: str) -> Any:  # noqa: ANN401 -- the caller checks each value
    """Return `document`, refusing a key outside `keys` or one missing in `where`."""
    unknown = sorted(key for key in document if key not in keys)
    if unknown:
        raise Refusal(
            f"{where} declares {', '.join(unknown)}, which this build does not "
            f"read; the keys it reads are {', '.join(keys)} -- correct the spelling"
        )
    missing = [key for key in keys if key not in document]
    if missing:
        raise Refusal(
            f"{where} declares no {', '.join(missing)}; add the key to {where}"
        )
    return document
