# SPDX-License-Identifier: MIT
"""Five production ComfyUI nodes for Filou.dev (https://filou.dev/v1).

Nodes:
1. FilouImageGenerateNode  — Text/Image-to-Image 1K-8K + Editable Vector .SVG
2. FilouPhotoRestoreNode   — 2K HD Archival Photo Restoration & Colorization
3. FilouVideoGenerateNode  — Text/Image-to-Video 480p-4K with async polling,
                             Idempotency-Key, max_cost_cents & auto_refunded_cents
4. FilouBalanceNode        — EUR prepaid balance check + budget circuit-breaker
5. FilouModelsCatalogNode  — Dynamic live /v1/models catalog loader & filter

Security design (Triple Audit v2.2.0):
- API keys are NEVER stored in node widgets (prevents accidental leakage in ComfyUI
  workflow JSON and PNG embedded metadata). Read strictly from FILOU_API_KEY env var
  or ~/.filou/api_key, with opt-in €0 Sandbox fallback (`use_sandbox_if_no_key`).
- API origin is immutable (`https://filou.dev`) — zero configurable `base_url`.
- Output paths are strictly confined inside ComfyUI's output directory via realpath/commonpath.
"""

from __future__ import annotations

import base64
import io
import json
import os
import re
import time
import warnings
from typing import Any, Dict, List, Optional, Tuple

try:
    from .filou_client import (
        FALLBACK_IMAGE_MODELS,
        FALLBACK_VIDEO_MODELS,
        FilouAPIError,
        FilouClient,
        FilouJobFailedError,
        FilouSecurityError,
        MAX_IMAGE_BYTES,
        MAX_SVG_BYTES,
        MAX_VIDEO_BYTES,
        validate_media_url,
    )
except ImportError:
    from filou_client import (
        FALLBACK_IMAGE_MODELS,
        FALLBACK_VIDEO_MODELS,
        FilouAPIError,
        FilouClient,
        FilouJobFailedError,
        FilouSecurityError,
        MAX_IMAGE_BYTES,
        MAX_SVG_BYTES,
        MAX_VIDEO_BYTES,
        validate_media_url,
    )

ASPECT_RATIOS = ["16:9", "9:16", "1:1", "4:3", "3:4", "3:2", "2:3", "21:9", "4:5", "5:4", "1:4", "4:1"]
IMAGE_RESOLUTIONS = ["1k", "2k", "4k", "8k", "vector"]
VIDEO_RESOLUTIONS = ["480p", "720p", "768p", "1080p", "2k", "4k"]

# Safe local pixel & encoded reference limits (without mutating global PIL.Image.MAX_IMAGE_PIXELS).
MAX_DECODED_IMAGE_PIXELS = 40_000_000
MAX_REFERENCE_ENCODED_BYTES = 8 * 1024 * 1024
MAX_REFERENCE_URLS = 14
_SAFE_SUBFOLDER_RE = re.compile(r"^[A-Za-z0-9._/-]{1,128}$")


def _check_comfy_interrupt() -> None:
    """Propagate ComfyUI user cancellation immediately when running inside ComfyUI."""
    try:
        import comfy.model_management as mm  # type: ignore

        mm.throw_exception_if_processing_interrupted()
    except ImportError:
        return


def _get_comfy_output_root(base_root: Optional[str] = None) -> str:
    """Resolve ComfyUI's output directory when inside ComfyUI, else ./output (or injected test root)."""
    if base_root is not None:
        os.makedirs(base_root, exist_ok=True)
        return os.path.realpath(base_root)
    try:
        import folder_paths  # type: ignore

        base = folder_paths.get_output_directory()
    except Exception:
        base = os.path.abspath("output")
    os.makedirs(base, exist_ok=True)
    return os.path.realpath(base)


