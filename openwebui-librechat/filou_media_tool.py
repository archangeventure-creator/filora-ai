# SPDX-License-Identifier: MIT
"""
title: Filou.dev — 35 Cloud Photo 8K, Vector SVG, 2K Restore & 4K Video Models
author: Filora France (filou.dev)
author_url: https://filou.dev/en/
git_url: https://github.com/archangeventure-creator/filora-ai/tree/main/openwebui-librechat
description: Generate 1K-8K images (Nano Banana 3, GPT Image 2.6 Sunburst, Seedream 5.5), editable Vector .SVG logos (Recraft V4.1), 2K archival photo restorations (€0.15), and 480p-4K videos (Muse Video 2, Gemini Omni 1.2 Flash, Grok Video 1.5, Kling 4.5, Seedance 2.6) in Open WebUI using one prepaid EUR key (or free €0 sandbox) with max_cost_cents quote guard & automatic failure recredit.
required_open_webui_version: 0.4.0
requirements: pydantic
version: 1.6.0
license: MIT
"""

from __future__ import annotations

import asyncio
import ipaddress
import json
import os
import random
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from typing import Any, Awaitable, Callable, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field

__version__ = "1.6.0"

API_ORIGIN = "https://filou.dev"
SANDBOX_API_KEY = "fk_test_filora_sandbox_000000000000000000000000"
USER_AGENT = f"OpenWebUI-Filou-Tool/{__version__}"

MEDIA_ALLOWED_HOSTS = frozenset({"filou.dev", "filora.studio", "filora.fr"})
CHUNK_SIZE_BYTES = 64 * 1024
MAX_JSON_BYTES = 2 * 1024 * 1024
MAX_ERROR_BYTES = 16 * 1024

_JOB_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_CTRL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")

_ALLOWED_API_PATHS = (
    "/v1/health",
    "/v1/models",
    "/v1/balance",
    "/v1/images/generations",
    "/v1/videos/generations",
    "/v1/videos/",
    "/api/partner-v1.php?action=restore",
)

EventEmitter = Optional[Callable[[Dict[str, Any]], Awaitable[None]]]


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Refuse HTTP redirects so Bearer tokens can never be forwarded to third-party origins."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[override]
        raise RuntimeError(
            f"Blocked unexpected HTTP {code} redirect while contacting Filou API (security policy: redirects disabled)."
        )


def _default_opener() -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(_NoRedirectHandler())


def _normalize_host(hostname: Optional[str]) -> str:
    return (hostname or "").strip().lower().rstrip(".")


def _validate_api_url(path: str) -> str:
    clean = (path or "").strip()
    if not clean.startswith("/") or clean.startswith("//"):
        raise ValueError("Filou API path must be a relative path starting with '/'.")
    if not any(clean == allowed or (allowed.endswith("/") and clean.startswith(allowed)) for allowed in _ALLOWED_API_PATHS):
        raise ValueError(f"Disallowed Filou API path: '{clean}'.")
    url = f"{API_ORIGIN}{clean}"
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or _normalize_host(parsed.hostname) != "filou.dev" or parsed.port not in (None, 443):
        raise ValueError("API URL escaped immutable https://filou.dev origin.")
    return url


def _validate_media_url(url: str) -> str:
    """Ensure media links rendered in Markdown belong to official Filou/Filora HTTPS hosts."""
    clean = (url or "").strip()
    if (
        not clean
        or _CTRL_CHARS_RE.search(clean)
        or any(ch.isspace() or ch in "()[]<>\"'" for ch in clean)
    ):
        raise RuntimeError("Invalid or empty media URL returned by Filou API.")
    parsed = urllib.parse.urlparse(clean)
    if parsed.scheme != "https":
        raise RuntimeError(f"Refusing non-HTTPS media URL scheme '{parsed.scheme}'.")
    if parsed.username is not None or parsed.password is not None:
        raise RuntimeError("Refusing media URL with embedded credentials.")
    host = _normalize_host(parsed.hostname)
    if host not in MEDIA_ALLOWED_HOSTS:
        raise RuntimeError(f"Refusing untrusted media host '{host}'.")
    if parsed.port not in (None, 443):
        raise RuntimeError(f"Refusing media URL on non-standard port {parsed.port}.")
    return clean


def _validate_input_image_url(url: str) -> str:
    """Validate user/LLM-supplied source image URLs (HTTPS public hosts only)."""
    clean = (url or "").strip()
    if not clean or _CTRL_CHARS_RE.search(clean) or any(ch.isspace() for ch in clean):
        raise ValueError("Image URL must be a valid single-line HTTPS URL.")
    parsed = urllib.parse.urlparse(clean)
    if parsed.scheme != "https":
        raise ValueError(f"Only HTTPS image URLs are accepted (got '{parsed.scheme}').")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("Image URL must not contain embedded userinfo.")
    host = _normalize_host(parsed.hostname)
    if not host or host in ("localhost", "localhost.localdomain") or host.endswith(".local") or host.endswith(".internal"):
        raise ValueError(f"Refusing local/internal image host '{host}'.")
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved or ip.is_unspecified:
            raise ValueError(f"Refusing non-public IP address '{host}' as image URL.")
    except ValueError as exc:
        if "Refusing non-public IP" in str(exc):
            raise
    return clean


