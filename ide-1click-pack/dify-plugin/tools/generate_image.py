"""Filou.dev Dify Tool: Generate Image or Native Vector .SVG (1K–8K)."""

from __future__ import annotations

import uuid
from collections.abc import Generator
from typing import Any

import httpx
from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

DEFAULT_BASE_URL = "https://filou.dev/v1"
USER_AGENT = "Dify-Filou-Plugin/1.1.0 (+https://filou.dev)"


class GenerateImageTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        api_key = str(self.runtime.credentials.get("api_key") or "").strip()
        base_url = str(self.runtime.credentials.get("base_url") or DEFAULT_BASE_URL).strip().rstrip("/")

        prompt = str(tool_parameters.get("prompt") or "").strip()
        if not prompt:
            raise ValueError("Parameter 'prompt' is required.")

        model = str(tool_parameters.get("model") or "nano-banana-3").strip()
        resolution = "vector" if model == "recraft-v4.1-vector" else str(tool_parameters.get("resolution") or "2k").strip()
        aspect_ratio = str(tool_parameters.get("aspect_ratio") or "16:9").strip()
        idem_key = str(tool_parameters.get("idempotency_key") or f"dify-img-{uuid.uuid4()}").strip()

        body: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "resolution": resolution,
            "aspect_ratio": aspect_ratio,
        }

        raw_refs = str(tool_parameters.get("image_urls") or "").strip()
        if raw_refs:
            urls = [u.strip() for u in raw_refs.split(",") if u.strip().startswith("https://")]
            if urls:
                body["image_urls"] = urls[:10]

        max_cost = tool_parameters.get("max_cost_cents")
        if max_cost is not None and str(max_cost).strip() != "":
            cap = int(max_cost)
            if cap < 1:
                raise ValueError("max_cost_cents must be >= 1.")
            body["max_cost_cents"] = cap

        resp = httpx.post(
            f"{base_url}/images/generations",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "Idempotency-Key": idem_key,
                "User-Agent": USER_AGENT,
            },
            json=body,
            timeout=115.0,
        )

        if resp.status_code == 402:
            raise RuntimeError("HTTP 402 — Insufficient prepaid EUR balance. Top up from €10 at https://filou.dev/#activer-cle")
        if resp.status_code == 409:
            raise RuntimeError("HTTP 409 — Budget guard (max_cost_cents) or pricing lock blocked execution with €0.00 debited.")
        if resp.status_code >= 400:
            raise RuntimeError(f"Filou.dev API error (HTTP {resp.status_code}): {resp.text[:300]}")

        data = resp.json()
        first = (data.get("data") or [{}])[0]
        image_url = str(first.get("url") or "")
        mime_type = str(first.get("mime_type") or "")
        result = {
            "job_id": str(data.get("job_id") or ""),
            "image_url": image_url,
            "mime_type": mime_type,
            "model": str(data.get("model") or model),
            "resolution": str(data.get("resolution") or resolution),
            "cost_cents": int(data.get("cost_cents") or 0),
            "remaining_balance_cents": data.get("remaining_balance_cents"),
            "sandbox": bool(data.get("sandbox")),
        }

        yield self.create_json_message(result)
        if image_url:
            yield self.create_image_message(image_url)
        yield self.create_text_message(
            f"Generated via {result['model']} ({result['resolution']}) — cost: €{result['cost_cents'] / 100:.2f} | URL: {image_url}"
        )