def resolve_output_dir(subfolder: str = "filou", *, base_root: Optional[str] = None) -> str:
    """Resolve a strictly confined relative subfolder inside ComfyUI's output directory.

    Rejects absolute paths, `..` traversal, drive prefixes, and escaping symlinks.
    """
    root = _get_comfy_output_root(base_root=base_root)
    clean = (subfolder or "filou").strip().replace("\\", "/")
    if not clean:
        clean = "filou"

    if (
        os.path.isabs(clean)
        or clean.startswith("/")
        or ":" in clean
        or ".." in clean.split("/")
        or not _SAFE_SUBFOLDER_RE.match(clean)
    ):
        raise FilouSecurityError(
            f"Disallowed output_subfolder '{subfolder}': must be a safe relative path without '..' or drive letters.",
            code="path_traversal_blocked",
        )

    candidate = os.path.realpath(os.path.join(root, clean))
    try:
        common = os.path.commonpath([root, candidate])
    except ValueError as exc:
        raise FilouSecurityError("output_subfolder escapes ComfyUI output root.", code="path_traversal_blocked") from exc
    if common != root:
        raise FilouSecurityError(
            f"output_subfolder '{subfolder}' resolves outside ComfyUI output directory.",
            code="path_traversal_blocked",
        )
    os.makedirs(candidate, exist_ok=True)
    # Re-verify after creation in case of symlink components
    if os.path.commonpath([root, os.path.realpath(candidate)]) != root:
        raise FilouSecurityError("output_subfolder symlink escapes output root.", code="path_traversal_blocked")
    return os.path.realpath(candidate)


def image_bytes_to_comfy_tensor(raw_bytes: bytes) -> Any:
    """Convert raw image bytes (PNG/JPEG/WebP/GIF) to a ComfyUI IMAGE tensor [1, H, W, 3] float32.

    Enforces a 40 MP decompression cap BEFORE decoding pixel buffers (without mutating global
    PIL.Image.MAX_IMAGE_PIXELS), handles EXIF orientation and animated frames cleanly, and
    returns a structured Pillow fallback when PyTorch/NumPy are absent in lightweight CI.
    """
    from PIL import Image, ImageOps

    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with Image.open(io.BytesIO(raw_bytes)) as pil_img:
            width, height = pil_img.size
            if width <= 0 or height <= 0 or (width * height) > MAX_DECODED_IMAGE_PIXELS:
                raise FilouSecurityError(
                    f"Image dimensions ({width}x{height} = {width * height} px) exceed local 40 MP safety limit.",
                    code="image_too_large",
                )
            if getattr(pil_img, "is_animated", False):
                pil_img.seek(0)
            transposed = ImageOps.exif_transpose(pil_img)
            rgb_img = transposed.convert("RGB")
            rgb_img.load()
            size = rgb_img.size
            mode = rgb_img.mode
            try:
                import numpy as np  # type: ignore
                import torch  # type: ignore

                arr = np.ascontiguousarray(np.asarray(rgb_img, dtype=np.float32) / 255.0)
                return torch.from_numpy(arr)[None, ...]
            except ImportError:
                return {
                    "type": "comfy_image_placeholder",
                    "mode": mode,
                    "size": size,
                    "channels": 3,
                }


def make_svg_placeholder_tensor(width: int = 512, height: int = 512) -> Any:
    """Return a clean neutral RGB tensor when a vector .SVG is produced."""
    from PIL import Image

    img = Image.new("RGB", (width, height), color=(18, 22, 32))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return image_bytes_to_comfy_tensor(buf.getvalue())