def _validate_job_id(job_id: str) -> str:
    clean = (job_id or "").strip()
    if not _JOB_ID_RE.match(clean):
        raise RuntimeError("Invalid Filou job_id format returned by API.")
    return clean


def _escape_md_url(url: str) -> str:
    """Escape characters that could break Markdown link/image syntax."""
    return url.replace("\\", "%5C").replace("(", "%28").replace(")", "%29").replace(" ", "%20")


def _escape_md_text(text: Any, max_len: int = 240) -> str:
    raw = _CTRL_CHARS_RE.sub(" ", str(text or ""))
    collapsed = " ".join(raw.split())[:max_len]
    return collapsed.replace("\\", "\\\\").replace("|", "\\|").replace("`", "'").replace("[", "\\[").replace("]", "\\]")


def _sanitize_error_body(err_text: str, status_code: int) -> str:
    snippet = (err_text or "")[:MAX_ERROR_BYTES]
    try:
        parsed = json.loads(snippet)
        if isinstance(parsed, dict):
            err_obj = parsed.get("error")
            if isinstance(err_obj, dict):
                msg = str(err_obj.get("message") or err_obj.get("code") or f"HTTP {status_code}")
            else:
                msg = str(parsed.get("message") or parsed.get("error") or f"HTTP {status_code}")
            return _escape_md_text(msg, max_len=240)
    except json.JSONDecodeError:
        pass
    if status_code == 403 and ("cloudflare" in snippet.lower() or "<html" in snippet.lower()):
        return "Edge WAF rejected request (HTTP 403). Verify API key and User-Agent."
    stripped = _HTML_TAG_RE.sub(" ", snippet)
    return _escape_md_text(stripped or f"HTTP {status_code}", max_len=200)


def _read_bounded_json(resp: Any, max_bytes: int = MAX_JSON_BYTES) -> Dict[str, Any]:
    cl_header = resp.headers.get("Content-Length") if hasattr(resp, "headers") and resp.headers else None
    if cl_header is not None:
        try:
            if int(str(cl_header).strip()) > max_bytes:
                raise RuntimeError(f"Filou API response exceeds local safety cap ({max_bytes} bytes).")
        except ValueError:
            pass
    buf = bytearray()
    while True:
        chunk = resp.read(CHUNK_SIZE_BYTES)
        if not chunk:
            break
        buf.extend(chunk)
        if len(buf) > max_bytes:
            raise RuntimeError(f"Filou API streamed response exceeded local safety cap ({max_bytes} bytes).")
    text = bytes(buf).decode("utf-8", errors="replace")
    if not text.strip():
        return {}
    parsed = json.loads(text)
    if not isinstance(parsed, dict):
        raise RuntimeError("Unexpected non-object JSON payload from Filou API.")
    return parsed


def _extract_user_valve(user_valves: Any, field_name: str, default: Any = None) -> Any:
    """Read Open WebUI UserValves whether injected as a Pydantic BaseModel or a plain dict."""
    if user_valves is None:
        return default
    if isinstance(user_valves, dict):
        return user_valves.get(field_name, default)
    return getattr(user_valves, field_name, default)


