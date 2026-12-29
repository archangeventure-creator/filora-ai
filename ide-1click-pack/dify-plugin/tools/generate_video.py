"""Filou.dev Dify Tool: Submit Async Video Generation Job (480p–4K)."""

from __future__ import annotations

import uuid
from collections.abc import Generator
from typing import Any

import httpx
from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

DEFAULT_BASE_URL = "https://filou.dev/v1"
USER_AGENT = "Dify-Filou-Plugin/1.1.0 (+https://filou.dev)"


class GenerateVideoTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        api_key = str(self.runtime.credentials.get("api_key") or "").strip()
        base_url = str(self.runtime.credentials.get("base_url") or DEFAULT_BASE_URL).strip().rstrip("/")

        prompt = str(tool_parameters.get("prompt") or "").strip()
        if not prompt:
            raise ValueError("Parameter 'prompt' is required.")

        model = str(tool_parameters.get("model") or "gemini-omni-1.2-flash").strip()
        resolution = str(tool_parameters.get("resolution") or "1080p").strip()
        duration = int(tool_parameters.get("duration") or 5)
        aspect_ratio = str(tool_parameters.get("aspect_ratio") or "16:9").strip()
        generate_audio = bool(tool_parameters.get("generate_audio", True))
        idem_key = str(tool_parameters.get("idempotency_key") or f"dify-vid-{uuid.uuid4()}").strip()

        body: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "resolution": resolution,
            "duration": duration,
            "aspect_ratio": aspect_ratio,
            "generate_audio": generate_audio,
        }

        image_url = str(tool_parameters.get("image_url") or "").strip()
        if image_url.startswith("https://"):
            body["image_url"] = image_url

        end_image_url = str(tool_parameters.get("end_image_url") or "").strip()
        if end_image_url.startswith("https://"):
            body["end_image_url"] = end_image_url

        max_cost = tool_parameters.get("max_cost_cents")
        if max_cost is not None and str(max_cost).strip() != "":
            cap = int(max_cost)
            if cap < 1:
                raise ValueError("max_cost_cents must be >= 1.")
            body["max_cost_cents"] = cap

        resp = httpx.post(
            f"{base_url}/videos/generations",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "Idempotency-Key": idem_key,
                "User-Agent": USER_AGENT,
            },
            json=body,
            timeout=60.0,
        )

        if resp.status_code == 402:
            raise RuntimeError("HTTP 402 — Insufficient prepaid EUR balance. Top up from €10 at https://filou.dev/#activer-cle")
        if resp.status_code == 409:
            raise RuntimeError("HTTP 409 — Budget guard (max_cost_cents) blocked execution with €0.00 debited.")
        if resp.status_code >= 400:
            raise RuntimeError(f"Filou.dev API error (HTTP {resp.status_code}): {resp.text[:300]}")

        data = resp.json()
        result = {
            "job_id": str(data.get("job_id") or data.get("id") or ""),
            "status": str(data.get("status") or "in_progress"),
            "video_url": str(data.get("video_url") or data.get("download_url") or ""),
            "cost_cents": int(data.get("cost_cents") or 0),
            "remaining_balance_cents": data.get("remaining_balance_cents"),
            "auto_refunded_cents": int(data.get("auto_refunded_cents") or 0),
            "sandbox": bool(data.get("sandbox")),
        }

        yield self.create_json_message(result)
        yield self.create_text_message(
            f"Submitted video job {result['job_id']} (status: {result['status']}). Poll with get_video_job to retrieve the MP4 URL."
        )