def comfy_tensor_to_data_uri(image_tensor: Any) -> str:
    """Serialize a ComfyUI IMAGE tensor ([B,H,W,C], [H,W,C], or mask [B,H,W]) to a bounded PNG data URI."""
    import math
    from PIL import Image

    if isinstance(image_tensor, dict) and image_tensor.get("type") == "comfy_image_placeholder":
        w, h = image_tensor.get("size", (64, 64))
        if int(w) * int(h) > MAX_DECODED_IMAGE_PIXELS:
            raise ValueError("Reference image exceeds 40 MP limit.")
        pil_img = Image.new("RGB", (int(w), int(h)), color=(128, 128, 128))
    else:
        try:
            import numpy as np  # type: ignore

            has_numpy = True
        except ImportError:
            has_numpy = False

        if has_numpy:
            arr = image_tensor
            if hasattr(arr, "detach"):
                arr = arr.detach().cpu().float().numpy()
            else:
                arr = np.asarray(arr, dtype=np.float32)

            if arr.ndim == 4:
                if arr.shape[0] > 1:
                    raise ValueError(
                        f"Expected a single reference image (batch size 1), got batch size {arr.shape[0]}."
                    )
                arr = arr[0]
            elif arr.ndim == 3 and arr.shape[-1] not in (1, 3, 4):
                if arr.shape[0] > 1:
                    raise ValueError(f"Expected a single mask image (batch size 1), got batch size {arr.shape[0]}.")
                arr = arr[0]
            elif arr.ndim not in (2, 3):
                raise ValueError(f"Unsupported ComfyUI image tensor rank: {arr.ndim}D (expected 2D, 3D, or 4D).")

            h, w = int(arr.shape[0]), int(arr.shape[1])
            if h <= 0 or w <= 0 or (h * w) > MAX_DECODED_IMAGE_PIXELS:
                raise ValueError(f"Reference image dimensions ({w}x{h}) exceed 40 MP limit.")

            arr = np.nan_to_num(arr, nan=0.0, posinf=1.0, neginf=0.0)
            clipped = np.ascontiguousarray(np.clip(arr * 255.0, 0.0, 255.0).astype(np.uint8))

            if clipped.ndim == 2:
                pil_img = Image.fromarray(clipped, mode="L")
            elif clipped.shape[-1] == 1:
                pil_img = Image.fromarray(clipped[:, :, 0], mode="L")
            elif clipped.shape[-1] == 3:
                pil_img = Image.fromarray(clipped, mode="RGB")
            elif clipped.shape[-1] == 4:
                pil_img = Image.fromarray(clipped, mode="RGBA")
            else:
                raise ValueError(f"Unsupported channel count {clipped.shape[-1]} (expected 1, 3, or 4).")
        else:
            # Pure-Python sequence fallback (enables full shape/NaN testing without NumPy)
            data = image_tensor.tolist() if hasattr(image_tensor, "tolist") else image_tensor

            def _shape(obj: Any) -> Tuple[int, ...]:
                dims: List[int] = []
                cur = obj
                while isinstance(cur, (list, tuple)):
                    dims.append(len(cur))
                    if not cur:
                        break
                    cur = cur[0]
                return tuple(dims)

            shp = _shape(data)
            ndim = len(shp)
            if ndim == 4:
                if shp[0] > 1:
                    raise ValueError(f"Expected a single reference image (batch size 1), got batch size {shp[0]}.")
                data = data[0]
                shp = shp[1:]
                ndim = 3
            elif ndim == 3 and shp[-1] not in (1, 3, 4):
                if shp[0] > 1:
                    raise ValueError(f"Expected a single mask image (batch size 1), got batch size {shp[0]}.")
                data = data[0]
                shp = shp[1:]
                ndim = 2
            elif ndim not in (2, 3):
                raise ValueError(f"Unsupported ComfyUI image tensor rank: {ndim}D (expected 2D, 3D, or 4D).")

            h, w = int(shp[0]), int(shp[1])
            if h <= 0 or w <= 0 or (h * w) > MAX_DECODED_IMAGE_PIXELS:
                raise ValueError(f"Reference image dimensions ({w}x{h}) exceed 40 MP limit.")

            def _to_u8(val: Any) -> int:
                f = float(val)
                if math.isnan(f) or f <= 0.0:
                    return 0
                if math.isinf(f) or f >= 1.0:
                    return 255
                return int(round(f * 255.0))

            if ndim == 2:
                raw_px = bytes(_to_u8(v) for row in data for v in row)
                pil_img = Image.frombytes("L", (w, h), raw_px)
            else:
                c = int(shp[2])
                if c == 1:
                    raw_px = bytes(_to_u8(px[0]) for row in data for px in row)
                    pil_img = Image.frombytes("L", (w, h), raw_px)
                elif c == 3:
                    raw_px = bytes(_to_u8(ch) for row in data for px in row for ch in px)
                    pil_img = Image.frombytes("RGB", (w, h), raw_px)
                elif c == 4:
                    raw_px = bytes(_to_u8(ch) for row in data for px in row for ch in px)
                    pil_img = Image.frombytes("RGBA", (w, h), raw_px)
                else:
                    raise ValueError(f"Unsupported channel count {c} (expected 1, 3, or 4).")

    buf = io.BytesIO()
    pil_img.save(buf, format="PNG")
    raw_png = buf.getvalue()
    if len(raw_png) > MAX_REFERENCE_ENCODED_BYTES:
        raise ValueError(
            f"Encoded reference PNG ({len(raw_png) // 1024} KiB) exceeds {MAX_REFERENCE_ENCODED_BYTES // (1024 * 1024)} MiB limit. "
            "Downscale the reference image before sending."
        )
    b64 = base64.b64encode(raw_png).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _parse_reference_urls(multiline_urls: str) -> List[str]:
    """Split newline-separated HTTPS reference URLs (never split on commas) and deduplicate."""
    if not multiline_urls or not multiline_urls.strip():
        return []
    seen = set()
    urls: List[str] = []
    for raw_line in multiline_urls.splitlines():
        u = raw_line.strip()
        if not u or u in seen:
            continue
        seen.add(u)
        urls.append(u)
    if len(urls) > MAX_REFERENCE_URLS:
        raise ValueError(f"Too many reference URLs ({len(urls)} > max {MAX_REFERENCE_URLS}).")
    return urls


