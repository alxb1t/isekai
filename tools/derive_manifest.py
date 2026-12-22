"""Re-derive `config/models.json` from the authored source spec below.

The manifest is *derived*, never transcribed, and that holds for every entry
without exception. Hugging Face publishes each LFS object's SHA-256 as its object
id, so every mirrored digest comes out of the `paths-info` API rather than out of
a human reading a web page; and the base checkpoint -- the one artifact no
publisher hosts, where the digest is not a check on the transfer but the whole
trust root -- comes out of Civitai's own model-version record for the same
reason. An upgrade is a revision bump plus a re-run, not fifteen manual lookups.

Run it from the repository root:

    uv run python -m tools.derive_manifest

It rewrites `config/models.json` in place. Re-running without editing the spec
must leave the file byte-identical -- `git diff --exit-code config/models.json`
is the check, and it is why `PINNED` is a constant here rather than today's date.

Revisions are data in this file, not resolved from a branch at run time. Resolving
`main` would make the tool's output depend on the day it ran, which is the exact
property the pins exist to remove.

What is left here is this manifest's *spec*: what to pin, and the one publisher
record the mirrors are held against. The entry types, both digest strategies and
the writer live in `tools/manifest.py`, shared with the two sibling derivers.
"""

import json
import re
import urllib.request
from typing import Any

from isekai.boundary.provision import MANIFEST_PATH
from tools.manifest import (
    USER_AGENT,
    Manifest,
    ManifestEntry,
    Source,
    Spec,
    digest_of_url,
    entry_for,
    write,
)

# The date the revisions below were taken. Bumping a revision means bumping this.
PINNED = "2026-09-05"

# A lowercase SHA-256 in full, matched case-insensitively because Civitai serves
# its own uppercase. Spelled here rather than imported: this script is operator
# tooling and is not on the runtime's import graph.
DIGEST_PATTERN = re.compile(r"[0-9a-fA-F]{64}")

# Hugging Face orgs that publish the artifact they serve. A primary source outside
# this set is a mirror, and a mirror must declare an alternate: the digest makes
# any host interchangeable, so a second one adds availability without adding trust.
PUBLISHERS = (
    "InstantX",
    "xinsir",
)


# --- the authored spec: destinations, and where each one's bytes come from ---

# WAI-illustrious-SDXL v17.0 (Civitai model 827184, version 2883731). The model is
# published on Civitai and has no first-party Hugging Face repo, so every source below
# is a mirror and the digest is the acceptance test.
#
# That digest is *fetched*, not typed. A constant here, copied by a human into three
# files that then compare against each other, would cross-check the copying and not
# the value, in the one entry where the digest is not merely a check on the transfer
# but the whole trust root. Civitai publishes it per version, so it joins every other
# digest in this file and the human stays out of the loop.
#
# The residual is stated: Civitai is the trust root, it publishes no signature, and
# WAI has no first-party host. The digest is computed by the platform after upload,
# so it is an independent cross-check of the mirrors rather than an attestation by
# the author. The byte count discriminates nothing on its own:
# every published WAI version reports the same one.
WAI_VERSION_ID = 2883731
WAI_FILE = "waiIllustriousSDXL_v170.safetensors"
# The name Civitai serves the same bytes under, renamed upstream from WAI_FILE.
WAI_CIVITAI_FILE = "WAI-Nsfw-Illustrious-17.safetensors"
WAI_DEST = f"checkpoints/{WAI_FILE}"

# From the sibling project, which pins the same repo and the same files.
INSTANTID = "57b32dfee076092ad2930c71fd6d439c2c3b1820"
ANTELOPE = "ba0c3e10f4548361eb9a63265d87ce1140ab5a05"
ANTELOPE_ALT = "397cafa6d8310e96e302e96528c20a4c92a884f2"
OPENPOSE = "23f966cd5cfdd3f7729c903e243d87152162d2b7"
PROMAX = "801a4a3fa3d4c936f4feea95b98607bc6726f80c"
DWPOSE = "1a7144101628d69ee7a3768d1ee3a094070dc388"
YOLOX_ALT = "a124b32c3b7c5cebda1c7cd96178f0f9d2050125"
DWPOSE_TS = "359d662a9b33b73f6d0f21732baf8845f17bb4be"
DWPOSE_TS_ALT = "31098820c4d5d126b92e28517380ea1b088f8d53"

