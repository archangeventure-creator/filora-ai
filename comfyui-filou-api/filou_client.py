# SPDX-License-Identifier: MIT
"""Zero-dependency hardened HTTP client for the Filou.dev API (/v1 & Enriched Studio tools).

Security & reliability guarantees:
- Immutable API origin (`https://filou.dev`) — Bearer tokens can never be redirected or
  exfiltrated to third-party hosts.
- Dedicated unauthenticated media downloader restricted to explicit Filou/Filora HTTPS hosts
  (`filou.dev`, `filora.studio`, `filora.fr`), `Accept-Encoding: identity`, redirects disabled,
  bounded streaming reads, and atomic file writes (`.tmp` -> `os.replace`).
- Explicit custom `User-Agent` (`ComfyUI-Filou/2.2.0`) compatible with Cloudflare WAF.
- Bounded retries (backoff + jitter + `Retry-After`) strictly on idempotent GET calls;
  ZERO automatic retries on billable POST endpoints (`Idempotency-Key` sent on every POST).
- Thread-safe `/v1/models` catalog cache (`threading.Lock`, network I/O outside lock).
- `max_cost_cents`, `expected_pricing_version` quote lock, and `auto_refunded_cents` tracking.
"""

from __future__ import annotations

import ipaddress
import json
import os
import random
import re
import socket
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

__version__ = "2.2.0"

API_ORIGIN = "https://filou.dev"
DEFAULT_BASE_URL = f"{API_ORIGIN}/v1"
SANDBOX_API_KEY = "fk_test_filora_sandbox_000000000000000000000000"
USER_AGENT = f"ComfyUI-Filou/{__version__}"

# Strict allowlist for unauthenticated media downloads returned by Filou API / Sandbox.
MEDIA_ALLOWED_HOSTS = frozenset({"filou.dev", "filora.studio", "filora.fr"})

# Strict local safety caps (independent of Content-Length).
CHUNK_SIZE_BYTES = 64 * 1024
MAX_JSON_BYTES = 2 * 1024 * 1024
MAX_ERROR_BYTES = 16 * 1024
MAX_SVG_BYTES = 5 * 1024 * 1024
MAX_IMAGE_BYTES = 32 * 1024 * 1024
MAX_VIDEO_BYTES = 256 * 1024 * 1024
MAX_DATA_URI_BYTES = 12 * 1024 * 1024

_JOB_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
_IDEM_KEY_RE = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")
_DATA_URI_RE = re.compile(r"^data:image/(png|jpeg|jpg|webp);base64,[A-Za-z0-9+/=\s]+$", re.IGNORECASE)
_HTML_TAG_RE = re.compile(r"<[^>]+>")

