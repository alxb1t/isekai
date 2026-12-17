## MODIFIED Requirements

### Requirement: A video session has a pod and a volume of its own

The system SHALL open a video session from `video/gpunit.toml`, a project of its own on the image `gpunit.toml` names:
cards of at least 32 GB, a host of at least 48 GB, CUDA 12.8, at most $1.10 an hour, a ceiling of two hours inside a
four-hour window over a 70 GB volume, and the pod's port 8188 on 8189 here. It SHALL set no telemetry switch, open no
volume, refuse a port 8189 that answers before anything is rented, close on every way out and end at its limit.

The video's models and cards are not the image's, and a video session runs beside an image session, so each needs a
pod, a volume and a port of its own. The operator opens and closes the volume, or the app around the session it runs,
as for images.

#### Scenario: the spec states the pod
- **Key:** `video:pod:the-spec-states-the-pod`
- **Layers:** unit
- **WHEN** `video/gpunit.toml` is read
- **THEN** it names the project, cards, floors, price, window and ports above
- **AND** its image is `gpunit.toml`'s, and it sets no telemetry switch

#### Scenario: the ceiling ends inside the window
- **Key:** `video:pod:the-ceiling-ends-inside-the-window`
- **Layers:** unit
- **WHEN** `video/gpunit.toml` is read
- **THEN** its ceiling is at most three hours, and with its timeout is shorter than its volume ceiling

#### Scenario: a busy port is refused
- **Key:** `video:pod:a-busy-port-is-refused`
- **Layers:** unit
- **WHEN** something already answers on 8189
- **THEN** the session is refused before anything is finished or rented

#### Scenario: every exit closes the session
- **Key:** `video:pod:every-exit-closes-the-session`
- **Layers:** unit
- **WHEN** the endpoint never answers, or the limit passes inside the session
- **THEN** the session's block is left and the session closes
- **AND** every video it did not take stays queued

### Requirement: A video session writes its record apart from a render's

The system SHALL write each collection's video session to `<collection>/video-sessions/`, in the form of a render
session's record and with its lock, id and log rules, each image entry naming the run, flow, version and seed of a
made video. Under `--progress json` it SHALL report the steps and lines a render session does, a `models` step from the
endpoint's answer until the models are landed, and on each video's line its number; a video the endpoint or the finish
leaves unmade SHALL have a line too, before the endpoint is asked again, reading `failed` with why, and no record entry.

The app reads every record of `sessions/` as a render, so a video session's record there would be read wrongly. One
form means one reader for both. A video that failed says so on standard error alone without its line, and whoever draws
the session would take it for running.

#### Scenario: the record is written apart
- **Key:** `video:record:written-apart`
- **Layers:** unit
- **WHEN** a video session makes a video
- **THEN** `video-sessions/` holds its record with that video and the outcome `done`
- **AND** `sessions/` gains no file

#### Scenario: progress is reported
- **Key:** `video:record:progress-is-reported`
- **Layers:** unit
- **WHEN** a video session runs under `--progress json`
- **THEN** standard output carries the pod's, models' and teardown's steps
- **AND** a line per video made, naming its number

#### Scenario: an unmade video is reported
- **Key:** `video:record:an-unmade-video-is-reported`
- **Layers:** unit
- **WHEN** one video of a session under `--progress json` is not made and the next is
- **THEN** the first has a line reading `failed` with why, counted before the second's
- **AND** the record holds the second alone
