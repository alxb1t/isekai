# the video backend · a minor · hard · 2026-12-16

**A finished render becomes a short, silent, looping video, queued free from the terminal and rendered in a session of its own.**

At 57f3af59, 2026-12-16.

## Facts

- An edit is a flat pinned directory, its request is free and local, and an edit with no image beside its record is pending (`docs/decisions.md:307-316`, `isekai/pipeline/edit.py:177-202`, `isekai/pipeline/edit.py:316-318` at `febb2c55`)
- A render session first checks all its free work, then opens one pod, renders, runs the pending edits and tears down (`isekai/interface/render.py:476-511`, `isekai/interface/render.py:569-635` at `febb2c55`)
- A pod is made only by `isekai render`, through gpunit, and one session runs at a time (`docs/decisions.md:791`, `docs/decisions.md:831`, `./THREAT_MODEL.md:42` at `febb2c55`)
- The session reads `gpunit.toml` from the folder it is given and keeps its records in that folder's `.gpunit/`, so a second folder is a second project, pod and volume (`isekai/boundary/gpu.py:80-91`, `isekai/boundary/gpu.py:190` at `febb2c55`)
- `isekai render` opens no volume: the operator or the app runs `gpunit volume up` and `volume down` around it (`docs/decisions.md:822-834` at `febb2c55`)
- The session's port is 8188 on both sides, and a port that already answers is refused (`isekai/interface/render.py:100-101`, `isekai/interface/render.py:513-517`, `./gpunit.toml:16` at `febb2c55`)
- The pod's start always fetches the image's own `config/models.json`, names no other manifest, and then serves (`isekai/boundary/pod_start.py:131-142`, `isekai/boundary/pod_start.py:259-294` at `febb2c55`)
- The fetcher in the image takes any manifest by path, and deletes nothing the manifest does not name (`isekai/boundary/provision.py:456-489`, `isekai/boundary/provision.py:563-582` at `febb2c55`)
- `pod_start.py`, `provision.py` and `config/models.json` are baked into the image, so an edit of one needs a rebuild and a metered proof (`config/image.json:5-13` at `febb2c55`)
- The volume holds exactly the manifest (`docs/decisions.md:767-785` at `febb2c55`)
- The endpoint's client uploads any bytes and returns the first file a graph lists; each request is bounded at 60 s (`isekai/boundary/comfy/client.py:27`, `isekai/boundary/comfy/prompt.py:49-77` at `febb2c55`)
- Nothing in the dependencies reads or writes h264 (`./pyproject.toml:43-51` at `febb2c55`)
- Dependencies are declared and pinned exactly; a system dependency refuses when missing (`docs/decisions.md:501-508`, `docs/decisions.md:510-515` at `febb2c55`)
- A delete has one owner, and deleting a render takes every edit of its seed (`isekai/foundation/discard.py:45-74`, `isekai/foundation/discard.py:165-174` at `febb2c55`)
- The app reads every `*.json` of a collection's `sessions/` as a render session, so a video session's record needs a folder of its own (`isekai/foundation/library.py:109-123`, `isekai/interface/render.py:530-543` at `febb2c55`)
- `isekai discard` refuses while a render session holds the run's root (`isekai/interface/verbs/drafts.py:70-78`, `docs/decisions.md:718-724` at `febb2c55`)
- The run view names an edit's files in a group; any other name there is unknown to it (`isekai/interface/run_view.py:269` at `febb2c55`)
- The estimate reads one time an image and one an edit, with a boot and a teardown (`isekai/interface/plan.py:127-155`, `config/render.json:1-8` at `febb2c55`)
- Each manifest is derived by a tool and stays byte-identical (`openspec/specs/model-provisioning/spec.md:294` at `febb2c55`)
- A minor delivers one feature; a new verb or run file makes this a minor (`./CONTRIBUTING.md:57-64` at `febb2c55`)
- The tattoo edit, the nearest version in kind, was one change of 7 phases, 54 files and 6 207 changed lines (`metrics/changes/0119-the-tattoo-edit.json:1` at `febb2c55`)

## The checks

