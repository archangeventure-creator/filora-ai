"""Filou.dev Dify Tool: Poll Async Video Job Status & Auto-Refund."""

from __future__ import annotations

import re
from collections.abc import Generator
from typing import Any
from urllib.parse import quote

import httpx
from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

DEFAULT_BASE_URL = "https://filou.dev/v1"
USER_AGENT = "Dify-Filou-Plugin/1.1.0 (+https://filou.dev)"
JOB_ID_RE = re.compile(r"^[A-Za-z0-9_-]{6,96}$")


class GetVideoJobTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        api_key = str(self.runtime.credentials.get("api_key") or "").strip()
        base_url = str(self.runtime.credentials.get("base_url") or DEFAULT_BASE_URL).strip().rstrip("/")

        job_id = str(tool_parameters.get("job_id") or "").strip()
        if not JOB_ID_RE.fullmatch(job_id):
            raise ValueError("Invalid job_id format (expected 6–96 alphanumeric, '_' or '-' characters).")

        resp = httpx.get(
            f"{base_url}/videos/{quote(job_id, safe='')}",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Accept": "application/json",
                "User-Agent": USER_AGENT,
            },
            timeout=30.0,
        )

        if resp.status_code >= 400:
            raise RuntimeError(f"Filou.dev API error (HTTP {resp.status_code}): {resp.text[:300]}")

        data = resp.json()
        status = str(data.get("status") or "")
        is_completed = status in ("completed", "succeeded")
        is_failed = status in ("failed", "error", "canceled", "cancelled")
        video_url = str(data.get("video_url") or data.get("download_url") or "")
        refund_cents = int(data.get("auto_refunded_cents") or data.get("refunded_cents") or 0)
        err_obj = data.get("error")
        err_msg = str(err_obj.get("message") if isinstance(err_obj, dict) else (data.get("error_message") or ""))

        result = {
            "job_id": str(data.get("job_id") or data.get("id") or job_id),
            "status": status,
            "is_completed": is_completed,
            "is_failed": is_failed,
            "video_url": video_url,
            "auto_refunded_cents": refund_cents,
            "error_message": err_msg,
            "sandbox": bool(data.get("sandbox")),
        }

        yield self.create_json_message(result)
        if is_completed and video_url:
            yield self.create_text_message(f"Video completed ({result['job_id']}): {video_url}")
        elif is_failed:
            yield self.create_text_message(
                f"Video failed ({result['job_id']}): {err_msg or 'upstream error'} (auto-refunded: €{refund_cents / 100:.2f})"
            )
        else:
            yield self.create_text_message(f"Video job {result['job_id']} is still {status}; poll again in ~10 s.")