# R-ESRGAN 4x+ Anime6B, the hires pass's upscaler, and the second artifact here
# whose publisher hosts no Hugging Face repo. It is worse off than the base
# checkpoint: Civitai publishes a digest per model version, and this release
# predates GitHub's asset-digest field entirely, so there is no published record
# to read at all.
#
# So the trust root is the publisher's own *bytes*, fetched and hashed. That is
# 17 MiB on a tool a human runs by hand, and it keeps the rule this file opens
# with -- derived, never transcribed -- rather than admitting one typed constant
# for the one artifact where a typed constant would be least checkable.
#
# Every source below is therefore a mirror, and all four are cross-checked
# against that digest by `entry_for`.
UPSCALER_FILE = "RealESRGAN_x4plus_anime_6B.pth"
UPSCALER_DEST = f"upscale_models/{UPSCALER_FILE}"
UPSCALER_RELEASE = (
    f"https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.2.4/{UPSCALER_FILE}"
)

# Generous against the artifact's 17.1 MiB, and small enough that a spec pointing
# this strategy at a checkpoint fails instead of downloading one.
UPSCALER_CAP_BYTES = 32 << 20

ESRGAN_XIMSO = "cc64fe8cc1e0c3a232d86f7cfbda6f67e5b865ec"
ESRGAN_GEMASAI = "3bc7e46fe5752d8703fc1ec410cada4fd1c7230e"
ESRGAN_COM_ADM = "b3490c4cf451dc50eff73aebaf31825456318f7c"
ESRGAN_RYOUKO = "58f7a1b546bfe84cd2119c8716d79d7317fef921"

# The gothic flow's two LoRAs. Each has two Hugging Face mirrors; Civitai publishes
# the digest each one equals, so the entries below hold both against it.
MORIIMEE_FILE = "MoriiMee_Gothic_Realistic.safetensors"
MORIIMEE_LYLIA = "4bd02435332c3f959008a1e47505618ef6a8b74d"
MORIIMEE_MUSTAFAC5 = "cada9cc4cb8ad9878174a04f289b595f04e7782f"
SINOZICK_FILE = "Sinozick_Style.safetensors"
SINOZICK_LYLIA = "1fb5f66b6223200b2edd1761861e4c75914e06e9"
SINOZICK_SYTCS = "61eb90253b92323956de4c826762fb6589143837"

# The pixel flow's checkpoint. Two Hugging Face mirrors; Civitai publishes the digest
# both equal.
NOVA_FILE = "novaPixelsXL_v30.safetensors"
NOVA_PUBLIKEY = "5fd8ac235cb97b49cf1a9267d53070d5d54d6dfd"
NOVA_ARCHIVE = "525ee82f917b8197f68f081fef7a33daed24fd9c"

ANTELOPE_FILES = (
    "1k3d68.onnx",
    "2d106det.onnx",
    "genderage.onnx",
    "glintr100.onnx",
    "scrfd_10g_bnkps.onnx",
)