- **Cards:** three in the pool, below the paydown line. `0190·S1` triggers when a change opens `isekai/foundation/discard.py`, which this one does (`.factory/debt/0190-S1.md:15` at `febb2c55`). `0159·S1` and `0160·R1` are the page's and do not trigger.
- **Metrics:** one watch, open debt cards at 10; the newest figure is 3 (`metrics/catalogue.toml:27-34`, `metrics/changes/0205-the-split-image.json:24` at `febb2c55`).
- **The ship line:** no open version, nothing queued.

## The prototype, measured 2026-12-16

Details in the prototype's findings, `video/findings.md` in the folder beside this one.

- Wan 2.2 I2V A14B with its 4-step LoRAs, the still as first and last frame, 80 frames at 16 fps, half the render's size: 210 to 248 s a clip on an RTX PRO 4500 (32 GB), peak 25.0 to 27.4 GB. A 24 GB card was never tried.
- The pod answered after 2:50 and 2:02 of the image path's models; Wan's 38.0 GB took 3:50 more. The session was 35 min, about $0.42.
- The colour match is numpy and Pillow on the Mac. The smoothing is RIFE 4.25 in ComfyUI core nodes at the pinned commit: 22 674 688 bytes, MIT.
- **Smoothing before the colour match works as well**, checked on the Mac on all three clips: brightness moves by 0.3 to 1.1 levels against 0.4 to 1.2, the loop's step falls from 1.55, 1.82 and 2.29 to 1.36, 1.62 and 2.09. The match then takes about 20 s a clip. By the figures only; nobody has compared the two by eye.
- Each prompt described its own still. **A general prompt, one that does not name what is in the picture, was never tried.**

## The design, read 2026-12-16

The operator's Claude Design handoff, journey J10, is `.data/video/design/design_handoff_video/` in the checkout's ignored data. What it asks of the backend:

- The screen writes the whole prompt: a fixed opening, one sentence about the still, the motion's text; the person may edit it. The request keeps the motion's name and whether the prompt was edited.
- A video is numbered per seed, whichever image it came from, and records that image.
- A failed video stays failed until the person queues it again; a video whose file is gone is told from one never made.
- One video can be taken out of a session and stay queued; a stopped session leaves the rest queued.
- The video session runs beside an image session, in a job slot of its own.

Where it and this plan differ, for the UI's version: it draws 16 fps and 80 frames, the video is 32 fps and 160; it keeps videos in `<collection>/videos/`, they sit beside the render (Q6); its 19 min and $0.23 are the prototype's card, and a quote is made at the price ceiling (D26).

## The recipe, whole

Everything the build needs is here: it can reach no model host, and it needs none. Copy the values as they stand.

### The model list, for `config/video_models.json`

In the form `tools/manifest.py` writes. `tools/derive_video_models.py` declares the two repositories, their revisions and
these files, and joins `make drift`; the build cannot run it, so the file is committed from the values below, and the
weekly drift check, which has the network, re-derives it. Both publishers are first-party packagers, so no entry needs an
alternate. Wan's models are Apache-2.0, RIFE's is MIT.

