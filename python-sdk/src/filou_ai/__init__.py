"""Official Python client for Filou (https://filou.dev) — 35 Photo 8K, Vector SVG & 4K Video AI Models."""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

__version__ = "1.5.0"
SANDBOX_KEY = "fk_test_filora_sandbox_000000000000000000000000"
DEFAULT_BASE_URL = "https://filou.dev"


class FilouError(RuntimeError):
    """Raised when the Filou API returns an HTTP or job failure."""


class FilouClient:
    """Zero-dependency client for https://filou.dev/v1 and enriched Filora pipelines."""

    def __init__(self, api_key: Optional[str] = None, base_url: str = DEFAULT_BASE_URL, timeout: int = 60) -> None:
        self.api_key = (
            api_key
            or os.environ.get("FILOU_API_KEY")
            or os.environ.get("FILORA_API_KEY")
            or SANDBOX_KEY
        )
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _request(self, method: str, path: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        headers = {
            "Accept": "application/json",
            "User-Agent": f"filou-ai-python/{__version__}",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        data = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")
            raise FilouError(f"HTTP {exc.code} on {path}: {body}") from exc

    def list_models(self) -> List[Dict[str, Any]]:
        res = self._request("GET", "/v1/models")
        return res.get("data", [])

    def balance(self) -> Dict[str, Any]:
        return self._request("GET", "/api/partner-v1.php?action=balance")

    def generate_image(
        self,
        prompt: str,
        model: str = "nano-banana-3",
        resolution: str = "2k",
        aspect_ratio: str = "1:1",
        image_urls: Optional[List[str]] = None,
        **extra: Any,
    ) -> Dict[str, Any]:
        body: Dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "resolution": resolution,
            "aspect_ratio": aspect_ratio,
            **extra,
        }
        if image_urls:
            body["image_urls"] = image_urls
        return self._request("POST", "/v1/images/generations", body)

    def generate_svg(self, prompt: str, aspect_ratio: str = "1:1") -> Dict[str, Any]:
        return self.generate_image(prompt=prompt, model="recraft-v4.1-vector", resolution="vector", aspect_ratio=aspect_ratio)

    def generate_video(
        self,
        prompt: str,
        model: str = "kling-4.5",
        resolution: str = "1080p",
        duration: int = 5,
        aspect_ratio: str = "16:9",
        image_url: Optional[str] = None,
        generate_audio: bool = True,
        wait: bool = False,
        poll_interval: float = 5.0,
        max_wait: float = 360.0,
        **extra: Any,
    ) -> Dict[str, Any]:
        body: Dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "resolution": resolution,
            "duration": duration,
            "aspect_ratio": aspect_ratio,
            "generate_audio": generate_audio,
            **extra,
        }
        if image_url:
            body["image_url"] = image_url
        job = self._request("POST", "/v1/videos/generations", body)
        if not wait or job.get("sandbox") or job.get("status") in ("succeeded", "completed") or not job.get("id"):
            return job
        deadline = time.monotonic() + max_wait
        job_id = job["id"]
        while time.monotonic() < deadline:
            time.sleep(poll_interval)
            state = self.get_video(job_id)
            if state.get("status") in ("succeeded", "completed"):
                return state
            if state.get("status") == "failed":
                raise FilouError(f"Video job {job_id} failed (auto-recredited): {state}")
        raise FilouError(f"Timed out waiting for video job {job_id}")

    def get_video(self, job_id: str) -> Dict[str, Any]:
        return self._request("GET", f"/v1/videos/{job_id}")