def _mode_banner(res: Dict[str, Any], cost_eur: float) -> str:
    if res.get("sandbox"):
        prod = int(res.get("production_cost_cents") or res.get("cost_cents") or 0) / 100.0
        return f"SANDBOX · €0.00 · demo media (production would be €{prod:.2f})"
    return f"PRODUCTION · €{cost_eur:.2f}"


def _make_client(*, use_sandbox_if_no_key: bool = True) -> FilouClient:
    return FilouClient(allow_sandbox_fallback=bool(use_sandbox_if_no_key))


class FilouImageGenerateNode:
    """Generate 1K-8K images or editable Vector .SVG files via Filou.dev."""

    @classmethod
    def INPUT_TYPES(cls) -> Dict[str, Any]:
        return {
            "required": {
                "prompt": (
                    "STRING",
                    {
                        "multiline": True,
                        "default": "Cinematic golden-hour Parisian bookshop facade, editorial photography, crisp details",
                    },
                ),
                "model": (FALLBACK_IMAGE_MODELS, {"default": "nano-banana-3"}),
                "resolution": (IMAGE_RESOLUTIONS, {"default": "2k"}),
                "aspect_ratio": (ASPECT_RATIOS, {"default": "16:9"}),
            },
            "optional": {
                "reference_image": ("IMAGE",),
                "reference_image_urls": ("STRING", {"multiline": True, "default": ""}),
                "max_cost_cents": ("INT", {"default": 0, "min": 0, "max": 5000}),
                "idempotency_key": ("STRING", {"multiline": False, "default": ""}),
                "output_subfolder": ("STRING", {"multiline": False, "default": "filou_svg"}),
                "expected_pricing_version": ("INT", {"default": 0, "min": 0, "max": 2147483647}),
                "use_sandbox_if_no_key": ("BOOLEAN", {"default": True}),
            },
        }

    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "FLOAT", "STRING")
    RETURN_NAMES = ("image", "media_url", "svg_path", "cost_eur", "job_json")
    FUNCTION = "generate"
    CATEGORY = "Filou.dev"

    def generate(
        self,
        prompt: str,
        model: str,
        resolution: str,
        aspect_ratio: str,
        reference_image: Any = None,
        reference_image_urls: str = "",
        max_cost_cents: int = 0,
        idempotency_key: str = "",
        output_subfolder: str = "filou_svg",
        expected_pricing_version: int = 0,
        use_sandbox_if_no_key: bool = True,
        client: Optional[FilouClient] = None,
        output_root: Optional[str] = None,
    ) -> Tuple[Any, str, str, float, str]:
        api = client or _make_client(use_sandbox_if_no_key=use_sandbox_if_no_key)

        ref_urls = _parse_reference_urls(reference_image_urls)
        if reference_image is not None:
            ref_urls.append(comfy_tensor_to_data_uri(reference_image))

        res = api.generate_image(
            prompt=prompt,
            model=model,
            resolution=resolution,
            aspect_ratio=aspect_ratio,
            image_urls=ref_urls or None,
            max_cost_cents=max_cost_cents if max_cost_cents > 0 else None,
            expected_pricing_version=expected_pricing_version if expected_pricing_version > 0 else None,
            idempotency_key=idempotency_key or None,
        )

        data_items = res.get("data") or []
        media_url = str(data_items[0].get("url", "")) if data_items else str(res.get("download_url", ""))
        if not media_url:
            raise FilouAPIError("Filou image response contained no media URL.", code="missing_media_url", payload=res)
        validate_media_url(media_url)

        output_format = str(res.get("output_format") or "").lower()
        is_svg = model == "recraft-v4.1-vector" or output_format == "svg" or media_url.lower().endswith(".svg")
        cost_cents = int(res.get("cost_cents") or 0)
        cost_eur = round(cost_cents / 100.0, 4)

        svg_path = ""
        if is_svg:
            target_dir = resolve_output_dir(output_subfolder or "filou_svg", base_root=output_root)
            job_tag = str(res.get("job_id") or f"svg_{int(time.time())}")
            safe_tag = "".join(c if c.isalnum() or c in "-_" else "_" for c in job_tag)[:64] or "filou_svg"
            svg_path = os.path.join(target_dir, f"{safe_tag}.svg")
            api.download_file(media_url, svg_path, max_bytes=MAX_SVG_BYTES)
            tensor = make_svg_placeholder_tensor()
        else:
            raw = api.download_bytes(media_url, max_bytes=MAX_IMAGE_BYTES)
            tensor = image_bytes_to_comfy_tensor(raw)

        enriched = dict(res)
        enriched["filou_mode_banner"] = _mode_banner(res, cost_eur)
        if svg_path:
            enriched["local_svg_path"] = svg_path
        return (tensor, media_url, svg_path, cost_eur, json.dumps(enriched, ensure_ascii=False))


