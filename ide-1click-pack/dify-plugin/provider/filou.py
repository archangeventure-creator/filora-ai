"""Filou.dev Dify ToolProvider credential validator."""

from __future__ import annotations

from typing import Any

import httpx
from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

DEFAULT_BASE_URL = "https://filou.dev/v1"
USER_AGENT = "Dify-Filou-Plugin/1.1.0 (+https://filou.dev)"


class FilouProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        api_key = str(credentials.get("api_key") or "").strip()
        if not api_key:
            raise ToolProviderCredentialValidationError("Filou.dev API key is required.")

        base_url = str(credentials.get("base_url") or DEFAULT_BASE_URL).strip().rstrip("/")
        if not base_url.startswith("https://"):
            raise ToolProviderCredentialValidationError("base_url must use https://.")

        try:
            resp = httpx.get(
                f"{base_url}/balance",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Accept": "application/json",
                    "User-Agent": USER_AGENT,
                },
                timeout=15.0,
            )
        except httpx.HTTPError as exc:
            raise ToolProviderCredentialValidationError(f"Unable to reach Filou.dev API: {exc}") from exc

        if resp.status_code in (401, 403):
            raise ToolProviderCredentialValidationError(
                "Invalid or unauthorized Filou.dev API key. Verify your fk_live_... key or use the free €0 Sandbox key."
            )
        if resp.status_code != 200:
            raise ToolProviderCredentialValidationError(f"Filou.dev validation failed (HTTP {resp.status_code}).")

        try:
            payload = resp.json()
        except ValueError as exc:
            raise ToolProviderCredentialValidationError("Filou.dev returned invalid JSON.") from exc

        if payload.get("ok") is not True:
            raise ToolProviderCredentialValidationError("Filou.dev rejected credentials (ok != true).")
