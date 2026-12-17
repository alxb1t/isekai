"""`isekai render --videos`: a session of its own that makes the queued videos.

Its pod is `video/gpunit.toml`'s, its ComfyUI on `VIDEO_PORT` here, so it runs beside
a render session. Its records, watchdog and teardown are the render's, through
`render.in_pod`; the video's models land over SSH once the endpoint answers.
"""

from isekai.boundary.comfy import ComfyTransport
from isekai.boundary.gpu import Pod, Seams, land_models
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import REPOSITORY
from isekai.interface.progress import Steps
from isekai.interface.render import PodBody, Records, in_pod
from isekai.interface.wiring import Wiring

# The folder gpunit runs in for a video session, holding its spec and its records.
VIDEO = REPOSITORY / "video"
# The local side of `video/gpunit.toml`'s port; a test holds the two equal.
VIDEO_PORT = 8189
# How a remedy names gpunit's commands for `video/gpunit.toml`.
VIDEO_GPUNIT = "uv run --directory video --env-file ../.env gpunit"
# The manifest the image's fetcher lands for a video session.
VIDEO_MODELS = REPOSITORY / "config" / "video_models.json"


def video_pod(
    *,
    limit: int,
    retry: str,
    body: PodBody,
    wired: Wiring,
    seams: Seams,
    steps: Steps,
    record: Records,
) -> int:
    """Return the exit of `body` on a video pod, run once the video's models landed.

    The models land after the endpoint answers and before the pod steps `ready`.
    When no try lands them the session ends, refused, naming `retry`.
    """

    def say(line: str) -> None:
        print(line, file=wired.err)

    def landed(session: Pod, client: ComfyTransport, server: str) -> bool:
        try:
            land_models(
                session.ssh,
                VIDEO_MODELS.read_bytes(),
                say,
                run=seams.ssh_run,
                pause_s=seams.retry_s,
            )
        except Refusal as refused:
            raise Refusal(f"{refused}; `{retry}` lands them in a new session") from None
        steps.step("pod", "ready")
        return body(session, client, server)

    return in_pod(
        VIDEO,
        limit=limit,
        gpunit_cli=VIDEO_GPUNIT,
        failed="a video failed; the collection's log names it",
        body=landed,
        wired=wired,
        seams=seams,
        steps=steps,
        record=record,
    )