# Fallback catalogs used when ComfyUI boots offline; synced against live /v1/models (v238.1).
FALLBACK_IMAGE_MODELS: List[str] = [
    "nano-banana-3",
    "gpt-image-2.6-sunburst",
    "recraft-v4.1-vector",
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

FALLBACK_VIDEO_MODELS: List[str] = [
    "gemini-omni-1.2-flash",
    "kling-4.5",
    "seedance-2.6",
    "muse-video-2",
    "grok-imagine-video-1.5",
    "kling-4.5-multi",
    "seedance-2.6-flash",
    "pixverse-v7",
    "happywan-prime",
    "happywan",
    "kling-4.0",
    "kling-4.0-flash",
    "omni-fast",
    "magi-2",
    "minimax-h3",
    "minimax-h3-max",
    "wan-3.0",
    "wan-3.0-prime",
]

_ALLOWED_API_PATHS = (
    "/v1/health",
    "/v1/models",
    "/v1/balance",
    "/v1/images/generations",
    "/v1/images/edits",
    "/v1/videos/generations",
    "/v1/videos/",
    "/api/partner-v1.php?action=restore",
    "/api/partner-v1.php?action=animate",
    "/api/partner-v1.php?action=balance",
    "/api/partner-v1.php?action=catalog",
    "/api/partner-v1.php?action=estimate",
)


class FilouAPIError(RuntimeError):
    """Base exception for Filou.dev API errors."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 0,
        code: str = "api_error",
        payload: Optional[Dict[str, Any]] = None,
        request_id: str = "",
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.payload = payload or {}
        self.request_id = request_id


class FilouSecurityError(FilouAPIError):
    """Raised on SSRF, disallowed redirect, untrusted origin, or path traversal attempts."""


class FilouAuthError(FilouAPIError):
    """Raised on missing/invalid API key (HTTP 401/403)."""


class FilouInsufficientBalanceError(FilouAPIError):
    """Raised on insufficient prepaid EUR balance (HTTP 402)."""


class FilouPriceMismatchError(FilouAPIError):
    """Raised when max_cost_cents or expected_pricing_version fails (HTTP 409, €0 debited)."""


class FilouJobFailedError(FilouAPIError):
    """Raised when an async video job fails, preserving auto_refunded_cents details."""

    def __init__(
        self,
        message: str,
        *,
        job_id: str = "",
        auto_refunded_cents: int = 0,
        payload: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(message, status_code=200, code="job_failed", payload=payload)
        self.job_id = job_id
        self.auto_refunded_cents = auto_refunded_cents


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Block all HTTP redirects so Bearer tokens and downloads never leave verified origins."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[override]
        raise FilouSecurityError(
            f"Refusing HTTP {code} redirect during Filou request (security policy: redirects disabled).",
            status_code=int(code),
            code="redirect_blocked",
        )


def _default_opener() -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(_NoRedirectHandler())


def _normalize_host(hostname: Optional[str]) -> str:
    if not hostname:
        return ""
    return hostname.strip().lower().rstrip(".")


def validate_media_url(url: str) -> str:
    """Validate that a media download URL belongs strictly to an allowed Filou/Filora HTTPS origin."""
    clean = (url or "").strip()
    if not clean or any(ord(c) < 32 or ord(c) == 127 or c.isspace() or c in "()[]<>\"'" for c in clean):
        raise FilouSecurityError("Invalid or empty media download URL.", code="invalid_media_url")

    parsed = urllib.parse.urlparse(clean)
    if parsed.scheme != "https":
        raise FilouSecurityError(
            f"Refusing non-HTTPS media download URL scheme '{parsed.scheme}'.",
            code="insecure_media_scheme",
        )
    if parsed.username is not None or parsed.password is not None:
        raise FilouSecurityError("Refusing media URL containing embedded credentials.", code="media_url_userinfo")

    host = _normalize_host(parsed.hostname)
    if host not in MEDIA_ALLOWED_HOSTS:
        raise FilouSecurityError(
            f"Refusing media download from untrusted host '{host}'. Allowed hosts: {sorted(MEDIA_ALLOWED_HOSTS)}.",
            code="untrusted_media_host",
        )
    if parsed.port not in (None, 443):
        raise FilouSecurityError(
            f"Refusing media download on non-standard HTTPS port {parsed.port}.",
            code="disallowed_media_port",
        )
    return clean


def validate_input_image_url(url: str, *, allow_data_uri: bool = True) -> str:
    """Validate user-supplied reference/source image URLs (HTTPS public host or bounded image data URI)."""
    clean = (url or "").strip()
    if not clean or any(ord(c) < 32 or ord(c) == 127 for c in clean):
        raise ValueError("Reference image URL must be a non-empty single-line HTTPS URL.")

    if allow_data_uri and clean.lower().startswith("data:"):
        if len(clean.encode("ascii", errors="ignore")) > MAX_DATA_URI_BYTES:
            raise ValueError(f"Inline data URI exceeds maximum allowed size ({MAX_DATA_URI_BYTES // (1024 * 1024)} MiB).")
        if not _DATA_URI_RE.match(clean):
            raise ValueError("Unsupported data URI format (only base64 PNG/JPEG/WebP allowed).")
        return clean

    parsed = urllib.parse.urlparse(clean)
    if parsed.scheme != "https":
        raise ValueError(f"Only HTTPS image URLs are allowed (got scheme '{parsed.scheme}').")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("Image URL must not contain embedded userinfo/credentials.")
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


def validate_job_id(job_id: str) -> str:
    """Ensure video job_id matches strict safe identifier format before path interpolation."""
    clean = (job_id or "").strip()
    if not _JOB_ID_RE.match(clean):
        raise FilouSecurityError(
            "Invalid Filou job_id format returned or supplied.",
            code="invalid_job_id",
        )
    return clean


def _sanitize_idempotency_key(key: Optional[str], prefix: str) -> str:
    clean = (key or "").strip()
    if not clean:
        return f"{prefix}-{uuid.uuid4().hex}"
    if not _IDEM_KEY_RE.match(clean):
        raise ValueError(
            "idempotency_key must be 1-128 chars matching [A-Za-z0-9._:-] (no spaces or control characters)."
        )
    return clean


def _sanitize_error_message(raw_text: str, status_code: int) -> Tuple[str, str, str, Dict[str, Any]]:
    """Parse JSON error safely and strip raw Cloudflare/HTML pages."""
    snippet = (raw_text or "")[:MAX_ERROR_BYTES]
    try:
        parsed = json.loads(snippet)
    except json.JSONDecodeError:
        stripped = _HTML_TAG_RE.sub(" ", snippet)
        collapsed = " ".join(stripped.split())[:240]
        if status_code == 403 and ("cloudflare" in collapsed.lower() or "attention required" in collapsed.lower() or "<html" in snippet.lower()):
            return (
                "Edge WAF rejected the request (HTTP 403). Verify User-Agent and API key.",
                "edge_waf_blocked",
                "",
                {},
            )
        return (collapsed or f"HTTP {status_code} error", f"http_{status_code}", "", {})

    if not isinstance(parsed, dict):
        return (f"HTTP {status_code} error", f"http_{status_code}", "", {})

    err_obj = parsed.get("error")
    if isinstance(err_obj, dict):
        msg = str(err_obj.get("message") or err_obj.get("code") or f"HTTP {status_code}")
        code = str(err_obj.get("code") or f"http_{status_code}")
    else:
        msg = str(parsed.get("message") or parsed.get("error") or f"HTTP {status_code}")
        code = str(parsed.get("code") or f"http_{status_code}")
    req_id = str(parsed.get("request_id") or "")
    return (msg[:300], code[:64], req_id[:128], parsed)


def _read_bounded_stream(resp: Any, max_bytes: int) -> bytes:
    """Read an HTTP response stream in fixed chunks, enforcing a strict cumulative byte cap."""
    cl_header = resp.headers.get("Content-Length") if hasattr(resp, "headers") and resp.headers else None
    if cl_header is not None:
        try:
            declared = int(str(cl_header).strip())
            if declared > max_bytes:
                raise FilouAPIError(
                    f"Response size ({declared} bytes) exceeds local safety limit ({max_bytes} bytes).",
                    code="response_too_large",
                )
        except ValueError:
            pass

    buf = bytearray()
    while True:
        chunk = resp.read(CHUNK_SIZE_BYTES)
        if not chunk:
            break
        buf.extend(chunk)
        if len(buf) > max_bytes:
            raise FilouAPIError(
                f"Streamed response exceeded local safety limit ({max_bytes} bytes).",
                code="response_too_large",
            )
    return bytes(buf)


def _read_local_key_file() -> str:
    """Read an optional local API key file (~/.filou/api_key) when FILOU_API_KEY env is unset."""
    path = os.path.join(os.path.expanduser("~"), ".filou", "api_key")
    try:
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as fh:
                return fh.readline().strip()
    except OSError:
        return ""
    return ""


def _parse_retry_after(headers: Any, default_wait: float, max_wait: float) -> float:
    if headers is None:
        return min(default_wait, max_wait)
    raw = headers.get("Retry-After")
    if raw is None:
        return min(default_wait, max_wait)
    try:
        secs = float(str(raw).strip())
        return max(0.1, min(secs, max_wait))
    except ValueError:
        return min(default_wait, max_wait)


@dataclass
class FilouClient:
    """Thread-safe hardened HTTP client pinned strictly to https://filou.dev."""

    api_key: str = ""
    timeout: float = 90.0
    models_cache_ttl: float = 300.0
    allow_sandbox_fallback: bool = False
    opener: Optional[urllib.request.OpenerDirector] = field(default=None, repr=False)
    sleep_fn: Callable[[float], None] = field(default=time.sleep, repr=False)
    _models_cache: Optional[Dict[str, Any]] = field(default=None, init=False, repr=False)
    _models_cache_ts: float = field(default=0.0, init=False, repr=False)
    _cache_lock: threading.Lock = field(default_factory=threading.Lock, init=False, repr=False)

    def _get_opener(self) -> urllib.request.OpenerDirector:
        return self.opener if self.opener is not None else _default_opener()

    def resolve_api_key_with_mode(
        self,
        override: str = "",
        *,
        allow_empty: bool = False,
        allow_sandbox_fallback: Optional[bool] = None,
    ) -> Tuple[str, bool]:
        """Resolve key in strict precedence: explicit -> env FILOU_API_KEY -> ~/.filou/api_key -> sandbox (if opted-in).

        Returns `(key, is_sandbox_key)`. Never silently falls back if an explicit/env key fails auth.
        """
        use_sb = self.allow_sandbox_fallback if allow_sandbox_fallback is None else bool(allow_sandbox_fallback)
        key = (
            (override or "").strip()
            or (self.api_key or "").strip()
            or os.environ.get("FILOU_API_KEY", "").strip()
            or _read_local_key_file()
        )
        if key:
            return (key, key == SANDBOX_API_KEY or key.startswith("fk_test_"))
        if allow_empty:
            return ("", False)
        if use_sb:
            return (SANDBOX_API_KEY, True)
        raise FilouAuthError(
            "Missing Filou API key. Set the FILOU_API_KEY environment variable (recommended) or "
            "create ~/.filou/api_key, or enable sandbox mode for €0 testing. "
            "Get a prepaid EUR key (from €10, zero subscription) at https://filou.dev/en/",
            status_code=401,
            code="missing_api_key",
        )

    def resolve_api_key(self, override: str = "", allow_empty: bool = False) -> str:
        key, _ = self.resolve_api_key_with_mode(override, allow_empty=allow_empty)
        return key

    def _build_api_url(self, path: str) -> str:
        """Build an immutable https://filou.dev API URL from an allowlisted relative path."""
        clean = (path or "").strip()
        if not clean.startswith("/") or clean.startswith("//"):
            raise FilouSecurityError(
                "API path must be a relative Filou endpoint starting with '/'.",
                code="invalid_api_path",
            )
        if not any(clean == allowed or (allowed.endswith("/") and clean.startswith(allowed)) for allowed in _ALLOWED_API_PATHS):
            raise FilouSecurityError(
                f"Disallowed Filou API endpoint path: '{clean}'.",
                code="disallowed_api_path",
            )
        url = f"{API_ORIGIN}{clean}"
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme != "https" or _normalize_host(parsed.hostname) != "filou.dev" or parsed.port not in (None, 443):
            raise FilouSecurityError("API request escaped immutable https://filou.dev origin.", code="origin_mismatch")
        return url

    def _request(
        self,
        method: str,
        path: str,
        *,
        payload: Optional[Dict[str, Any]] = None,
        api_key: str = "",
        require_auth: bool = True,
        idempotency_key: Optional[str] = None,
        timeout: Optional[float] = None,
        max_get_retries: int = 0,
    ) -> Dict[str, Any]:
        verb = method.upper()
        url = self._build_api_url(path)

        headers: Dict[str, str] = {
            "Accept": "application/json",
            "Accept-Encoding": "identity",
            "User-Agent": USER_AGENT,
        }
        key = self.resolve_api_key(api_key, allow_empty=not require_auth)
        if key and require_auth:
            headers["Authorization"] = f"Bearer {key}"

        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key.strip()

        raw_body: Optional[bytes] = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            raw_body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

        # Hard guarantee: NEVER retry non-GET (billable POST) calls automatically.
        attempts = 1 + (max(0, int(max_get_retries)) if verb == "GET" else 0)
        req_timeout = float(timeout or self.timeout)
        opener = self._get_opener()

        for attempt in range(attempts):
            req = urllib.request.Request(url, data=raw_body, headers=headers, method=verb)
            try:
                with opener.open(req, timeout=req_timeout) as resp:
                    raw_resp = _read_bounded_stream(resp, MAX_JSON_BYTES)
                    text = raw_resp.decode("utf-8", errors="replace")
                    if not text.strip():
                        return {}
                    parsed = json.loads(text)
                    if not isinstance(parsed, dict):
                        raise FilouAPIError("Unexpected non-object JSON payload from Filou API.", code="invalid_json")
                    return parsed
            except FilouAPIError:
                raise
            except urllib.error.HTTPError as exc:
                err_bytes = exc.read(MAX_ERROR_BYTES + 1)[:MAX_ERROR_BYTES]
                err_body = err_bytes.decode("utf-8", errors="replace")
                msg, code, req_id, parsed = _sanitize_error_message(err_body, exc.code)

                if verb == "GET" and exc.code in (429, 500, 502, 503, 504) and attempt < attempts - 1:
                    backoff = (0.5 * (2**attempt)) + random.uniform(0.0, 0.25)
                    wait_s = _parse_retry_after(exc.headers, backoff, max_wait=10.0)
                    self.sleep_fn(wait_s)
                    continue

                if exc.code in (401, 403):
                    raise FilouAuthError(
                        f"Filou auth error ({exc.code}, no render started): {msg}",
                        status_code=exc.code,
                        code=code,
                        payload=parsed,
                        request_id=req_id,
                    ) from exc
                if exc.code == 402:
                    raise FilouInsufficientBalanceError(
                        f"Insufficient Filou prepaid balance ({exc.code}): {msg}. Top up at https://filou.dev/en/",
                        status_code=exc.code,
                        code=code,
                        payload=parsed,
                        request_id=req_id,
                    ) from exc
                if exc.code == 409:
                    raise FilouPriceMismatchError(
                        f"Filou quote guard triggered ({exc.code}, €0.00 debited): {msg}",
                        status_code=exc.code,
                        code=code,
                        payload=parsed,
                        request_id=req_id,
                    ) from exc
                raise FilouAPIError(
                    f"Filou API HTTP {exc.code}: {msg}",
                    status_code=exc.code,
                    code=code,
                    payload=parsed,
                    request_id=req_id,
                ) from exc
            except (urllib.error.URLError, TimeoutError, socket.timeout) as exc:
                if verb == "GET" and attempt < attempts - 1:
                    self.sleep_fn((0.5 * (2**attempt)) + random.uniform(0.0, 0.25))
                    continue
                reason = getattr(exc, "reason", str(exc))
                raise FilouAPIError(
                    f"Network error contacting https://filou.dev ({path}): {reason}",
                    code="network_error",
                ) from exc
            except json.JSONDecodeError as exc:
                raise FilouAPIError("Malformed JSON response from Filou API.", code="invalid_json") from exc

        raise FilouAPIError(f"Request failed after {attempts} attempts.", code="network_error")

    # ------------------------------------------------------------------
    # Discovery & Account (GET — safe bounded retry)
    # ------------------------------------------------------------------
    def list_models(
        self,
        *,
        category: Optional[str] = None,
        force_refresh: bool = False,
    ) -> Dict[str, Any]:
        """Fetch live /v1/models catalog (no API key required, thread-safe TTL cache)."""
        now = time.monotonic()
        with self._cache_lock:
            if (
                not force_refresh
                and self._models_cache is not None
                and (now - self._models_cache_ts) < self.models_cache_ttl
            ):
                catalog = self._models_cache
            else:
                catalog = None

        if catalog is None:
            fresh = self._request("GET", "/v1/models", require_auth=False, timeout=20.0, max_get_retries=2)
            with self._cache_lock:
                self._models_cache = fresh
                self._models_cache_ts = time.monotonic()
                catalog = fresh

        if category and category.lower() in ("image", "video"):
            filtered = [
                m for m in catalog.get("data", [])
                if str(m.get("category", "")).lower() == category.lower()
            ]
            result = dict(catalog)
            result["data"] = filtered
            result["filtered_count"] = len(filtered)
            return result
        return catalog

    def get_balance(self, *, api_key: str = "") -> Dict[str, Any]:
        """Query prepaid EUR balance and remaining capacity (`GET /v1/balance`)."""
        return self._request("GET", "/v1/balance", api_key=api_key, require_auth=True, timeout=20.0, max_get_retries=2)

    # ------------------------------------------------------------------
    # Generation & Restoration (POST — zero auto-retry, mandatory Idempotency-Key)
    # ------------------------------------------------------------------
    def generate_image(
        self,
        *,
        prompt: str,
        model: str = "nano-banana-3",
        resolution: str = "2k",
        aspect_ratio: str = "16:9",
        image_urls: Optional[List[str]] = None,
        max_cost_cents: Optional[int] = None,
        expected_pricing_version: Optional[int] = None,
        idempotency_key: Optional[str] = None,
        api_key: str = "",
    ) -> Dict[str, Any]:
        """Generate a 1K-8K raster image or editable Vector .SVG (`POST /v1/images/generations`)."""
        if not prompt or not prompt.strip():
            raise ValueError("prompt must be non-empty")

        resolved_resolution = "vector" if model == "recraft-v4.1-vector" else resolution
        body: Dict[str, Any] = {
            "model": model.strip(),
            "prompt": prompt.strip(),
            "resolution": resolved_resolution,
            "aspect_ratio": aspect_ratio,
        }
        if image_urls:
            clean_urls = [validate_input_image_url(u, allow_data_uri=True) for u in image_urls if u and u.strip()]
            if clean_urls:
                body["image_urls"] = clean_urls
        if max_cost_cents is not None and max_cost_cents > 0:
            body["max_cost_cents"] = int(max_cost_cents)
        if expected_pricing_version is not None and expected_pricing_version > 0:
            body["expected_pricing_version"] = int(expected_pricing_version)

        idem = _sanitize_idempotency_key(idempotency_key, "comfy-img")
        return self._request(
            "POST",
            "/v1/images/generations",
            payload=body,
            api_key=api_key,
            idempotency_key=idem,
            timeout=120.0,
            max_get_retries=0,
        )

    def restore_photo(
        self,
        *,
        image_url: str,
        colorize: bool = True,
        max_cost_cents: Optional[int] = None,
        idempotency_key: Optional[str] = None,
        api_key: str = "",
    ) -> Dict[str, Any]:
        """Restore and optionally colorize an archival photo in 2K HD (€0.15)."""
        clean_url = validate_input_image_url(image_url, allow_data_uri=False)
        body: Dict[str, Any] = {
            "image_url": clean_url,
            "colorize": bool(colorize),
        }
        if max_cost_cents is not None and max_cost_cents > 0:
            body["max_cost_cents"] = int(max_cost_cents)
        idem = _sanitize_idempotency_key(idempotency_key, "comfy-res")
        return self._request(
            "POST",
            "/api/partner-v1.php?action=restore",
            payload=body,
            api_key=api_key,
            idempotency_key=idem,
            timeout=120.0,
            max_get_retries=0,
        )

    def create_video(
        self,
        *,
        prompt: str,
        model: str = "gemini-omni-1.2-flash",
        resolution: str = "1080p",
        duration: int = 5,
        aspect_ratio: str = "16:9",
        image_url: str = "",
        end_image_url: str = "",
        generate_audio: bool = True,
        max_cost_cents: Optional[int] = None,
        expected_pricing_version: Optional[int] = None,
        idempotency_key: Optional[str] = None,
        api_key: str = "",
    ) -> Dict[str, Any]:
        """Submit an async video generation job (`POST /v1/videos/generations`)."""
        if not prompt or not prompt.strip():
            raise ValueError("prompt must be non-empty")
        dur = int(duration)
        if dur < 2 or dur > 30:
            raise ValueError("duration must be an integer between 2 and 30 seconds.")
        body: Dict[str, Any] = {
            "model": model.strip(),
            "prompt": prompt.strip(),
            "resolution": resolution,
            "duration": dur,
            "aspect_ratio": aspect_ratio,
            "generate_audio": bool(generate_audio),
        }
        if image_url and image_url.strip():
            body["image_url"] = validate_input_image_url(image_url, allow_data_uri=False)
        if end_image_url and end_image_url.strip():
            body["end_image_url"] = validate_input_image_url(end_image_url, allow_data_uri=False)
        if max_cost_cents is not None and max_cost_cents > 0:
            body["max_cost_cents"] = int(max_cost_cents)
        if expected_pricing_version is not None and expected_pricing_version > 0:
            body["expected_pricing_version"] = int(expected_pricing_version)

        idem = _sanitize_idempotency_key(idempotency_key, "comfy-vid")
        return self._request(
            "POST",
            "/v1/videos/generations",
            payload=body,
            api_key=api_key,
            idempotency_key=idem,
            timeout=90.0,
            max_get_retries=0,
        )

    def get_video(self, job_id: str, *, api_key: str = "") -> Dict[str, Any]:
        """Poll video job status (`GET /v1/videos/{id}`) with bounded retry on transient 429/5xx."""
        safe_id = urllib.parse.quote(validate_job_id(job_id), safe="")
        return self._request("GET", f"/v1/videos/{safe_id}", api_key=api_key, timeout=30.0, max_get_retries=2)

    def _interruptible_sleep(
        self,
        total_seconds: float,
        sleep_fn: Callable[[float], None],
        interrupt_check: Optional[Callable[[], None]] = None,
    ) -> None:
        """Sleep in <= 1.0s slices so ComfyUI Cancel stops polling immediately."""
        remaining = max(0.0, float(total_seconds))
        while remaining > 0.0:
            if interrupt_check is not None:
                interrupt_check()
            step = min(1.0, remaining)
            sleep_fn(step)
            remaining -= step
        if interrupt_check is not None:
            interrupt_check()

    def generate_video_and_wait(
        self,
        *,
        prompt: str,
        model: str = "gemini-omni-1.2-flash",
        resolution: str = "1080p",
        duration: int = 5,
        aspect_ratio: str = "16:9",
        image_url: str = "",
        end_image_url: str = "",
        generate_audio: bool = True,
        max_cost_cents: Optional[int] = None,
        expected_pricing_version: Optional[int] = None,
        idempotency_key: Optional[str] = None,
        poll_interval_sec: float = 5.0,
        timeout_sec: float = 360.0,
        api_key: str = "",
        sleep_fn: Optional[Callable[[float], None]] = None,
        interrupt_check: Optional[Callable[[], None]] = None,
    ) -> Dict[str, Any]:
        """Submit video job, poll until terminal status, and return unified result dict."""
        if interrupt_check is not None:
            interrupt_check()

        submitted = self.create_video(
            prompt=prompt,
            model=model,
            resolution=resolution,
            duration=duration,
            aspect_ratio=aspect_ratio,
            image_url=image_url,
            end_image_url=end_image_url,
            generate_audio=generate_audio,
            max_cost_cents=max_cost_cents,
            expected_pricing_version=expected_pricing_version,
            idempotency_key=idempotency_key,
            api_key=api_key,
        )

        raw_job_id = str(submitted.get("id") or submitted.get("job_id") or "")
        cost_cents = int(submitted.get("cost_cents") or 0)
        production_cost_cents = int(submitted.get("production_cost_cents") or cost_cents)
        video_url = str(submitted.get("video_url") or submitted.get("download_url") or "")
        status = str(submitted.get("status") or "").lower()

        if video_url and status in ("completed", "succeeded"):
            return submitted

        if not raw_job_id:
            return submitted

        job_id = validate_job_id(raw_job_id)
        sleeper = sleep_fn or self.sleep_fn
        deadline = time.monotonic() + max(5.0, float(timeout_sec))
        initial_wait = float(submitted.get("poll_after_seconds") or poll_interval_sec)
        wait_step = max(0.2, min(initial_wait, float(poll_interval_sec)))

        latest = submitted
        polls_done = 0
        while True:
            if interrupt_check is not None:
                interrupt_check()
            if polls_done > 0 and time.monotonic() > deadline:
                raise FilouAPIError(
                    f"Local polling timed out after {timeout_sec:.0f}s for video job {job_id} "
                    f"(last status={status}; job may still complete on Filou — do NOT blindly resubmit; "
                    f"check GET /v1/videos/{job_id}).",
                    code="poll_timeout",
                    payload={"id": job_id, "last_status": status, "latest": latest},
                )
            self._interruptible_sleep(wait_step, sleeper, interrupt_check)
            latest = self.get_video(job_id, api_key=api_key)
            polls_done += 1
            status = str(latest.get("status") or "").lower()

            if status in ("completed", "succeeded"):
                merged = dict(submitted)
                merged.update(latest)
                merged.setdefault("cost_cents", cost_cents)
                merged.setdefault("production_cost_cents", production_cost_cents)
                merged.setdefault("auto_refunded_cents", 0)
                return merged

            if status in ("failed", "canceled", "cancelled", "error"):
                refunded = int(
                    latest.get("auto_refunded_cents")
                    or latest.get("refunded_cents")
                    or (cost_cents if latest.get("auto_refunded") else 0)
                )
                merged = dict(submitted)
                merged.update(latest)
                merged["auto_refunded_cents"] = refunded
                raise FilouJobFailedError(
                    f"Filou video job {job_id} failed (status={status}, auto_refunded=€{refunded / 100:.2f})",
                    job_id=job_id,
                    auto_refunded_cents=refunded,
                    payload=merged,
                )

            wait_step = max(0.5, float(poll_interval_sec))

    # ------------------------------------------------------------------
    # Dedicated Unauthenticated Bounded Media Downloads (Anti-SSRF / Anti-OOM)
    # ------------------------------------------------------------------
    def download_bytes(
        self,
        url: str,
        *,
        max_bytes: int = MAX_IMAGE_BYTES,
        timeout: float = 120.0,
    ) -> bytes:
        """Download media bytes strictly from allowlisted Filou/Filora HTTPS hosts without Bearer."""
        safe_url = validate_media_url(url)
        headers = {
            "User-Agent": USER_AGENT,
            "Accept-Encoding": "identity",
        }
        req = urllib.request.Request(safe_url, headers=headers, method="GET")
        opener = self._get_opener()
        try:
            with opener.open(req, timeout=timeout) as resp:
                return _read_bounded_stream(resp, max_bytes=max_bytes)
        except FilouAPIError:
            raise
        except urllib.error.HTTPError as exc:
            raise FilouAPIError(
                f"Failed to download media (HTTP {exc.code}).",
                status_code=exc.code,
                code="media_download_failed",
            ) from exc
        except (urllib.error.URLError, TimeoutError, socket.timeout) as exc:
            raise FilouAPIError(
                f"Network error downloading media: {getattr(exc, 'reason', str(exc))}",
                code="media_network_error",
            ) from exc

    def download_file(
        self,
        url: str,
        dest_path: str,
        *,
        max_bytes: int = MAX_VIDEO_BYTES,
        timeout: float = 180.0,
    ) -> str:
        """Stream media directly to a temporary file and atomically replace dest_path."""
        safe_url = validate_media_url(url)
        abs_dest = os.path.abspath(dest_path)
        parent = os.path.dirname(abs_dest)
        if parent:
            os.makedirs(parent, exist_ok=True)

        tmp_path = f"{abs_dest}.{uuid.uuid4().hex}.tmp"
        headers = {
            "User-Agent": USER_AGENT,
            "Accept-Encoding": "identity",
        }
        req = urllib.request.Request(safe_url, headers=headers, method="GET")
        opener = self._get_opener()
        written = 0
        try:
            with opener.open(req, timeout=timeout) as resp:
                cl_header = resp.headers.get("Content-Length") if hasattr(resp, "headers") and resp.headers else None
                if cl_header is not None:
                    try:
                        if int(str(cl_header).strip()) > max_bytes:
                            raise FilouAPIError(
                                f"Media file exceeds local safety limit ({max_bytes} bytes).",
                                code="response_too_large",
                            )
                    except ValueError:
                        pass

                with open(tmp_path, "wb") as fh:
                    while True:
                        chunk = resp.read(CHUNK_SIZE_BYTES)
                        if not chunk:
                            break
                        written += len(chunk)
                        if written > max_bytes:
                            raise FilouAPIError(
                                f"Streamed media download exceeded local safety limit ({max_bytes} bytes).",
                                code="response_too_large",
                            )
                        fh.write(chunk)
            os.replace(tmp_path, abs_dest)
            return abs_dest
        except BaseException:
            try:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)
            except OSError:
                pass
            raise
