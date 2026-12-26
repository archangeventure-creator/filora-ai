"""ComfyUI nodes for Filou (https://filou.dev) — 35 Photo 8K, Vector SVG & 4K Video AI Models."""
from __future__ import annotations

import io
import json
import os
import time
import urllib.request

IMAGE_MODELS = [
    "nano-banana-3",
    "gpt-image-2.6-sunburst",
    "nano-banana-pro",
    "seedream-5.5",
    "seedream-5.0-pro",
    "kling-image-4.0",
    "gpt-image-2.6-flare",
    "grok-imagine-image-2.0",
    "muse-image-2",
    "seedream-5.0-flash",
    "nano-banana-2.1",
    "nano-banana-2",
    "nano-banana-2-lite",
    "gpt-image-2.5-sunburst",
    "gpt-image-2.5-flare",
    "gpt-image-2",
]

VIDEO_MODELS = [
    "kling-4.5",
    "seedance-2.6",
    "gemini-omni-1.2-flash",
    "grok-imagine-video-1.5",
    "kling-4.5-multi",
    "seedance-2.6-flash",
    "pixverse-v7",
    "happywan-prime",
    "happywan",
    "kling-4.0",
    "kling-4.0-flash",
    "muse-video-2",
    "omni-fast",
    "magi-2",
    "minimax-h3",
    "minimax-h3-max",
    "wan-3.0",
    "wan-3.0-prime",
]


def _api_call(method: str, path: str, api_key: str, payload: dict | None = None) -> dict:
    key = (api_key or os.environ.get("FILOU_API_KEY") or "").strip()
    if not key:
        raise ValueError("Missing Filou API key. Get a prepaid EUR key (from €10) or €0 sandbox key at https://filou.dev/en/")
    headers = {
        "Authorization": f"Bearer {key}",
        "Accept": "application/json",
        "User-Agent": "ComfyUI-Filou-API/1.5.0",
    }
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(f"https://filou.dev{path}", data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=90) as resp:
        return json.loads(resp.read().decode("utf-8"))


class FilouImageNode:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": "Cinematic night street in Paris, warm golden reflections"}),
                "model": (IMAGE_MODELS, {"default": "nano-banana-3"}),
                "resolution": (["1k", "2k", "4k", "8k"], {"default": "2k"}),
                "aspect_ratio": (["1:1", "16:9", "9:16", "4:3", "3:4", "3:2", "2:3"], {"default": "16:9"}),
                "api_key": ("STRING", {"multiline": False, "default": ""}),
            }
        }

    RETURN_TYPES = ("IMAGE", "STRING")
    RETURN_NAMES = ("image", "image_url")
    FUNCTION = "generate"
    CATEGORY = "Filou.dev (35 Cloud Models)"

    def generate(self, prompt: str, model: str, resolution: str, aspect_ratio: str, api_key: str):
        import numpy as np
        import torch
        from PIL import Image

        res = _api_call("POST", "/v1/images/generations", api_key, {
            "model": model,
            "prompt": prompt,
            "resolution": resolution,
            "aspect_ratio": aspect_ratio,
        })
        img_url = res["data"][0]["url"]
        raw = urllib.request.urlopen(urllib.request.Request(img_url, headers={"User-Agent": "ComfyUI-Filou-API/1.5.0"}), timeout=60).read()
        pil = Image.open(io.BytesIO(raw)).convert("RGB")
        arr = np.array(pil).astype(np.float32) / 255.0
        tensor = torch.from_numpy(arr)[None,]
        return (tensor, img_url)