```json
{
  "pinned": "2026-12-16",
  "publishers": [
    "Comfy-Org"
  ],
  "entries": [
    {
      "dest": "diffusion_models/wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors",
      "sha256": "6122e79d55e0f235698d11d657f3b196c5273c830da00b2b013c5a048d5e6a42",
      "bytes": 14294742832,
      "sources": [
        "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/5df3a4a3ed0628002308022198249dbbbd045d09/split_files/diffusion_models/wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors"
      ]
    },
    {
      "dest": "diffusion_models/wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors",
      "sha256": "5471a457b6ac404202a5fbe6c11595a3d5641fc766b00f38763f72303fffc21e",
      "bytes": 14294742832,
      "sources": [
        "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/5df3a4a3ed0628002308022198249dbbbd045d09/split_files/diffusion_models/wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors"
      ]
    },
    {
      "dest": "frame_interpolation/rife_v4.25.safetensors",
      "sha256": "1505884b9bdae956795430d2a70f7e2317b2abd8f130f8cfdb35a5759f909481",
      "bytes": 22674688,
      "sources": [
        "https://huggingface.co/Comfy-Org/Frame-Interpolation/resolve/aa7009be4d1471ea0bac91d6fe4d7e4b637cbbfc/frame_interpolation/rife_v4.25.safetensors"
      ]
    },
    {
      "dest": "loras/wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors",
      "sha256": "d176c808d6fc461999b68e321efcb7501b20b8c3797523ed0df14f7d1deff11e",
      "bytes": 1226977424,
      "sources": [
        "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/5df3a4a3ed0628002308022198249dbbbd045d09/split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors"
      ]
    },
    {
      "dest": "loras/wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors",
      "sha256": "024f21de095bc8fad9809ded3e9e49a2e170dcf27075da8145ba7d60d8aab7f9",
      "bytes": 1226977424,
      "sources": [
        "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/5df3a4a3ed0628002308022198249dbbbd045d09/split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors"
      ]
    },
    {
      "dest": "text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors",
      "sha256": "c3355d30191f1f066b26d93fba017ae9809dce6c627dda5f6a66eaa651204f68",
      "bytes": 6735906897,
      "sources": [
        "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/5df3a4a3ed0628002308022198249dbbbd045d09/split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors"
      ]
    },
    {
      "dest": "vae/wan_2.1_vae.safetensors",
      "sha256": "2fc39d31359a4b0a64f55876d8ff7fa8d780956ae2cb13463b0223e15148976b",
      "bytes": 253815318,
      "sources": [
        "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/5df3a4a3ed0628002308022198249dbbbd045d09/split_files/vae/wan_2.1_vae.safetensors"
      ]
    }
  ]
}
```

### The graph, for `videos/loop-wan/graph.json`

Checked 2026-12-16 on a ComfyUI at the image's pinned commit: the whole graph is accepted, and from `decode` on it ran for
real, 160 frames at 32 a second. Wan and the smoothing have not yet run joined on a GPU.

A request patches `still` (the uploaded file), `half` and `loop` (`width`, `height`), `positive` (the prompt), both
samplers' `noise_seed`, and `save` (the prefix). Nothing else changes. The negative prompt is empty: at CFG 1 it has no
effect.

```json
{
  "high_unet": {"class_type": "UNETLoader", "inputs": {"unet_name": "wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors", "weight_dtype": "default"}},
  "high_lora": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["high_unet", 0], "lora_name": "wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors", "strength_model": 1.0}},
  "high_shift": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["high_lora", 0], "shift": 5.0}},
  "low_unet": {"class_type": "UNETLoader", "inputs": {"unet_name": "wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors", "weight_dtype": "default"}},
  "low_lora": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["low_unet", 0], "lora_name": "wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors", "strength_model": 1.0}},
  "low_shift": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["low_lora", 0], "shift": 5.0}},
  "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors", "type": "wan", "device": "default"}},
  "vae": {"class_type": "VAELoader", "inputs": {"vae_name": "wan_2.1_vae.safetensors"}},
  "positive": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": ""}},
  "negative": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": ""}},
  "still": {"class_type": "LoadImage", "inputs": {"image": "still.png"}},
  "half": {"class_type": "ImageScale", "inputs": {"image": ["still", 0], "upscale_method": "lanczos", "width": 768, "height": 1152, "crop": "disabled"}},
  "loop": {"class_type": "WanFirstLastFrameToVideo", "inputs": {"positive": ["positive", 0], "negative": ["negative", 0], "vae": ["vae", 0], "width": 768, "height": 1152, "batch_size": 1, "start_image": ["half", 0], "length": 81, "end_image": ["half", 0]}},
  "sample_high": {"class_type": "KSamplerAdvanced", "inputs": {"model": ["high_shift", 0], "add_noise": "enable", "noise_seed": 0, "steps": 4, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "positive": ["loop", 0], "negative": ["loop", 1], "latent_image": ["loop", 2], "start_at_step": 0, "end_at_step": 2, "return_with_leftover_noise": "enable"}},
  "sample_low": {"class_type": "KSamplerAdvanced", "inputs": {"model": ["low_shift", 0], "add_noise": "disable", "noise_seed": 0, "steps": 4, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "positive": ["loop", 0], "negative": ["loop", 1], "latent_image": ["sample_high", 0], "start_at_step": 2, "end_at_step": 10000, "return_with_leftover_noise": "disable"}},
  "decode": {"class_type": "VAEDecode", "inputs": {"samples": ["sample_low", 0], "vae": ["vae", 0]}},
  "unseamed": {"class_type": "ImageFromBatch", "inputs": {"image": ["decode", 0], "batch_index": 0, "length": 80}},
  "first": {"class_type": "ImageFromBatch", "inputs": {"image": ["unseamed", 0], "batch_index": 0, "length": 1}},
  "ring": {"class_type": "ImageBatch", "inputs": {"image1": ["unseamed", 0], "image2": ["first", 0]}},
  "rife": {"class_type": "FrameInterpolationModelLoader", "inputs": {"model_name": "rife_v4.25.safetensors"}},
  "double": {"class_type": "FrameInterpolate", "inputs": {"interp_model": ["rife", 0], "images": ["ring", 0], "multiplier": 2}},
  "kept": {"class_type": "ImageFromBatch", "inputs": {"image": ["double", 0], "batch_index": 0, "length": 160}},
  "video": {"class_type": "CreateVideo", "inputs": {"images": ["kept", 0], "fps": 32.0}},
  "save": {"class_type": "SaveVideo", "inputs": {"video": ["video", 0], "filename_prefix": "video", "format": "mp4", "format.codec": "h264", "format.codec.encoding": "re-encode", "format.codec.encoding.crf": 14.0}}
}
```