class FilouPhotoRestoreNode:
    """Restore & colorize vintage / damaged photos in 2K HD (€0.15) via Filou.dev."""

    @classmethod
    def INPUT_TYPES(cls) -> Dict[str, Any]:
        return {
            "required": {
                "image_url": (
                    "STRING",
                    {
                        "multiline": False,
                        "default": "https://filora.studio/assets/images/filora-studio-preview-poster.webp",
                    },
                ),
                "colorize": ("BOOLEAN", {"default": True}),
            },
            "optional": {
                "max_cost_cents": ("INT", {"default": 20, "min": 0, "max": 500}),
                "idempotency_key": ("STRING", {"multiline": False, "default": ""}),
                "use_sandbox_if_no_key": ("BOOLEAN", {"default": True}),
            },
        }

    RETURN_TYPES = ("IMAGE", "STRING", "FLOAT", "STRING")
    RETURN_NAMES = ("image", "restored_url", "cost_eur", "job_json")
    FUNCTION = "restore"
    CATEGORY = "Filou.dev"

    def restore(
        self,
        image_url: str,
        colorize: bool,
        max_cost_cents: int = 20,
        idempotency_key: str = "",
        use_sandbox_if_no_key: bool = True,
        client: Optional[FilouClient] = None,
    ) -> Tuple[Any, str, float, str]:
        api = client or _make_client(use_sandbox_if_no_key=use_sandbox_if_no_key)
        res = api.restore_photo(
            image_url=image_url,
            colorize=colorize,
            max_cost_cents=max_cost_cents if max_cost_cents > 0 else None,
            idempotency_key=idempotency_key or None,
        )
        restored_url = str(res.get("download_url") or res.get("url") or "")
        if not restored_url:
            raise FilouAPIError("Filou restore response contained no download URL.", code="missing_media_url", payload=res)
        validate_media_url(restored_url)

        cost_cents = int(res.get("cost_cents") or 0)
        cost_eur = round(cost_cents / 100.0, 4)

        raw = api.download_bytes(restored_url, max_bytes=MAX_IMAGE_BYTES)
        tensor = image_bytes_to_comfy_tensor(raw)

        enriched = dict(res)
        enriched["filou_mode_banner"] = _mode_banner(res, cost_eur)
        return (tensor, restored_url, cost_eur, json.dumps(enriched, ensure_ascii=False))