class FilouVectorSVGNode:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": "Minimalist geometric falcon logo, clean flat vector paths"}),
                "aspect_ratio": (["1:1", "16:9", "9:16", "4:3", "3:4"], {"default": "1:1"}),
                "filename_prefix": ("STRING", {"default": "filou_vector"}),
                "api_key": ("STRING", {"multiline": False, "default": ""}),
            }
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("svg_file_path", "svg_url")
    FUNCTION = "generate_svg"
    CATEGORY = "Filou.dev (35 Cloud Models)"

    def generate_svg(self, prompt: str, aspect_ratio: str, filename_prefix: str, api_key: str):
        res = _api_call("POST", "/v1/images/generations", api_key, {
            "model": "recraft-v4.1-vector",
            "prompt": prompt,
            "resolution": "vector",
            "aspect_ratio": aspect_ratio,
        })
        svg_url = res["data"][0]["url"]
        out_dir = os.path.abspath("output")
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, f"{filename_prefix}_{int(time.time())}.svg")
        if not svg_url.startswith("https://filou.dev/sandbox"):
            raw = urllib.request.urlopen(urllib.request.Request(svg_url, headers={"User-Agent": "ComfyUI-Filou-API/1.5.0"}), timeout=60).read()
            with open(out_path, "wb") as f:
                f.write(raw)
        return (out_path, svg_url)


class FilouVideoNode:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": "Gentle golden-hour breeze over coastal cliffs, slow cinema push-in"}),
                "model": (VIDEO_MODELS, {"default": "kling-4.5"}),
                "resolution": (["480p", "720p", "1080p", "2k", "4k"], {"default": "1080p"}),
                "duration": ("INT", {"default": 5, "min": 3, "max": 30}),
                "aspect_ratio": (["16:9", "9:16", "1:1", "4:3", "3:4"], {"default": "16:9"}),
                "generate_audio": ("BOOLEAN", {"default": True}),
                "api_key": ("STRING", {"multiline": False, "default": ""}),
            },
            "optional": {
                "reference_image_url": ("STRING", {"default": ""}),
            },
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("mp4_file_path", "video_url")
    FUNCTION = "generate_video"
    CATEGORY = "Filou.dev (35 Cloud Models)"

    def generate_video(self, prompt: str, model: str, resolution: str, duration: int, aspect_ratio: str, generate_audio: bool, api_key: str, reference_image_url: str = ""):
        body = {
            "model": model,
            "prompt": prompt,
            "resolution": resolution,
            "duration": duration,
            "aspect_ratio": aspect_ratio,
            "generate_audio": generate_audio,
        }
        if reference_image_url.strip():
            body["image_url"] = reference_image_url.strip()
        job = _api_call("POST", "/v1/videos/generations", api_key, body)
        video_url = job.get("video_url", "")
        job_id = job.get("id")
        if not video_url and job_id and not job.get("sandbox"):
            for _ in range(72):
                time.sleep(5)
                st = _api_call("GET", f"/v1/videos/{job_id}", api_key)
                if st.get("status") in ("succeeded", "completed"):
                    video_url = st.get("video_url", "")
                    break
                if st.get("status") == "failed":
                    raise RuntimeError(f"Filou video job failed (auto-recredited): {st}")
        out_dir = os.path.abspath("output")
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, f"filou_{model}_{int(time.time())}.mp4")
        if video_url and not video_url.startswith("https://filou.dev/sandbox"):
            raw = urllib.request.urlopen(urllib.request.Request(video_url, headers={"User-Agent": "ComfyUI-Filou-API/1.5.0"}), timeout=120).read()
            with open(out_path, "wb") as f:
                f.write(raw)
        return (out_path, video_url)


NODE_CLASS_MAPPINGS = {
    "FilouImageNode": FilouImageNode,
    "FilouVectorSVGNode": FilouVectorSVGNode,
    "FilouVideoNode": FilouVideoNode,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "FilouImageNode": "Filou.dev — Image 1K-8K Generator (16 Models)",
    "FilouVectorSVGNode": "Filou.dev — Editable Vector .SVG (Recraft V4.1)",
    "FilouVideoNode": "Filou.dev — Video 480p-4K Generator (18 Engines)",
}