- **The size** is exactly half the source's, each side a multiple of 16; the graph scales it, so the upload is the image
  whole, its metadata stripped.
- **81 frames, the last dropped:** the still is first and last frame, so the last is the first's twin. **The first frame
  goes after the last before the doubling** and leaves after it, so the loop's turn gets its own frame in between.
- **One wait:** up to 1 800 s a video. The longest seen was 248 s without the smoothing.

### The finish, on the Mac

Read the clip's 160 frames as RGB, match them to the source scaled to the clip's size by lanczos, close the loop, and
encode h264 with `libx264`, CRF 14, `yuv420p`, 32 fps, no sound. The clip is read with
`ffmpeg -v error -i <clip> -f rawvideo -pix_fmt rgb24 -` and written from the same raw form on its standard input. The
method, as it ran, about 20 s a clip:

```python
# Levels of a channel the curve is read at, and the fewest pixels a level needs.
BINS = 32
ENOUGH = 200
# A pixel further than this from the fitted curve is taken to have moved.
MOVED = 12.0
ROUNDS = 4
# The local pass: worked at a quarter size, its blur's reach in those pixels.
SHRINK = 4
REACH = 8
# Frames at the end that fade into the first, at 32 a second.
FADE = 12


def curve(frame: np.ndarray, still: np.ndarray) -> np.ndarray:
    """Return the 256-entry table taking one channel of `frame` to `still`'s levels."""
    levels = np.arange(256, dtype=np.float64)
    table = levels + np.median(still - frame)
    for _ in range(ROUNDS):
        kept = np.abs(table[frame.astype(np.intp)] - still) < MOVED
        into = (frame[kept] * BINS / 256).astype(np.intp)
        count = np.bincount(into, minlength=BINS)
        seen = count >= ENOUGH
        if seen.sum() < 2:
            return table
        at = np.bincount(into, frame[kept], BINS)[seen] / count[seen]
        shift = np.bincount(into, (still - frame)[kept], BINS)[seen] / count[seen]
        # Past the levels seen, the nearest one's shift holds.
        table = levels + np.interp(levels, at, shift)
    return table


def blur(plane: np.ndarray) -> np.ndarray:
    """Return `plane` box-blurred three times over, near a Gaussian, edges held."""
    width = 2 * REACH + 1
    for _ in range(3):
        for axis in (0, 1):
            ends = [(0, 0)] * plane.ndim
            ends[axis] = (REACH + 1, REACH)
            total = np.cumsum(np.pad(plane, ends, mode="edge"), axis=axis)
            size = total.shape[axis]
            high = np.take(total, range(width, size), axis=axis)
            low = np.take(total, range(size - width), axis=axis)
            plane = (high - low) / width
    return plane


def shrink(image: np.ndarray) -> np.ndarray:
    """Return `image` averaged over blocks of `SHRINK` pixels a side."""
    height, width, channels = image.shape
    blocks = image.reshape(height // SHRINK, SHRINK, width // SHRINK, SHRINK, channels)
    return blocks.mean((1, 3))


def settle(frame: np.ndarray, still: np.ndarray) -> np.ndarray:
    """Return `frame` with the wide differences from `still` taken off in place."""
    left = shrink(still) - shrink(frame)
    stayed = (np.abs(left).max(-1, keepdims=True) < 2 * MOVED).astype(np.float64)
    # Where everything near has moved the weight is small, and so is the correction.
    offset = blur(left * stayed) / (blur(stayed) + 0.05)
    height, width = frame.shape[:2]
    wide = [
        np.asarray(
            Image.fromarray(offset[..., channel].astype(np.float32)).resize(
                (width, height), Image.Resampling.BICUBIC
            )
        )
        for channel in range(3)
    ]
    return frame + np.stack(wide, axis=-1)


def close(frames: np.ndarray) -> np.ndarray:
    """Return `frames` with the last `FADE` fading into the first."""
    closed = frames.copy()
    first = frames[0].astype(np.float64)
    for index in range(1, FADE + 1):
        share = (FADE + 1 - index) / (FADE + 1)
        closed[-index] = np.rint(frames[-index] * (1 - share) + first * share)
    return closed


def match(frames: np.ndarray, still: np.ndarray) -> np.ndarray:
    """Return `frames` with each one's channels taken to `still`'s colours."""
    whole = still.astype(np.float64)
    target = whole[::2, ::2]
    matched = np.empty_like(frames)
    for index, frame in enumerate(frames):
        sample = frame[::2, ::2].astype(np.float64)
        level = np.empty_like(whole)
        for channel in range(3):
            table = curve(sample[..., channel].ravel(), target[..., channel].ravel())
            level[..., channel] = table[frame[..., channel]]
        matched[index] = np.clip(np.rint(settle(level, whole)), 0, 255)
    return matched
```

