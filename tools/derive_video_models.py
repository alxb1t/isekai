"""Re-derive `config/video_models.json` -- the models a video's clip is made with.

Run it from the repository root:

    uv run python -m tools.derive_video_models

It rewrites `config/video_models.json` in place; re-running leaves it
byte-identical, and `git diff --exit-code config/video_models.json` is the check.

**A manifest of its own, because the pod image holds `config/models.json`.** A
model declared there costs a rebuild of the image and a metered proof.
"""

from pathlib import Path

from tools.manifest import (
    Manifest,
    ManifestEntry,
    Source,
    Spec,
    entry_for,
    write,
)

MANIFEST_PATH = Path(__file__).resolve().parent.parent / "config" / "video_models.json"

# The date the revisions below were taken. Moving a revision means moving this.
PINNED = "2026-12-16"

# A first-party packager of both repositories, so no entry needs an alternate.
PUBLISHERS = ("Comfy-Org",)

WAN_REPOSITORY = "Comfy-Org/Wan_2.2_ComfyUI_Repackaged"
WAN_REVISION = "5df3a4a3ed0628002308022198249dbbbd045d09"

SMOOTH_REPOSITORY = "Comfy-Org/Frame-Interpolation"
SMOOTH_REVISION = "aa7009be4d1471ea0bac91d6fe4d7e4b637cbbfc"


def _wan(dest: str) -> Spec:
    """Return the spec of a Wan file, stored under `split_files/` at its `dest`."""
    return Spec(dest, (Source(WAN_REPOSITORY, WAN_REVISION, f"split_files/{dest}"),))


RIFE = "frame_interpolation/rife_v4.25.safetensors"

SPECS: tuple[Spec, ...] = (
    _wan("diffusion_models/wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors"),
    _wan("diffusion_models/wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors"),
    Spec(RIFE, (Source(SMOOTH_REPOSITORY, SMOOTH_REVISION, RIFE),)),
    _wan("loras/wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors"),
    _wan("loras/wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors"),
    _wan("text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors"),
    _wan("vae/wan_2.1_vae.safetensors"),
)


def derive() -> Manifest:
    """Build the manifest, each file by its published digest."""
    entries: list[ManifestEntry] = [entry_for(spec) for spec in SPECS]
    return {"pinned": PINNED, "publishers": list(PUBLISHERS), "entries": entries}


def main() -> None:
    """Derive the video's manifest and write it to `config/video_models.json`."""
    write(derive(), MANIFEST_PATH)


if __name__ == "__main__":
    main()