SPECS: tuple[Spec, ...] = (
    # Primary first, then the byte-identical mirrors the fallback walks in order.
    Spec(
        WAI_DEST,
        (
            Source(
                "LyliaEngine/waiIllustriousSDXL_v170",
                "5ef4e2da7173a160ad04aebcaa2fdcd6d20ed792",
                WAI_FILE,
            ),
            Source(
                "frankjoshua/waiIllustriousSDXL_v170",
                "9303ce49345822823717889e3677b6ffd43fc6a9",
                WAI_FILE,
            ),
            Source(
                "zhenshipo/waiIllustriousSDXL_v170",
                "81274954afbade01cfbbb68008dfe84fc9e6adb2",
                WAI_FILE,
            ),
            Source(
                "hiusduh/waiIllustriousSDXL_v170",
                "3e2d67a43d078b1860fbc80984235906b1823101",
                WAI_FILE,
            ),
            Source(
                "yufusoft/WAI-illustrious-SDXL",
                "921c723bf2d4e7350f80a362c9de8a23c1377fc9",
                WAI_FILE,
            ),
            Source(
                "zhuhai1234/waiIllustriousSDXL-dimo",
                "606eb271fcd4ff213272f0e1a1c4bcdaf4d19475",
                WAI_FILE,
            ),
        ),
        None,  # filled from Civitai below; see `derive`
    ),
    Spec(
        "instantid/ip-adapter.bin",
        (Source("InstantX/InstantID", INSTANTID, "ip-adapter.bin"),),
    ),
    Spec(
        "controlnet/instantid/diffusion_pytorch_model.safetensors",
        (
            Source(
                "InstantX/InstantID",
                INSTANTID,
                "ControlNetModel/diffusion_pytorch_model.safetensors",
            ),
        ),
    ),
    *(
        Spec(
            f"insightface/models/antelopev2/{name}",
            (
                Source("DIAMONIK7777/antelopev2", ANTELOPE, name),
                Source(
                    "MonsterMMORPG/InstantID_Models",
                    ANTELOPE_ALT,
                    f"models/antelopev2/{name}",
                ),
            ),
        )
        for name in ANTELOPE_FILES
    ),
    Spec(
        "controlnet/openpose/diffusion_pytorch_model.safetensors",
        (
            Source(
                "xinsir/controlnet-openpose-sdxl-1.0",
                OPENPOSE,
                "diffusion_pytorch_model.safetensors",
            ),
        ),
    ),
    Spec(
        "controlnet/union-promax/diffusion_pytorch_model_promax.safetensors",
        (
            Source(
                "xinsir/controlnet-union-sdxl-1.0",
                PROMAX,
                "diffusion_pytorch_model_promax.safetensors",
            ),
        ),
    ),
    # The two annotator checkpoints `DWPreprocessor` would otherwise fetch for
    # itself, onto container disk, mid-render. The layout under the redirect is
    # the pack's own: <AUX_ANNOTATOR_CKPTS_PATH>/<repo>/<path>.
    Spec(
        "annotator_ckpts/yzd-v/DWPose/yolox_l.onnx",
        (
            Source("yzd-v/DWPose", DWPOSE, "yolox_l.onnx"),
            Source("hr16/yolox-onnx", YOLOX_ALT, "yolox_l.onnx"),
        ),
    ),
    Spec(
        "annotator_ckpts/hr16/DWPose-TorchScript-BatchSize5/dw-ll_ucoco_384_bs5.torchscript.pt",
        (
            Source(
                "hr16/DWPose-TorchScript-BatchSize5",
                DWPOSE_TS,
                "dw-ll_ucoco_384_bs5.torchscript.pt",
            ),
            Source(
                "Pictorial/DWPose-TorchScript-BatchSize5",
                DWPOSE_TS_ALT,
                "dw-ll_ucoco_384_bs5.torchscript.pt",
            ),
        ),
    ),
    # The hires pass's upscaler. Mirror-primary, like the base checkpoint, and
    # held against the publisher's bytes rather than a published record because
    # there is no published record; see `UPSCALER_RELEASE` above.
    Spec(
        UPSCALER_DEST,
        (
            Source("ximso/RealESRGAN_x4plus_anime_6B", ESRGAN_XIMSO, UPSCALER_FILE),
            Source("gemasai/RealESRGAN_x4plus_anime_6B", ESRGAN_GEMASAI, UPSCALER_FILE),
            Source("com-adm/RealESRGAN_x4plus_anime_6B", ESRGAN_COM_ADM, UPSCALER_FILE),
            Source(
                "Ryouko65777/RealESRGAN_x4plus_anime_6B", ESRGAN_RYOUKO, UPSCALER_FILE
            ),
        ),
        None,  # filled from the publisher's own bytes below; see `derive`
    ),
    Spec(
        f"loras/{MORIIMEE_FILE}",
        (
            Source(
                "LyliaEngine/MoriiMee_Gothic_Realistic", MORIIMEE_LYLIA, MORIIMEE_FILE
            ),
            Source(
                "mustafac5/moriimee-gothic-niji-or-lora-style",
                MORIIMEE_MUSTAFAC5,
                "moriimee-gothic-niji-or-lora-style.safetensors",
            ),
        ),
    ),
    Spec(
        f"loras/{SINOZICK_FILE}",
        (
            Source("LyliaEngine/Sinozick_Style", SINOZICK_LYLIA, SINOZICK_FILE),
            Source("Sytcs/sinozick", SINOZICK_SYTCS, "Sinozick_style-.safetensors"),
        ),
    ),
    Spec(
        f"checkpoints/{NOVA_FILE}",
        (
            Source("publikey/nova-pixels-xl", NOVA_PUBLIKEY, NOVA_FILE),
            Source("aaron-chm/OtherModelArchive", NOVA_ARCHIVE, f"Crody/{NOVA_FILE}"),
        ),
    ),
)