`close(match(frames, still))` is the finished video.

### The pod, for `video/gpunit.toml`

Project `isekai-video`; the image's reference and digest the root `gpunit.toml`'s, held equal by the same test. Cards, in
order: `NVIDIA RTX PRO 4500 Blackwell`, `NVIDIA A40`, `NVIDIA RTX A6000`, `NVIDIA RTX 6000 Ada Generation`. `vram_gb` 32,
`ram_gb` 48, `cuda` 12.8, `disk_gb` 30, `timeout` 900, `max_hourly` 1.10, `ceiling` 2h, `volume_gb` 70, `volume_ceiling`
4h, `ports` one table, remote 8188 and local 8189. Only the first card has run it.

### The models, landed over SSH

Once ComfyUI answers, the session runs the image's own fetcher through gpunit's `Session.ssh`, the manifest on standard
input, up to three tries 15 s apart. The Python is named whole: an SSH session does not carry the image's `PATH`.

```sh
set -e
cat > /opt/isekai/video_models.json
/opt/ComfyUI/.venv/bin/python -u /opt/isekai/isekai/boundary/provision.py \
  fetch --models-dir /opt/ComfyUI/models /opt/isekai/video_models.json
```

## Decisions

| # | decision | the reason that settled it |
|---|---|---|
| S1 | Wan 2.2, the fast render; no sound, no action, a loop | the operator's, over the prototype |
| S2 | a network volume and a GPU apart from the image path's, its models fetched on demand | the operator's |
| S3 | colour match and loop blend, then 32 frames a second, are part of every video | the operator approved the corrected and smoothed clips |
| S4 | the second prototype session is skipped; motions are judged in the app | the operator's, 2026-12-16 |
| S5 | the backend first, the UI in a version after it, once its design is refined | the operator's |
| Q1 | `isekai render --videos <runs>…` renders the queued videos alone, on a pod and volume of their own; the operator opens and closes the volume, as for images | a pod stays made only by `isekai render` (D28), and the session's log, watchdog and teardown are reused |
| Q2 | Wan's manifest goes over SSH after the boot and the image's own fetcher lands it; no image rebuild | the prototype did exactly this; a rebuild and its proof cost more than the 2 minutes of image models |
| Q3 | Wan and the smoothing run in one graph on the pod; the colour match and the loop's blend run last, on the Mac | the order is free by measure, and one trip to the pod is enough |
| Q4 | the Mac's `ffmpeg` reads and writes h264, a system dependency as Ollama and node are: missing, or without `libx264`, the session refuses before it rents, naming `brew install ffmpeg` | the operator has it installed; D23 is the precedent; no package is added |
| Q5 | the request takes the whole prompt, with the motion's name kept as a label; the list of motions and the sentence about the still belong to the UI's version | the operator: the motions come from the UI; the design writes the prompt there |
| Q6 | `<seed>.video-<k>.mp4` and its record beside the render, `k` per seed, several a render, made from the render or a baked edit, deleted with its source | an edit's rule (D51, D50); no delete leaves a likeness behind |
| Q7 | one image session and one video session may run at once, the video's on its own local port; D36's *one session at a time* becomes one of each kind | the operator's; the design draws both |
| Q8 | cards of 32 GB and up, at most $1.10 an hour | clips peaked at 25.0 to 27.4 GB, and no 24 GB card was tried |
| Q9 | two minors: the request, then the session | one diff would be too large to review; the edit was 6 207 lines |
| Q10 | a video that fails on the pod stays failed, with its reason in its record, until `isekai video --again <video>` queues it; no session takes it by itself | the paid stage is never retried on its own (D21); the design draws it so |
| Q11 | the pod's clip is written as `<seed>.video-<k>.raw.mp4` before anything touches it, and deleted once the finished video is written; a session that finds one finishes it without renting | a fault on the Mac must not cost a paid clip |
| Q12 | `video/gpunit.toml`: ceiling 2 h, volume 70 GB for 4 h. The estimate is boot 480 s, models 360 s, each video its recorded median and never below 360 s, teardown 120 s; the limit is 1.5 times it. The models always count | 2 videos: 28 min, limit 42 min, about $0.52, at most $0.77. The ceiling: about 10 videos, at most $2.21. A bound that never runs short is worth a quote a little high |
| Q13 | a video, or an image with videos, cannot be deleted, and no approval cancelled, while a video session holds its run's root | as beside a live render (D74) |
| Q14 | the card `0190·S1` stays open | low priority, and its fix is a design of its own |
| Q15 | five phases each, none metered | the operator's first session, after the release, is the first proof of Wan and the smoothing in one graph |
| P1 | the recipe is one flat directory pinned by its digest, `videos/loop-wan/`, holding `video.json` and `graph.json`; its models are `config/video_models.json`, derived by a tool as the others are | an edit's pattern (D51); `config/models.json` is frozen into the image, so the video's models need a manifest of their own |
| P2 | `isekai video <image> --prompt <text>`, with `--motion <name>`, `--edited` and `--seed`; `isekai discard <video>` takes back or deletes one; `render --videos` takes `--without <video>` | what the design's screens ask for, each a verb the app can run |
| P3 | a request refuses an empty prompt, an edit with no image yet, a size whose half is no multiple of 16, and the same image, prompt and seed as another video | each would waste a paid clip; the last is the design's |
| P4 | the record keeps the source and its digest, the recipe and its digest, size, prompt, motion, edited, seed, the outcome, the graph's digest, the runtime, the seconds and when | every artifact records what shaped it; *failed*, *queued* and *its file is gone* are told apart by the outcome |
| P5 | a video session's record is in `<collection>/video-sessions/`, the same form as a render's | the shipped app reads all of `sessions/` as renders |
| P6 | the pod's port 8188 is 8189 on the Mac for a video session | two tunnels cannot share one port |
| P7 | the suite never runs `ffmpeg`: the reader and the writer are passed in, and the colour match is tested on arrays | the suite is offline and deterministic, and CI has no `ffmpeg` installed for it |
| M1 | the models in *For the cut*, `decide: recommended` | the last version's, with a stronger builder for the session's hard phases, which spend money |
| C1 | decided by the cutter: a video session locks each runs root's `video-sessions/hold.lock` from before it finds its videos until it ends | a delete during a free finish would be followed by the written video, a likeness left behind |
| C2 | decided by the cutter: every scenario of the video delta is bound by a named task | a key only an open change adds is not demanded until release, so an unbound one would surface late |
| C3 | decided by the cutter: the raw clip is written atomically | a truncated raw clip would read as a paid one and stop every later session |
| C4 | decided by the cutter: a failed free finish rents nothing, is a scenario of the delta, and names `--without` before the delete of the raw file | the fault may be the Mac's, and the clip is paid for |
| C5 | decided by the cutter: finishing refuses a clip of fewer than 13 frames | the loop's blend would fail with an error nothing catches |
| C6 | decided by the cutter: a video session's record counts its videos as a render's counts images, and each made video is one image line | one form keeps one reader, and two readings of it would differ |
| C7 | decided by the cutter: the session's lock refuses on a filesystem with no locks | a free finish with no hold could be followed by a delete and then write the video |
| C8 | decided by the cutter: the progress total counts the videos to finish and to make, and a free finish prints a line no record holds | a total of the pod's videos alone would be passed by the count |