class FilouVideoGenerateNode:
    """Generate 480p-4K Text/Image-to-Video with polling, Idempotency-Key, max_cost_cents & auto-refund."""

    @classmethod
    def INPUT_TYPES(cls) -> Dict[str, Any]:
        return {
            "required": {
                "prompt": (
                    "STRING",
                    {
                        "multiline": True,
                        "default": "Slow cinematic camera push-in across sunlit coastal cliffs, subtle ocean breeze",
                    },
                ),
                "model": (FALLBACK_VIDEO_MODELS, {"default": "gemini-omni-1.2-flash"}),
                "resolution": (VIDEO_RESOLUTIONS, {"default": "1080p"}),
                "duration": ("INT", {"default": 5, "min": 2, "max": 30}),
                "aspect_ratio": (["16:9", "9:16", "1:1", "4:3", "3:4", "21:9"], {"default": "16:9"}),
                "generate_audio": ("BOOLEAN", {"default": True}),
            },
            "optional": {
                "start_image_url": ("STRING", {"multiline": False, "default": ""}),
                "end_image_url": ("STRING", {"multiline": False, "default": ""}),
                "max_cost_cents": ("INT", {"default": 0, "min": 0, "max": 20000}),
                "idempotency_key": ("STRING", {"multiline": False, "default": ""}),
                "poll_interval_sec": ("FLOAT", {"default": 5.0, "min": 1.0, "max": 30.0}),
                "timeout_sec": ("FLOAT", {"default": 360.0, "min": 15.0, "max": 900.0}),
                "download_mp4": ("BOOLEAN", {"default": True}),
                "fail_on_job_error": ("BOOLEAN", {"default": False}),
                "output_subfolder": ("STRING", {"multiline": False, "default": "filou_videos"}),
                "expected_pricing_version": ("INT", {"default": 0, "min": 0, "max": 2147483647}),
                "use_sandbox_if_no_key": ("BOOLEAN", {"default": True}),
            },
        }

    RETURN_TYPES = ("STRING", "STRING", "STRING", "FLOAT", "FLOAT", "STRING")
    RETURN_NAMES = ("mp4_path", "video_url", "status", "cost_eur", "auto_refunded_eur", "job_json")
    FUNCTION = "generate_video"
    CATEGORY = "Filou.dev"

    def generate_video(
        self,
        prompt: str,
        model: str,
        resolution: str,
        duration: int,
        aspect_ratio: str,
        generate_audio: bool,
        start_image_url: str = "",
        end_image_url: str = "",
        max_cost_cents: int = 0,
        idempotency_key: str = "",
        poll_interval_sec: float = 5.0,
        timeout_sec: float = 360.0,
        download_mp4: bool = True,
        fail_on_job_error: bool = False,
        output_subfolder: str = "filou_videos",
        expected_pricing_version: int = 0,
        use_sandbox_if_no_key: bool = True,
        client: Optional[FilouClient] = None,
        output_root: Optional[str] = None,
    ) -> Tuple[str, str, str, float, float, str]:
        api = client or _make_client(use_sandbox_if_no_key=use_sandbox_if_no_key)

        try:
            res = api.generate_video_and_wait(
                prompt=prompt,
                model=model,
                resolution=resolution,
                duration=duration,
                aspect_ratio=aspect_ratio,
                image_url=start_image_url,
                end_image_url=end_image_url,
                generate_audio=generate_audio,
                max_cost_cents=max_cost_cents if max_cost_cents > 0 else None,
                expected_pricing_version=expected_pricing_version if expected_pricing_version > 0 else None,
                idempotency_key=idempotency_key or None,
                poll_interval_sec=poll_interval_sec,
                timeout_sec=timeout_sec,
                interrupt_check=_check_comfy_interrupt,
            )
        except FilouJobFailedError as exc:
            if fail_on_job_error:
                raise
            refunded_eur = round(exc.auto_refunded_cents / 100.0, 4)
            return (
                "",
                "",
                "failed_auto_refunded" if exc.auto_refunded_cents > 0 else "failed",
                0.0,
                refunded_eur,
                json.dumps(exc.payload, ensure_ascii=False),
            )

        video_url = str(res.get("video_url") or res.get("download_url") or "")
        status = str(res.get("status") or "completed")
        cost_cents = int(res.get("cost_cents") or 0)
        refunded_cents = int(res.get("auto_refunded_cents") or 0)
        cost_eur = round(cost_cents / 100.0, 4)
        refunded_eur = round(refunded_cents / 100.0, 4)

        mp4_path = ""
        if video_url:
            validate_media_url(video_url)
        if download_mp4 and video_url:
            target_dir = resolve_output_dir(output_subfolder or "filou_videos", base_root=output_root)
            job_tag = str(res.get("id") or res.get("job_id") or f"{model}_{int(time.time())}")
            safe_tag = "".join(c if c.isalnum() or c in "-_" else "_" for c in job_tag)[:64] or "filou_video"
            mp4_path = os.path.join(target_dir, f"{safe_tag}.mp4")
            api.download_file(video_url, mp4_path, max_bytes=MAX_VIDEO_BYTES, timeout=180.0)

        enriched = dict(res)
        enriched["filou_mode_banner"] = _mode_banner(res, cost_eur)
        if mp4_path:
            enriched["local_mp4_path"] = mp4_path
        return (mp4_path, video_url, status, cost_eur, refunded_eur, json.dumps(enriched, ensure_ascii=False))