def civitai_file(payload: dict[str, Any], filename: str) -> str:
    """Return the SHA-256 Civitai publishes for one file of a version.

    Pure, so the suite holds it offline; `civitai_version` is the thin fetch
    around it. The digest is lowercased because Civitai serves it uppercase and
    every other digest in this manifest is lowercase -- a value differing only in
    case would fail a check it should pass.

    A missing file, or a file publishing no SHA-256, raises. Civitai also
    publishes AutoV2 (a truncation), CRC32 and BLAKE3, and none of them may stand
    in: a value in a SHA-256 field that is not one verifies nothing. BLAKE3 is
    deliberately not recorded either -- verifying it would need a wheel the
    runtime rule forbids, and a field nothing reads is a one-entry registry.
    """
    for item in payload.get("files", []):
        if item.get("name") != filename:
            continue
        digest = str(item.get("hashes", {}).get("SHA256", ""))
        if not DIGEST_PATTERN.fullmatch(digest):
            raise SystemExit(
                f"Civitai publishes no usable SHA-256 for {filename}: {digest!r}"
            )
        return digest.lower()
    raise SystemExit(f"Civitai version does not serve {filename}")


def civitai_version(version_id: int) -> dict[str, Any]:
    """Fetch one Civitai model version's public record."""
    request = urllib.request.Request(
        f"https://civitai.com/api/v1/model-versions/{version_id}",
        headers={"User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        parsed: Any = json.load(response)
    return parsed


def derive() -> Manifest:
    """Build the whole manifest, cross-checking every alternate against the primary."""
    # The one artifact no publisher hosts, so its publisher's own record is what
    # the mirrors are held against.
    wai_sha256 = civitai_file(civitai_version(WAI_VERSION_ID), WAI_CIVITAI_FILE)
    # The other publisher-less artifact, whose publisher states no digest at all,
    # so its own bytes are what its mirrors are held against.
    upscaler_sha256, _ = digest_of_url(UPSCALER_RELEASE, UPSCALER_CAP_BYTES)
    stated = {WAI_DEST: wai_sha256, UPSCALER_DEST: upscaler_sha256}

    entries: list[ManifestEntry] = []
    for spec in SPECS:
        if spec.dest in stated:
            spec = spec._replace(expect_sha256=stated[spec.dest])
        entries.append(entry_for(spec))
    return {
        "pinned": PINNED,
        "publishers": list(PUBLISHERS),
        "entries": entries,
    }


def main() -> None:
    """Derive the manifest and write it to `config/models.json`."""
    write(derive(), MANIFEST_PATH)


if __name__ == "__main__":
    main()