## Dependencies

None.

## Phases

**video-request**

1  the recipe, its digest pinned, and its model list, derived and bound to the graph · moderate
2  a video's file names, its record and the run view that knows them · moderate
3  `isekai video`: the request, its refusals and `--again`, free and local · hard
4  the delete: a video alone, and every video of a render or an edit that goes · hard
5  the documents: the decision, the modules, how to make a video · moderate

**video-session**

1  `ffmpeg` checked, read and written; the colour match and the loop's blend · hard
2  `video/gpunit.toml`, a session on it, and the models landed over SSH · hard
3  one video made: the still scaled, the graph run, the clip kept raw, then finished or failed · hard
4  `render --videos`: the free pass, the quote, the limit, the records, the steps, `--without`, the guards on a delete · hard
5  the documents: D26, D27 and D36 amended, the threat model, the operator's pages · moderate

## Not in this

- The app: no button, dialog, job slot or player, no list of motions and no sentence about the still. That is the version after, from the design.
- An image rebuild.
- Sound, length, frame rate or size controls; upscaling; MiniMax H3.

## For the cut

1. **video-request** · minor · after: none · beside: none · debt: none · decide: recommended
   - models: build claude-sonnet-5-5 high · converge claude-sonnet-5-5 high · release claude-sonnet-5-5 high · cut claude-sonnet-5-5 high · build-close claude-sonnet-5-5 high · conformance claude-sonnet-5-5 high · adversarial claude-opus-5-5 high · fix claude-sonnet-5-5 medium
   - **Acceptance:** `make gate` exits 0 and `openspec validate <id> --strict` passes at every phase; phase 1 `uv run pytest tests/test_video.py -k "recipe or manifest"` passes and `git diff --exit-code main -- config/models.json config/image.json` exits 0; phase 2 `uv run pytest tests/test_video.py tests/test_run_view.py -k video` passes; phase 3 `uv run pytest tests/test_video.py -k request` passes; phase 4 `uv run pytest tests/test_video.py -k discard` passes; phase 5 `git grep -n "isekai video" -- docs/decisions.md` prints a line.
2. **video-session** · minor · after: video-request · beside: none · debt: none · decide: recommended
   - models: build claude-opus-5-5 high · converge claude-sonnet-5-5 high · release claude-sonnet-5-5 high · cut claude-sonnet-5-5 high · build-moderate claude-sonnet-5-5 high · build-close claude-sonnet-5-5 high · conformance claude-sonnet-5-5 high · adversarial claude-opus-5-5 high · fix claude-sonnet-5-5 medium
   - **Acceptance:** `make gate` exits 0 and `openspec validate <id> --strict` passes at every phase; phase 1 `uv run pytest tests/test_video_finish.py` passes; phase 2 `uv run pytest tests/test_video_session.py -k "spec or models"` passes and `git diff --exit-code main -- Dockerfile config/image.json config/models.json isekai/boundary/pod_start.py isekai/boundary/provision.py` exits 0; phase 3 `uv run pytest tests/test_video_session.py -k "made or failed or raw"` passes; phase 4 `uv run pytest tests/test_video_session.py tests/test_render.py` passes; phase 5 `git grep -n "render --videos" -- docs/decisions.md THREAT_MODEL.md` prints a line.

Cut 2026-12-16 as 0206-video-request at a1c3a65d.
