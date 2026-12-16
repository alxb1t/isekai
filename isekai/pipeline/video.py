"""A video's record, published beside the render it is made from, free and local.

A record takes the next number of its render's seed, and a number a concurrent request
took is chosen again.

Stdlib only at module scope.
"""

from pathlib import Path

from isekai.foundation.artifacts import VIDEO_FILE, VideoRecord, create
from isekai.foundation.run import VIDEO_RECORD, next_video, video_file


def publish(group: Path, seed: int, record: VideoRecord) -> tuple[int, Path]:
    """Create `record` as the next free video of `seed`; return its number and path.

    e.g. 42.video-1.json taken since it was chosen -> (2, 42.video-2.json)
    """
    body: VideoRecord = record
    while True:
        number = next_video(group, seed)
        path = video_file(group, seed, number, VIDEO_RECORD)
        try:
            create(path, VIDEO_FILE, body)
        except FileExistsError:
            continue
        return number, path