class FilouBalanceNode:
    """Query prepaid EUR balance via /v1/balance with optional workflow budget guard."""

    @classmethod
    def INPUT_TYPES(cls) -> Dict[str, Any]:
        return {
            "required": {
                "min_balance_eur": ("FLOAT", {"default": 0.50, "min": 0.0, "max": 10000.0, "step": 0.05}),
                "abort_if_below_min": ("BOOLEAN", {"default": False}),
            },
            "optional": {
                "use_sandbox_if_no_key": ("BOOLEAN", {"default": True}),
            },
        }

    RETURN_TYPES = ("FLOAT", "INT", "BOOLEAN", "BOOLEAN", "STRING")
    RETURN_NAMES = ("balance_eur", "balance_cents", "sandbox_mode", "budget_ok", "balance_json")
    FUNCTION = "check_balance"
    CATEGORY = "Filou.dev"

    def check_balance(
        self,
        min_balance_eur: float = 0.50,
        abort_if_below_min: bool = False,
        use_sandbox_if_no_key: bool = True,
        client: Optional[FilouClient] = None,
    ) -> Tuple[float, int, bool, bool, str]:
        api = client or _make_client(use_sandbox_if_no_key=use_sandbox_if_no_key)
        res = api.get_balance()
        balance_cents = int(res.get("balance_cents") or 0)
        balance_eur = float(
            res.get("balance_eur") if res.get("balance_eur") is not None else round(balance_cents / 100.0, 2)
        )
        sandbox_mode = bool(res.get("sandbox", False))
        budget_ok = balance_eur >= float(min_balance_eur)

        if abort_if_below_min and not budget_ok:
            raise FilouAPIError(
                f"Filou balance guard aborted workflow: €{balance_eur:.2f} < minimum required €{min_balance_eur:.2f}. "
                "Top up at https://filou.dev/en/ (from €10, zero subscription).",
                status_code=402,
                code="balance_below_min_guard",
                payload=res,
            )

        enriched = dict(res)
        enriched["filou_mode_banner"] = (
            "SANDBOX · €0.00 · simulated €25.00 balance" if sandbox_mode else f"PRODUCTION · €{balance_eur:.2f} remaining"
        )
        return (balance_eur, balance_cents, sandbox_mode, budget_ok, json.dumps(enriched, ensure_ascii=False))