class Tools:
    """Official Open WebUI Tool for Filou.dev (immutable origin https://filou.dev)."""

    class Valves(BaseModel):
        FILOU_API_KEY: str = Field(
            default="",
            description=(
                "Prepaid EUR API key from https://filou.dev/en/ (starts with fk_live_...). "
                "Leave empty to read FILOU_API_KEY from environment, or use free €0 Sandbox when ALLOW_SANDBOX_FALLBACK is enabled."
            ),
        )
        ALLOW_SANDBOX_FALLBACK: bool = Field(
            default=True,
            description=(
                "When True and no UserValve/Valve/env FILOU_API_KEY is configured, automatically use "
                "Filou's public €0 Sandbox key (with visible SANDBOX banner). Never falls back after a 401/403 on a real key."
            ),
        )
        MAX_COST_CENTS: int = Field(
            default=150,
            ge=0,
            le=50000,
            description=(
                "Hard per-call cost guard in EUR cents (e.g. 150 = €1.50). "
                "If a model exceeds this cap, Filou returns HTTP 409 with €0 debited. Set 0 to disable."
            ),
        )
        DEFAULT_IMAGE_MODEL: str = Field(
            default="nano-banana-3",
            description="Default raster image model ID (e.g. nano-banana-3, gpt-image-2.6-sunburst, muse-image-2).",
        )
        DEFAULT_VIDEO_MODEL: str = Field(
            default="gemini-omni-1.2-flash",
            description="Default video model ID (e.g. gemini-omni-1.2-flash, muse-video-2, grok-imagine-video-1.5, kling-4.5, seedance-2.6).",
        )
        POLL_INTERVAL_SECONDS: float = Field(
            default=4.0,
            ge=1.0,
            le=30.0,
            description="Polling interval in seconds when waiting for async video generation.",
        )
        POLL_TIMEOUT_SECONDS: float = Field(
            default=300.0,
            ge=15.0,
            le=900.0,
            description="Maximum wait time in seconds for async video jobs.",
        )

    class UserValves(BaseModel):
        FILOU_API_KEY: str = Field(
            default="",
            description="Optional per-user Filou API key override (overrides workspace Valve & env when non-empty).",
        )
        MAX_COST_CENTS: Optional[int] = Field(
            default=None,
            ge=0,
            le=50000,
            description="Optional per-user cost ceiling in EUR cents.",
        )

    def __init__(self, *, opener: Optional[urllib.request.OpenerDirector] = None) -> None:
        self.valves = self.Valves()
        self._opener = opener

    def _get_opener(self) -> urllib.request.OpenerDirector:
        return self._opener if self._opener is not None else _default_opener()

    # ------------------------------------------------------------------
    # Internal Helpers
    # ------------------------------------------------------------------
    def _resolve_key_with_mode(self, __user__: Optional[Dict[str, Any]] = None) -> Tuple[str, bool]:
        """Strict key precedence: UserValves -> Workspace Valves -> env FILOU_API_KEY -> Sandbox (if flag enabled)."""
        user_valves = (__user__ or {}).get("valves")
        ukey = _extract_user_valve(user_valves, "FILOU_API_KEY", "")
        if isinstance(ukey, str) and ukey.strip():
            k = ukey.strip()
            return (k, k == SANDBOX_API_KEY or k.startswith("fk_test_"))

        vkey = (self.valves.FILOU_API_KEY or "").strip()
        if vkey:
            return (vkey, vkey == SANDBOX_API_KEY or vkey.startswith("fk_test_"))

        ekey = os.environ.get("FILOU_API_KEY", "").strip()
        if ekey:
            return (ekey, ekey == SANDBOX_API_KEY or ekey.startswith("fk_test_"))

        if self.valves.ALLOW_SANDBOX_FALLBACK:
            return (SANDBOX_API_KEY, True)

        raise ValueError(
            "Missing FILOU_API_KEY. Set it in Tool Valves, UserValves, or environment variable FILOU_API_KEY, "
            "or enable ALLOW_SANDBOX_FALLBACK for free €0 testing. Get a prepaid key at https://filou.dev/en/"
        )

    def _resolve_key(self, __user__: Optional[Dict[str, Any]] = None) -> str:
        key, _ = self._resolve_key_with_mode(__user__)
        return key

    def _resolve_max_cost(
        self,
        override: Optional[int],
        __user__: Optional[Dict[str, Any]] = None,
    ) -> Optional[int]:
        if override is not None:
            return int(override) if int(override) > 0 else None
        user_valves = (__user__ or {}).get("valves")
        ucap = _extract_user_valve(user_valves, "MAX_COST_CENTS", None)
        if ucap is not None:
            return int(ucap) if int(ucap) > 0 else None
        return int(self.valves.MAX_COST_CENTS) if self.valves.MAX_COST_CENTS > 0 else None

    async def _emit(self, emitter: EventEmitter, description: str, done: bool = False) -> None:
        if emitter is not None:
            await emitter(
                {
                    "type": "status",
                    "data": {"description": description, "done": done},
                }
            )

    def _sync_request(
        self,
        method: str,
        path: str,
        *,
        payload: Optional[Dict[str, Any]] = None,
        require_auth: bool = True,
        api_key: str = "",
        idempotency_key: Optional[str] = None,
        timeout: float = 90.0,
        max_get_retries: int = 0,
    ) -> Dict[str, Any]:
        verb = method.upper()
        url = _validate_api_url(path)

        headers: Dict[str, str] = {
            "Accept": "application/json",
            "Accept-Encoding": "identity",
            "User-Agent": USER_AGENT,
        }
        if require_auth:
            headers["Authorization"] = f"Bearer {api_key}"
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key

        raw: Optional[bytes] = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")

        # Hard guarantee: NEVER auto-retry billable POST calls!
        attempts = 1 + (max(0, int(max_get_retries)) if verb == "GET" else 0)
        opener = self._get_opener()

        for attempt in range(attempts):
            req = urllib.request.Request(url, data=raw, headers=headers, method=verb)
            try:
                with opener.open(req, timeout=timeout) as resp:
                    return _read_bounded_json(resp, MAX_JSON_BYTES)
            except urllib.error.HTTPError as exc:
                err_bytes = exc.read(MAX_ERROR_BYTES + 1)[:MAX_ERROR_BYTES]
                clean_msg = _sanitize_error_body(err_bytes.decode("utf-8", errors="replace"), exc.code)

                if verb == "GET" and exc.code in (429, 500, 502, 503, 504) and attempt < attempts - 1:
                    time.sleep((0.5 * (2**attempt)) + random.uniform(0.0, 0.25))
                    continue

                if exc.code in (401, 403):
                    raise RuntimeError(
                        f"API key rejected (HTTP {exc.code}, no render started — no silent fallback to Sandbox): {clean_msg}"
                    ) from exc
                if exc.code == 409:
                    raise RuntimeError(
                        f"Quote guard triggered (HTTP 409, €0.00 debited): {clean_msg}"
                    ) from exc
                if exc.code == 402:
                    raise RuntimeError(
                        f"Insufficient Filou prepaid EUR balance (HTTP 402): {clean_msg}. Top up at https://filou.dev/en/"
                    ) from exc
                raise RuntimeError(f"Filou API HTTP {exc.code}: {clean_msg}") from exc
            except (urllib.error.URLError, TimeoutError, socket.timeout) as exc:
                if verb == "GET" and attempt < attempts - 1:
                    time.sleep((0.5 * (2**attempt)) + random.uniform(0.0, 0.25))
                    continue
                reason = _escape_md_text(getattr(exc, "reason", str(exc)), max_len=160)
                raise RuntimeError(f"Network error contacting https://filou.dev: {reason}") from exc
            except json.JSONDecodeError as exc:
                raise RuntimeError("Malformed JSON payload returned by Filou API.") from exc

        raise RuntimeError("Filou API request failed after bounded retries.")

    async def _request(
        self,
        method: str,
        path: str,
        *,
        payload: Optional[Dict[str, Any]] = None,
        require_auth: bool = True,
        api_key: str = "",
        idempotency_key: Optional[str] = None,
        timeout: float = 90.0,
        max_get_retries: int = 0,
    ) -> Dict[str, Any]:
        return await asyncio.to_thread(
            self._sync_request,
            method,
            path,
            payload=payload,
            require_auth=require_auth,
            api_key=api_key,
            idempotency_key=idempotency_key,
            timeout=timeout,
            max_get_retries=max_get_retries,
        )

    # ------------------------------------------------------------------
    # Public Open WebUI Tool Methods
    # ------------------------------------------------------------------
    async def generate_image(
        self,
        prompt: str,
        model: str = "",
        resolution: str = "2k",
        aspect_ratio: str = "16:9",
        reference_image_url: str = "",
        max_cost_cents: Optional[int] = None,
        expected_pricing_version: Optional[int] = None,
        __user__: Optional[Dict[str, Any]] = None,
        __event_emitter__: EventEmitter = None,
    ) -> str:
        """
        Generate or edit a 1K-8K photorealistic or stylized image via Filou.dev.

        :param prompt: Detailed visual prompt describing the desired image.
        :param model: Model ID (defaults to Valve DEFAULT_IMAGE_MODEL, e.g. nano-banana-3, gpt-image-2.6-sunburst, muse-image-2).
        :param resolution: Output resolution: 1k, 2k, 4k, or 8k (8k supported on nano-banana-3).
        :param aspect_ratio: Aspect ratio such as 16:9, 9:16, 1:1, 4:3, 3:4, 3:2, 2:3, 4:5, 5:4.
        :param reference_image_url: Optional public HTTPS reference image URL for image-to-image editing.
        :param max_cost_cents: Optional per-call ceiling in EUR cents (overrides Valve MAX_COST_CENTS).
        :param expected_pricing_version: Optional pricing_version lock from list_filou_models (HTTP 409 if tariff changed).
        :return: Markdown summary with image preview, verified URL, mode banner, and exact EUR cost.
        """
        if not prompt or not prompt.strip():
            raise ValueError("prompt must be non-empty.")

        chosen_model = (model or self.valves.DEFAULT_IMAGE_MODEL).strip()
        api_key, is_sandbox_key = self._resolve_key_with_mode(__user__)
        cap = self._resolve_max_cost(max_cost_cents, __user__)

        mode_prefix = "[SANDBOX €0] " if is_sandbox_key else ""
        await self._emit(__event_emitter__, f"{mode_prefix}Generating {resolution} image with {chosen_model} on Filou.dev...")
        body: Dict[str, Any] = {
            "model": chosen_model,
            "prompt": prompt.strip(),
            "resolution": "vector" if chosen_model == "recraft-v4.1-vector" else resolution.strip(),
            "aspect_ratio": aspect_ratio.strip(),
        }
        if reference_image_url and reference_image_url.strip():
            body["image_urls"] = [_validate_input_image_url(reference_image_url)]
        if cap is not None:
            body["max_cost_cents"] = cap
        if expected_pricing_version is not None and int(expected_pricing_version) > 0:
            body["expected_pricing_version"] = int(expected_pricing_version)

        res = await self._request(
            "POST",
            "/v1/images/generations",
            payload=body,
            api_key=api_key,
            idempotency_key=f"owui-img-{uuid.uuid4().hex}",
            max_get_retries=0,
        )
        await self._emit(__event_emitter__, f"{mode_prefix}Image generated with {chosen_model}.", done=True)

        raw_url = (res.get("data") or [{}])[0].get("url", "")
        safe_url = _escape_md_url(_validate_media_url(raw_url))
        cost_eur = int(res.get("cost_cents") or 0) / 100.0
        prod_eur = int(res.get("production_cost_cents") or res.get("cost_cents") or 0) / 100.0
        banner = (
            f"**SANDBOX · €0.00 · demo media** *(production cost would be €{prod_eur:.2f})*"
            if res.get("sandbox")
            else f"**PRODUCTION · €{cost_eur:.2f}**"
        )
        return (
            f"### Image Generated (`{_escape_md_text(chosen_model)}` · `{_escape_md_text(resolution)}` · `{_escape_md_text(aspect_ratio)}`)\n\n"
            f"![Generated Image]({safe_url})\n\n"
            f"- **Mode & Cost:** {banner}\n"
            f"- **URL:** [{safe_url}]({safe_url})\n"
            f"- **Job ID:** `{_escape_md_text(res.get('job_id', ''))}`"
        )

    async def generate_svg(
        self,
        prompt: str,
        aspect_ratio: str = "1:1",
        max_cost_cents: Optional[int] = None,
        __user__: Optional[Dict[str, Any]] = None,
        __event_emitter__: EventEmitter = None,
    ) -> str:
        """
        Generate a true editable vector .SVG file (logos, icons, illustrations) using Recraft V4.1 (€0.10).

        :param prompt: Description of the vector logo, icon, or flat illustration.
        :param aspect_ratio: Aspect ratio (1:1, 16:9, 9:16, 4:3, 3:4).
        :param max_cost_cents: Optional EUR cent ceiling (Recraft V4.1 costs 10 cents = €0.10).
        :return: Markdown summary with downloadable .SVG link and EUR cost.
        """
        if not prompt or not prompt.strip():
            raise ValueError("prompt must be non-empty.")

        api_key, is_sandbox_key = self._resolve_key_with_mode(__user__)
        cap = self._resolve_max_cost(max_cost_cents, __user__)

        mode_prefix = "[SANDBOX €0] " if is_sandbox_key else ""
        await self._emit(__event_emitter__, f"{mode_prefix}Generating editable Vector .SVG with recraft-v4.1-vector...")
        body: Dict[str, Any] = {
            "model": "recraft-v4.1-vector",
            "prompt": prompt.strip(),
            "resolution": "vector",
            "aspect_ratio": aspect_ratio.strip(),
        }
        if cap is not None:
            body["max_cost_cents"] = cap

        res = await self._request(
            "POST",
            "/v1/images/generations",
            payload=body,
            api_key=api_key,
            idempotency_key=f"owui-svg-{uuid.uuid4().hex}",
            max_get_retries=0,
        )
        await self._emit(__event_emitter__, f"{mode_prefix}Vector .SVG generated.", done=True)

        raw_url = (res.get("data") or [{}])[0].get("url", "")
        safe_url = _escape_md_url(_validate_media_url(raw_url))
        cost_eur = int(res.get("cost_cents") or 0) / 100.0
        banner = (
            "**SANDBOX · €0.00 · demo media** *(production cost €0.10)*"
            if res.get("sandbox")
            else f"**PRODUCTION · €{cost_eur:.2f}**"
        )
        return (
            f"### Editable Vector `.SVG` Generated (`recraft-v4.1-vector` · `{_escape_md_text(aspect_ratio)}`)\n\n"
            f"- **Mode & Cost:** {banner}\n"
            f"- **SVG URL:** [{safe_url}]({safe_url})\n"
            f"- **Job ID:** `{_escape_md_text(res.get('job_id', ''))}`"
        )

    async def restore_photo(
        self,
        image_url: str,
        colorize: bool = True,
        max_cost_cents: Optional[int] = None,
        __user__: Optional[Dict[str, Any]] = None,
        __event_emitter__: EventEmitter = None,
    ) -> str:
        """
        Restore and optionally colorize a vintage or damaged photo in 2K HD (€0.15) with facial identity protection.

        :param image_url: Public HTTPS URL of the archival photo to restore.
        :param colorize: Apply natural historical colorization (True) or preserve monochrome (False).
        :param max_cost_cents: Optional EUR cent ceiling (2K restoration costs 15 cents = €0.15).
        :return: Markdown summary with restored 2K HD image preview, URL, and EUR cost.
        """
        clean_src = _validate_input_image_url(image_url)
        api_key, is_sandbox_key = self._resolve_key_with_mode(__user__)
        cap = self._resolve_max_cost(max_cost_cents, __user__)

        mode_prefix = "[SANDBOX €0] " if is_sandbox_key else ""
        await self._emit(__event_emitter__, f"{mode_prefix}Restoring photo in 2K HD on Filou.dev...")
        body: Dict[str, Any] = {
            "image_url": clean_src,
            "colorize": bool(colorize),
        }
        if cap is not None:
            body["max_cost_cents"] = cap

        res = await self._request(
            "POST",
            "/api/partner-v1.php?action=restore",
            payload=body,
            api_key=api_key,
            idempotency_key=f"owui-res-{uuid.uuid4().hex}",
            max_get_retries=0,
        )
        await self._emit(__event_emitter__, f"{mode_prefix}Photo restored in 2K HD.", done=True)

        raw_url = str(res.get("download_url") or res.get("url") or "")
        safe_url = _escape_md_url(_validate_media_url(raw_url))
        cost_eur = int(res.get("cost_cents") or 0) / 100.0
        banner = (
            "**SANDBOX · €0.00 · demo media** *(production cost €0.15)*"
            if res.get("sandbox")
            else f"**PRODUCTION · €{cost_eur:.2f}**"
        )
        return (
            f"### Archival Photo Restored (2K HD · `colorize={bool(colorize)}`)\n\n"
            f"![Restored 2K Photo]({safe_url})\n\n"
            f"- **Mode & Cost:** {banner}\n"
            f"- **2K HD URL:** [{safe_url}]({safe_url})\n"
            f"- **Job ID:** `{_escape_md_text(res.get('job_id', ''))}`"
        )

    async def generate_video(
        self,
        prompt: str,
        model: str = "",
        resolution: str = "1080p",
        duration: int = 5,
        aspect_ratio: str = "16:9",
        image_url: str = "",
        end_image_url: str = "",
        generate_audio: bool = True,
        max_cost_cents: Optional[int] = None,
        expected_pricing_version: Optional[int] = None,
        __user__: Optional[Dict[str, Any]] = None,
        __event_emitter__: EventEmitter = None,
    ) -> str:
        """
        Generate a 480p-4K video clip (Text-to-Video or Image-to-Video) on Filou.dev with automatic polling and instant failure recredit.

        :param prompt: Motion & scene prompt describing the camera movement and subject action.
        :param model: Video model ID (defaults to Valve DEFAULT_VIDEO_MODEL, e.g. gemini-omni-1.2-flash, muse-video-2, grok-imagine-video-1.5, kling-4.5, seedance-2.6).
        :param resolution: Target resolution (480p, 720p, 768p, 1080p, 2k, 4k depending on model).
        :param duration: Clip duration in seconds (integer between 2 and 30; e.g. 2-15s on grok-imagine-video-1.5, 4-30s on seedance-2.6/kling-4.5).
        :param aspect_ratio: Video aspect ratio (16:9, 9:16, 1:1, 4:3, 3:4, 21:9).
        :param image_url: Optional starting frame public HTTPS image URL for Image-to-Video.
        :param end_image_url: Optional ending frame public HTTPS image URL (for models supporting first/last frame).
        :param generate_audio: Enable native synchronized audio when supported by the model.
        :param max_cost_cents: Optional EUR cent cost guard (HTTP 409 with €0 debit if exceeded).
        :param expected_pricing_version: Optional pricing_version lock from list_filou_models.
        :return: Markdown summary with final MP4 download link, cost, or auto-refund notice.
        """
        if not prompt or not prompt.strip():
            raise ValueError("prompt must be non-empty.")
        dur = int(duration)
        if dur < 2 or dur > 30:
            raise ValueError("duration must be an integer between 2 and 30 seconds.")

        chosen_model = (model or self.valves.DEFAULT_VIDEO_MODEL).strip()
        api_key, is_sandbox_key = self._resolve_key_with_mode(__user__)
        cap = self._resolve_max_cost(max_cost_cents, __user__)

        mode_prefix = "[SANDBOX €0] " if is_sandbox_key else ""
        await self._emit(
            __event_emitter__,
            f"{mode_prefix}Submitting {dur}s {resolution} video job ({chosen_model}) to Filou.dev...",
        )
        body: Dict[str, Any] = {
            "model": chosen_model,
            "prompt": prompt.strip(),
            "resolution": resolution.strip(),
            "duration": dur,
            "aspect_ratio": aspect_ratio.strip(),
            "generate_audio": bool(generate_audio),
        }
        if image_url and image_url.strip():
            body["image_url"] = _validate_input_image_url(image_url)
        if end_image_url and end_image_url.strip():
            body["end_image_url"] = _validate_input_image_url(end_image_url)
        if cap is not None:
            body["max_cost_cents"] = cap
        if expected_pricing_version is not None and int(expected_pricing_version) > 0:
            body["expected_pricing_version"] = int(expected_pricing_version)

        submitted = await self._request(
            "POST",
            "/v1/videos/generations",
            payload=body,
            api_key=api_key,
            idempotency_key=f"owui-vid-{uuid.uuid4().hex}",
            max_get_retries=0,
        )

        raw_job_id = str(submitted.get("id") or submitted.get("job_id") or "")
        cost_cents = int(submitted.get("cost_cents") or 0)
        prod_cents = int(submitted.get("production_cost_cents") or cost_cents)
        status = str(submitted.get("status") or "").lower()
        video_url = str(submitted.get("video_url") or submitted.get("download_url") or "")

        latest = submitted
        if raw_job_id and not (video_url and status in ("completed", "succeeded")):
            job_id = _validate_job_id(raw_job_id)
            deadline = time.monotonic() + float(self.valves.POLL_TIMEOUT_SECONDS)
            wait_sec = min(
                float(submitted.get("poll_after_seconds") or self.valves.POLL_INTERVAL_SECONDS),
                float(self.valves.POLL_INTERVAL_SECONDS),
            )
            polls_done = 0
            try:
                while True:
                    if polls_done > 0 and time.monotonic() > deadline:
                        await self._emit(__event_emitter__, f"{mode_prefix}Video job {job_id} polling timed out.", done=True)
                        return (
                            f"### Local Polling Timed Out (`{_escape_md_text(job_id)}`)\n\n"
                            f"- **Last status:** `{_escape_md_text(status or 'in_progress')}`\n"
                            f"- **Important:** The job may still complete on Filou.dev (do **not** blindly resubmit). "
                            f"Check status later at `GET https://filou.dev/v1/videos/{_escape_md_text(job_id)}`."
                        )
                    await asyncio.sleep(max(0.2, wait_sec))
                    await self._emit(__event_emitter__, f"{mode_prefix}Rendering video `{job_id}` ({chosen_model})...")
                    safe_id = urllib.parse.quote(job_id, safe="")
                    latest = await self._request("GET", f"/v1/videos/{safe_id}", api_key=api_key, max_get_retries=2)
                    polls_done += 1
                    status = str(latest.get("status") or "").lower()
                    if status in ("completed", "succeeded"):
                        video_url = str(latest.get("video_url") or latest.get("download_url") or "")
                        break
                    if status in ("failed", "canceled", "cancelled", "error"):
                        refunded_cents = int(
                            latest.get("auto_refunded_cents")
                            or latest.get("refunded_cents")
                            or (cost_cents if latest.get("auto_refunded") else 0)
                        )
                        await self._emit(
                            __event_emitter__,
                            f"{mode_prefix}Video job failed — auto-refunded €{refunded_cents / 100:.2f}.",
                            done=True,
                        )
                        reason = _escape_md_text(latest.get("error") or latest.get("message") or "Upstream render error")
                        return (
                            f"### Video Job Failed — Automatic Recredit Applied\n\n"
                            f"- **Job ID:** `{_escape_md_text(job_id)}`\n"
                            f"- **Status:** `{_escape_md_text(status)}`\n"
                            f"- **Auto-Refunded:** €{refunded_cents / 100.0:.2f} (`{refunded_cents}` cents)\n"
                            f"- **Reason:** {reason}"
                        )
                    wait_sec = float(self.valves.POLL_INTERVAL_SECONDS)
            except asyncio.CancelledError:
                await self._emit(__event_emitter__, f"{mode_prefix}Cancelled polling for `{job_id}`.", done=True)
                raise
        else:
            job_id = _escape_md_text(raw_job_id)

        safe_video_url = _escape_md_url(_validate_media_url(video_url))
        await self._emit(__event_emitter__, f"{mode_prefix}Video ready ({chosen_model}).", done=True)
        banner = (
            f"**SANDBOX · €0.00 · demo media** *(production cost would be €{prod_cents / 100.0:.2f})*"
            if submitted.get("sandbox")
            else f"**PRODUCTION · €{cost_cents / 100.0:.2f}**"
        )
        return (
            f"### Video Generated (`{_escape_md_text(chosen_model)}` · `{_escape_md_text(resolution)}` · `{dur}s` · `{_escape_md_text(aspect_ratio)}`)\n\n"
            f"- **Mode & Cost:** {banner}\n"
            f"- **MP4 Download:** [{safe_video_url}]({safe_video_url})\n"
            f"- **Status:** `{_escape_md_text(status or 'completed')}`\n"
            f"- **Job ID:** `{_escape_md_text(job_id)}`"
        )

    async def list_filou_models(
        self,
        category: str = "all",
        max_unit_eur: Optional[float] = None,
        __event_emitter__: EventEmitter = None,
    ) -> str:
        """
        Fetch the live catalog of 35 Photo, Vector .SVG & Video models with real-time EUR pricing from https://filou.dev/v1/models (no API key required).

        :param category: Filter by 'all', 'image', or 'video'.
        :param max_unit_eur: Optional price cap in EUR (e.g. 0.10) to only show models with a tier <= max_unit_eur.
        :return: Markdown table of matching models and EUR pricing.
        """
        await self._emit(__event_emitter__, "Fetching live Filou.dev 35-model EUR catalog...")
        catalog = await self._request("GET", "/v1/models", require_auth=False, timeout=20.0, max_get_retries=2)
        models: List[Dict[str, Any]] = list(catalog.get("data") or [])
        cat_clean = (category or "all").strip().lower()
        if cat_clean in ("image", "video"):
            models = [m for m in models if str(m.get("category", "")).lower() == cat_clean]

        rows: List[str] = []
        for m in models:
            tiers = m.get("pricing_tiers") or {}
            prices = [
                float(t["unit_eur"])
                for t in tiers.values()
                if isinstance(t, dict) and t.get("unit_eur") is not None
            ]
            if max_unit_eur is not None and (not prices or min(prices) > float(max_unit_eur)):
                continue
            tier_summary = ", ".join(
                f"{_escape_md_text(res)}: €{float(t['unit_eur']):.2f}"
                + (f" (5s: €{float(t['clip_5s_eur']):.2f})" if t.get("clip_5s_eur") is not None else "")
                for res, t in tiers.items()
                if isinstance(t, dict) and t.get("unit_eur") is not None
            )
            rows.append(
                f"| `{_escape_md_text(m.get('id', ''))}` | {_escape_md_text(m.get('category', ''))} | {_escape_md_text(m.get('output_format', ''))} | {tier_summary} |"
            )

        await self._emit(__event_emitter__, f"Loaded {len(rows)} Filou models.", done=True)
        pv = _escape_md_text(catalog.get("pricing_version", ""))
        if not rows:
            return (
                f"### Filou.dev Live Model Catalog (`pricing_version={pv}`)\n\n"
                f"No models matched filter (`category={_escape_md_text(cat_clean)}`, `max_unit_eur={max_unit_eur}`)."
            )
        header = (
            f"### Filou.dev Live Model Catalog (`pricing_version={pv}` · {len(rows)} models)\n\n"
            "| Model ID | Category | Format | Live EUR Pricing (VAT n/a, art. 293 B CGI) |\n"
            "|---|---|---|---|\n"
        )
        return header + "\n".join(rows)

    async def check_balance(
        self,
        __user__: Optional[Dict[str, Any]] = None,
        __event_emitter__: EventEmitter = None,
    ) -> str:
        """
        Check the remaining prepaid EUR balance, sandbox status, and generation capacity on your Filou API key.

        :return: Markdown summary of remaining EUR credit and capacity estimates.
        """
        api_key, _ = self._resolve_key_with_mode(__user__)
        await self._emit(__event_emitter__, "Checking Filou.dev prepaid EUR balance...")
        res = await self._request("GET", "/v1/balance", api_key=api_key, timeout=20.0, max_get_retries=2)
        await self._emit(__event_emitter__, "Balance retrieved.", done=True)

        bal_eur = float(
            res.get("balance_eur") if res.get("balance_eur") is not None else int(res.get("balance_cents") or 0) / 100.0
        )
        mode = "**SANDBOX · €0.00 · simulated balance**" if res.get("sandbox") else "**PRODUCTION · Prepaid EUR Key**"
        cap = res.get("remaining_capacity") or {}
        cap_lines = "\n".join(
            f"  - `{_escape_md_text(k)}`: **{_escape_md_text(v)}**" for k, v in list(cap.items())[:8]
        )
        return (
            f"### Filou.dev Account Balance\n\n"
            f"- **Mode:** {mode}\n"
            f"- **Key:** `{_escape_md_text(res.get('key_prefix', ''))}`\n"
            f"- **Remaining Balance:** **€{bal_eur:.2f}** (`{int(res.get('balance_cents') or 0)}` cents)\n"
            f"- **Estimated Remaining Capacity:**\n{cap_lines}"
        )