class FilouModelsCatalogNode:
    """Dynamically fetch live /v1/models catalog, EUR pricing, and pricing_version."""

    @classmethod
    def INPUT_TYPES(cls) -> Dict[str, Any]:
        return {
            "required": {
                "category": (["all", "image", "video"], {"default": "all"}),
                "max_unit_eur": ("FLOAT", {"default": 0.0, "min": 0.0, "max": 50.0, "step": 0.01}),
                "force_refresh": ("BOOLEAN", {"default": False}),
            },
            "optional": {},
        }

    RETURN_TYPES = ("STRING", "STRING", "INT", "INT")
    RETURN_NAMES = ("models_json", "model_ids_csv", "pricing_version", "total_count")
    FUNCTION = "load_catalog"
    CATEGORY = "Filou.dev"

    def load_catalog(
        self,
        category: str = "all",
        max_unit_eur: float = 0.0,
        force_refresh: bool = False,
        client: Optional[FilouClient] = None,
    ) -> Tuple[str, str, int, int]:
        api = client or _make_client(use_sandbox_if_no_key=False)
        cat_arg = None if category == "all" else category
        res = api.list_models(category=cat_arg, force_refresh=force_refresh)

        models = list(res.get("data") or [])
        if max_unit_eur and max_unit_eur > 0:
            filtered = []
            for m in models:
                tiers = m.get("pricing_tiers") or {}
                prices = [
                    float(t.get("unit_eur"))
                    for t in tiers.values()
                    if isinstance(t, dict) and t.get("unit_eur") is not None
                ]
                if prices and min(prices) <= float(max_unit_eur):
                    filtered.append(m)
            models = filtered

        ids_csv = ",".join(str(m.get("id", "")) for m in models if m.get("id"))
        pricing_version = int(res.get("pricing_version") or 0)
        summary_payload = {
            "pricing_version": pricing_version,
            "category": category,
            "count": len(models),
            "models": models,
        }
        return (json.dumps(summary_payload, ensure_ascii=False), ids_csv, pricing_version, len(models))


NODE_CLASS_MAPPINGS = {
    "FilouImageGenerateNode": FilouImageGenerateNode,
    "FilouPhotoRestoreNode": FilouPhotoRestoreNode,
    "FilouVideoGenerateNode": FilouVideoGenerateNode,
    "FilouBalanceNode": FilouBalanceNode,
    "FilouModelsCatalogNode": FilouModelsCatalogNode,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "FilouImageGenerateNode": "Filou.dev — Image 1K-8K & Vector SVG",
    "FilouPhotoRestoreNode": "Filou.dev — Archival Photo Restore 2K HD",
    "FilouVideoGenerateNode": "Filou.dev — Video 480p-4K (Async + Auto-Refund)",
    "FilouBalanceNode": "Filou.dev — EUR Balance & Budget Guard",
    "FilouModelsCatalogNode": "Filou.dev — Live 35-Model Catalog",
}
