# SPDX-License-Identifier: MIT
"""Comprehensive security, stability & live €0 Sandbox test suite for ComfyUI-Filou v2.2.0.

Runs cleanly in standard Python 3.10+ with zero GPU/PyTorch required.
Live tests ONLY call:
- GET https://filou.dev/v1/models (public, using ComfyUI-Filou/2.2.0 User-Agent)
- Free €0 Developer Sandbox key fk_test_filora_sandbox_000000000000000000000000
"""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from unittest.mock import MagicMock, patch

PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, PACKAGE_ROOT)

from filou_client import (  # noqa: E402
    API_ORIGIN,
    FALLBACK_IMAGE_MODELS,
    FALLBACK_VIDEO_MODELS,
    FilouAPIError,
    FilouAuthError,
    FilouClient,
    FilouJobFailedError,
    FilouPriceMismatchError,
    FilouSecurityError,
    SANDBOX_API_KEY,
    USER_AGENT,
    __version__,
    validate_input_image_url,
    validate_job_id,
    validate_media_url,
)
from nodes import (  # noqa: E402
    ASPECT_RATIOS,
    FilouBalanceNode,
    FilouImageGenerateNode,
    FilouModelsCatalogNode,
    FilouPhotoRestoreNode,
    FilouVideoGenerateNode,
    NODE_CLASS_MAPPINGS,
    NODE_DISPLAY_NAME_MAPPINGS,
    _parse_reference_urls,
    comfy_tensor_to_data_uri,
    image_bytes_to_comfy_tensor,
    resolve_output_dir,
)


class _FakeResponse:
    """Minimal chunked HTTP response stub for testing bounded streams & headers."""

    def __init__(self, data: bytes, headers: dict | None = None, chunk_size: int = 1024) -> None:
        self._buf = io.BytesIO(data)
        self.headers = headers or {}
        self._chunk_size = chunk_size

    def read(self, n: int = -1) -> bytes:
        if n < 0:
            return self._buf.read()
        return self._buf.read(min(n, self._chunk_size))

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class _FakeOpener:
    """Injectable mock opener recording requests and enforcing custom responses."""

    def __init__(self, handler) -> None:
        self._handler = handler
        self.requests: list[urllib.request.Request] = []

    def open(self, req: urllib.request.Request, timeout: float = 30.0):
        self.requests.append(req)
        return self._handler(req, timeout)


class TestComfyUISecurityAndSchema(unittest.TestCase):
    """Offline security, stability, tensor, and schema tests."""

    def test_version_and_user_agent_sync(self) -> None:
        self.assertEqual(__version__, "2.2.0")
        self.assertEqual(USER_AGENT, f"ComfyUI-Filou/{__version__}")

    def test_node_mappings_have_no_api_key_or_base_url_widgets(self) -> None:
        expected = {
            "FilouImageGenerateNode",
            "FilouPhotoRestoreNode",
            "FilouVideoGenerateNode",
            "FilouBalanceNode",
            "FilouModelsCatalogNode",
        }
        self.assertEqual(set(NODE_CLASS_MAPPINGS.keys()), expected)
        self.assertEqual(set(NODE_DISPLAY_NAME_MAPPINGS.keys()), expected)
        for name, cls in NODE_CLASS_MAPPINGS.items():
            inp = cls.INPUT_TYPES()
            all_keys = set(inp.get("required", {}).keys()) | set(inp.get("optional", {}).keys())
            self.assertNotIn("api_key", all_keys, f"{name} must not store api_key in workflow widgets")
            self.assertNotIn("base_url", all_keys, f"{name} must not expose mutable base_url")
            self.assertNotIn("output_dir", all_keys, f"{name} must use confined output_subfolder")
            self.assertEqual(len(cls.RETURN_TYPES), len(cls.RETURN_NAMES))
            self.assertTrue(hasattr(cls, cls.FUNCTION))

        # Extended nano-banana-3 aspect ratios & grok 2s min duration
        for ar in ("4:5", "5:4", "1:4", "4:1"):
            self.assertIn(ar, ASPECT_RATIOS)
        vid_dur_cfg = FilouVideoGenerateNode.INPUT_TYPES()["required"]["duration"][1]
        self.assertEqual(vid_dur_cfg["min"], 2)

    def test_immutable_origin_and_disallowed_paths(self) -> None:
        client = FilouClient(api_key=SANDBOX_API_KEY)
        self.assertEqual(client._build_api_url("/v1/models"), f"{API_ORIGIN}/v1/models")
        for bad_path in (
            "https://evil.example/v1/models",
            "http://filou.dev/v1/models",
            "//evil.example/v1/models",
            "/v1/renders/assemble",
            "/admin/secret",
        ):
            with self.assertRaises(FilouSecurityError):
                client._build_api_url(bad_path)

    def test_redirect_blocked_prevents_bearer_leak(self) -> None:
        client = FilouClient(api_key="fk_live_fake_unit_test_only")
        req = urllib.request.Request("https://filou.dev/v1/balance", headers={"Authorization": "Bearer secret"})
        handler = client._get_opener().handlers
        from filou_client import _NoRedirectHandler

        no_redir = next(h for h in handler if isinstance(h, _NoRedirectHandler))
        with self.assertRaises(FilouSecurityError) as ctx:
            no_redir.redirect_request(req, None, 302, "Found", {}, "https://evil.example/steal")
        self.assertEqual(ctx.exception.code, "redirect_blocked")

    def test_media_url_allowlist_and_ssrf_blocks(self) -> None:
        self.assertEqual(
            validate_media_url("https://filou.dev/assets/icons/favicon.svg"),
            "https://filou.dev/assets/icons/favicon.svg",
        )
        self.assertEqual(
            validate_media_url("https://filora.studio/assets/videos/demo.mp4"),
            "https://filora.studio/assets/videos/demo.mp4",
        )
        self.assertEqual(
            validate_media_url("https://filora.fr/api/download.php?id=123"),
            "https://filora.fr/api/download.php?id=123",
        )
        for bad in (
            "http://filou.dev/assets/x.png",
            "https://evil-filou.dev/x.png",
            "https://filou.dev.evil.com/x.png",
            "https://user:pass@filou.dev/x.png",
            "https://filou.dev:8443/x.png",
            "https://127.0.0.1/x.png",
            "file:///etc/passwd",
            "",
        ):
            with self.assertRaises(FilouSecurityError, msg=f"Should reject {bad}"):
                validate_media_url(bad)

    def test_input_image_url_validation(self) -> None:
        self.assertTrue(validate_input_image_url("https://cdn.example.com/photo.jpg").startswith("https://"))
        self.assertTrue(validate_input_image_url("data:image/png;base64,iVBORw0KGgo=").startswith("data:image/png"))
        for bad in (
            "http://cdn.example.com/photo.jpg",
            "https://localhost/internal.png",
            "https://127.0.0.1/internal.png",
            "https://169.254.169.254/latest/meta-data/",
            "https://10.0.0.1/secret.png",
            "file:///C:/Windows/win.ini",
        ):
            with self.assertRaises(ValueError, msg=f"Should reject input URL {bad}"):
                validate_input_image_url(bad)

    def test_download_never_sends_bearer_and_enforces_byte_limit_and_cleans_tmp(self) -> None:
        big_payload = b"A" * 4096

        def handler(req: urllib.request.Request, _timeout: float):
            hdrs = {k.lower(): v for k, v in req.header_items()}
            self.assertNotIn("authorization", hdrs)
            self.assertEqual(hdrs.get("user-agent"), USER_AGENT)
            self.assertEqual(hdrs.get("accept-encoding"), "identity")
            # Intentionally omit Content-Length to prove cumulative byte counting works!
            return _FakeResponse(big_payload, headers={}, chunk_size=512)

        opener = _FakeOpener(handler)
        client = FilouClient(api_key="fk_live_fake_unit_test_only", opener=opener)

        with self.assertRaises(FilouAPIError) as ctx:
            client.download_bytes("https://filora.studio/assets/test.png", max_bytes=1024)
        self.assertEqual(ctx.exception.code, "response_too_large")

        with tempfile.TemporaryDirectory() as tmpdir:
            dest = os.path.join(tmpdir, "out.mp4")
            with self.assertRaises(FilouAPIError):
                client.download_file("https://filora.studio/assets/test.mp4", dest, max_bytes=1024)
            # Zero leftover .tmp or partial files
            self.assertEqual(os.listdir(tmpdir), [])

    def test_paid_post_never_retries_on_5xx_while_get_retries(self) -> None:
        calls = {"count": 0}

        def fail_503(req: urllib.request.Request, _timeout: float):
            calls["count"] += 1
            raise urllib.error.HTTPError(
                url=req.full_url,
                code=503,
                msg="Service Unavailable",
                hdrs={},
                fp=io.BytesIO(b'{"code":"upstream_busy","message":"Busy"}'),
            )

        opener = _FakeOpener(fail_503)
        client = FilouClient(api_key=SANDBOX_API_KEY, opener=opener, sleep_fn=lambda _: None)

        # POST paid endpoint -> EXACTLY 1 request emitted (zero double billing risk!)
        calls["count"] = 0
        with self.assertRaises(FilouAPIError):
            client.generate_image(prompt="Test single post")
        self.assertEqual(calls["count"], 1)

        # GET discovery endpoint -> bounded retry (1 + 2 = 3 attempts)
        calls["count"] = 0
        with self.assertRaises(FilouAPIError):
            client.list_models(force_refresh=True)
        self.assertEqual(calls["count"], 3)

    def test_cloudflare_html_403_is_sanitized_and_never_falls_back_to_sandbox(self) -> None:
        html_403 = b"<html><head><title>Attention Required! | Cloudflare</title></head><body>Blocked</body></html>"

        def handler(req: urllib.request.Request, _timeout: float):
            raise urllib.error.HTTPError(
                url=req.full_url,
                code=403,
                msg="Forbidden",
                hdrs={},
                fp=io.BytesIO(html_403),
            )

        opener = _FakeOpener(handler)
        client = FilouClient(api_key="fk_live_invalid_test", allow_sandbox_fallback=True, opener=opener)
        with self.assertRaises(FilouAuthError) as ctx:
            client.get_balance()
        self.assertNotIn("<html", str(ctx.exception).lower())
        self.assertEqual(len(opener.requests), 1)

    def test_missing_api_key_respects_sandbox_flag(self) -> None:
        with patch.dict(os.environ, {}, clear=True), patch("filou_client._read_local_key_file", return_value=""):
            strict_client = FilouClient(api_key="", allow_sandbox_fallback=False)
            with self.assertRaises(FilouAuthError):
                strict_client.resolve_api_key()

            sb_client = FilouClient(api_key="", allow_sandbox_fallback=True)
            key, is_sb = sb_client.resolve_api_key_with_mode()
            self.assertEqual(key, SANDBOX_API_KEY)
            self.assertTrue(is_sb)

    def test_path_traversal_blocked_on_output_subfolder(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            ok_dir = resolve_output_dir("filou_videos/sub", base_root=tmpdir)
            self.assertTrue(os.path.isdir(ok_dir))
            self.assertEqual(os.path.commonpath([os.path.realpath(tmpdir), ok_dir]), os.path.realpath(tmpdir))

            for bad in ("../escape", "a/../../escape", "/etc/passwd", "C:\\Windows\\System32", "filou:ads"):
                with self.assertRaises(FilouSecurityError, msg=f"Should reject {bad}"):
                    resolve_output_dir(bad, base_root=tmpdir)

    def test_pil_decompression_bomb_rejected_and_formats_converted(self) -> None:
        from PIL import Image

        # 1) Normal RGBA PNG -> RGB tensor/placeholder
        img = Image.new("RGBA", (32, 24), color=(10, 20, 30, 128))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        res = image_bytes_to_comfy_tensor(buf.getvalue())
        if isinstance(res, dict):
            self.assertEqual(res["size"], (32, 24))
            self.assertEqual(res["channels"], 3)
        else:
            self.assertEqual(tuple(res.shape), (1, 24, 32, 3))

        # 2) Animated GIF -> frame 0 cleanly converted
        f1 = Image.new("P", (16, 16), color=1)
        f2 = Image.new("P", (16, 16), color=2)
        gbuf = io.BytesIO()
        f1.save(gbuf, format="GIF", save_all=True, append_images=[f2])
        res_gif = image_bytes_to_comfy_tensor(gbuf.getvalue())
        self.assertIsNotNone(res_gif)

        # 3) >40 MP image rejected BEFORE load() without mutating global MAX_IMAGE_PIXELS
        before_global = Image.MAX_IMAGE_PIXELS
        fake_img = MagicMock()
        fake_img.size = (7000, 7000)  # 49 MP > 40 MP
        fake_img.__enter__.return_value = fake_img
        fake_img.__exit__.return_value = False
        with patch("PIL.Image.open", return_value=fake_img):
            with self.assertRaises(FilouSecurityError) as ctx:
                image_bytes_to_comfy_tensor(b"fake")
        self.assertEqual(ctx.exception.code, "image_too_large")
        fake_img.load.assert_not_called()
        self.assertEqual(Image.MAX_IMAGE_PIXELS, before_global)

    def test_comfy_tensor_to_data_uri_handles_rgba_grayscale_and_nan(self) -> None:
        def make_grid(h: int, w: int, c: int, val: float = 0.5):
            grid = [[[val for _ in range(c)] for _ in range(w)] for _ in range(h)]
            grid[0][0][0] = float("nan")
            return grid

        # Works even without NumPy/PyTorch installed!
        for tensor in (
            [make_grid(8, 8, 3)],  # [1, H, W, 3] RGB
            [make_grid(8, 8, 4)],  # [1, H, W, 4] RGBA
            [make_grid(8, 8, 1)],  # [1, H, W, 1] Grayscale
            make_grid(8, 8, 3),    # [H, W, 3] 3D RGB
        ):
            uri = comfy_tensor_to_data_uri(tensor)
            self.assertTrue(uri.startswith("data:image/png;base64,"))

        # Batch > 1 rejected explicitly
        with self.assertRaises(ValueError):
            comfy_tensor_to_data_uri([make_grid(4, 4, 3), make_grid(4, 4, 3)])

    def test_multiline_reference_urls_preserve_commas(self) -> None:
        raw = "https://cdn.example.com/img?sig=a,b,c\nhttps://cdn.example.com/img?sig=a,b,c\nhttps://cdn.example.com/two.png"
        parsed = _parse_reference_urls(raw)
        self.assertEqual(
            parsed,
            ["https://cdn.example.com/img?sig=a,b,c", "https://cdn.example.com/two.png"],
        )

    def test_job_id_validation(self) -> None:
        self.assertEqual(validate_job_id("fjob_abc-123_XYZ"), "fjob_abc-123_XYZ")
        for bad in ("../etc/passwd", "id?foo=bar", "id with spaces", ""):
            with self.assertRaises(FilouSecurityError):
                validate_job_id(bad)

    def test_interruptible_polling_stops_within_1s_slice(self) -> None:
        class _FakeInterrupt(Exception):
            pass

        ticks = {"n": 0}

        def fake_interrupt():
            ticks["n"] += 1
            if ticks["n"] >= 3:
                raise _FakeInterrupt("User pressed Cancel")

        client = FilouClient(api_key=SANDBOX_API_KEY)
        with patch.object(client, "create_video", return_value={"id": "fjob_wait_1", "status": "in_progress"}):
            with self.assertRaises(_FakeInterrupt):
                client.generate_video_and_wait(
                    prompt="Interrupt me",
                    poll_interval_sec=10.0,
                    sleep_fn=lambda s: self.assertLessEqual(s, 1.0),
                    interrupt_check=fake_interrupt,
                )

    def test_http_409_raises_price_mismatch_error(self) -> None:
        err_payload = json.dumps({"code": "price_changed", "message": "Exceeds max_cost_cents"}).encode("utf-8")

        def handler(req: urllib.request.Request, _timeout: float):
            raise urllib.error.HTTPError(
                url=req.full_url,
                code=409,
                msg="Conflict",
                hdrs={},
                fp=io.BytesIO(err_payload),
            )

        client = FilouClient(api_key=SANDBOX_API_KEY, opener=_FakeOpener(handler))
        with self.assertRaises(FilouPriceMismatchError):
            client.generate_image(prompt="Test", max_cost_cents=1, expected_pricing_version=12345)

    def test_video_node_auto_refunded_cents_graceful_handling(self) -> None:
        mock_client = MagicMock(spec=FilouClient)
        mock_client.generate_video_and_wait.side_effect = FilouJobFailedError(
            "Upstream render error",
            job_id="fjob_fail_99",
            auto_refunded_cents=95,
            payload={"id": "fjob_fail_99", "status": "failed", "auto_refunded_cents": 95},
        )
        node = FilouVideoGenerateNode()
        mp4, url, status, cost_eur, refunded_eur, raw = node.generate_video(
            prompt="Ocean storm",
            model="kling-4.5",
            resolution="1080p",
            duration=5,
            aspect_ratio="16:9",
            generate_audio=True,
            fail_on_job_error=False,
            client=mock_client,
        )
        self.assertEqual(mp4, "")
        self.assertEqual(url, "")
        self.assertEqual(status, "failed_auto_refunded")
        self.assertEqual(cost_eur, 0.0)
        self.assertAlmostEqual(refunded_eur, 0.95, places=4)
        self.assertIn("auto_refunded_cents", raw)

    def test_balance_node_budget_guard_aborts(self) -> None:
        mock_client = MagicMock(spec=FilouClient)
        mock_client.get_balance.return_value = {
            "ok": True,
            "sandbox": False,
            "balance_cents": 40,
            "balance_eur": 0.40,
        }
        node = FilouBalanceNode()
        with self.assertRaises(FilouAPIError) as ctx:
            node.check_balance(min_balance_eur=1.00, abort_if_below_min=True, client=mock_client)
        self.assertEqual(ctx.exception.code, "balance_below_min_guard")


class TestComfyUILiveSandbox(unittest.TestCase):
    """Live integration tests against https://filou.dev/v1 using actual ComfyUI-Filou/2.2.0 UA & €0 Sandbox."""

    def setUp(self) -> None:
        self.client = FilouClient(api_key=SANDBOX_API_KEY)

    def test_live_models_catalog_and_v238_pricing(self) -> None:
        node = FilouModelsCatalogNode()
        models_json, ids_csv, pricing_version, count = node.load_catalog(
            category="all", max_unit_eur=0.0, force_refresh=True, client=self.client
        )
        self.assertGreaterEqual(count, 35)
        self.assertGreater(pricing_version, 0)
        ids = set(ids_csv.split(","))
        self.assertTrue(set(FALLBACK_IMAGE_MODELS).issubset(ids))
        self.assertTrue(set(FALLBACK_VIDEO_MODELS).issubset(ids))

        by_id = {m["id"]: m for m in json.loads(models_json)["models"]}
        # Verify critical v238.1 prices live
        self.assertAlmostEqual(by_id["grok-imagine-video-1.5"]["pricing_tiers"]["1080p"]["clip_5s_eur"], 0.80, places=2)
        self.assertAlmostEqual(by_id["grok-imagine-video-1.5"]["pricing_tiers"]["720p"]["clip_5s_eur"], 0.45, places=2)
        self.assertAlmostEqual(by_id["seedance-2.6"]["pricing_tiers"]["4k"]["clip_5s_eur"], 3.30, places=2)
        self.assertAlmostEqual(by_id["seedance-2.6"]["pricing_tiers"]["1080p"]["clip_5s_eur"], 2.05, places=2)

    def test_live_sandbox_balance_node(self) -> None:
        node = FilouBalanceNode()
        bal_eur, bal_cents, sandbox_mode, budget_ok, raw_json = node.check_balance(
            min_balance_eur=5.0, abort_if_below_min=True, client=self.client
        )
        self.assertTrue(sandbox_mode)
        self.assertTrue(budget_ok)
        self.assertEqual(bal_cents, 2500)
        self.assertAlmostEqual(bal_eur, 25.0, places=2)
        self.assertIn("SANDBOX", raw_json)

    def test_live_sandbox_image_and_svg_nodes(self) -> None:
        node = FilouImageGenerateNode()
        with tempfile.TemporaryDirectory() as tmpdir:
            tensor, url, svg_path, cost_eur, raw = node.generate(
                prompt="Sunset over Normandy cliffs",
                model="nano-banana-3",
                resolution="2k",
                aspect_ratio="16:9",
                max_cost_cents=10,
                output_subfolder="filou_svg",
                client=self.client,
                output_root=tmpdir,
            )
            self.assertTrue(url.startswith("https://"))
            self.assertEqual(svg_path, "")
            self.assertEqual(cost_eur, 0.0)
            self.assertIsNotNone(tensor)
            self.assertIn("SANDBOX", raw)

            tensor_svg, svg_url, saved_svg, cost_svg, _ = node.generate(
                prompt="Minimalist French geometric emblem",
                model="recraft-v4.1-vector",
                resolution="vector",
                aspect_ratio="1:1",
                max_cost_cents=15,
                output_subfolder="filou_svg",
                client=self.client,
                output_root=tmpdir,
            )
            self.assertTrue(svg_url.endswith(".svg"))
            self.assertTrue(os.path.isfile(saved_svg))
            self.assertGreater(os.path.getsize(saved_svg), 50)
            self.assertEqual(cost_svg, 0.0)
            self.assertIsNotNone(tensor_svg)

    def test_live_sandbox_photo_restore_node(self) -> None:
        node = FilouPhotoRestoreNode()
        tensor, restored_url, cost_eur, raw = node.restore(
            image_url="https://filora.studio/assets/images/filora-studio-preview-poster.webp",
            colorize=True,
            max_cost_cents=20,
            client=self.client,
        )
        self.assertTrue(restored_url.startswith("https://"))
        self.assertEqual(cost_eur, 0.0)
        self.assertIsNotNone(tensor)
        self.assertIn("2K HD", raw)

    def test_live_sandbox_video_polling_and_download_node(self) -> None:
        node = FilouVideoGenerateNode()
        with tempfile.TemporaryDirectory() as tmpdir:
            mp4_path, video_url, status, cost_eur, refunded_eur, raw = node.generate_video(
                prompt="Gentle sunlit sea breeze along rocky coast",
                model="gemini-omni-1.2-flash",
                resolution="1080p",
                duration=5,
                aspect_ratio="16:9",
                generate_audio=True,
                max_cost_cents=50,
                poll_interval_sec=1.0,
                timeout_sec=30.0,
                download_mp4=True,
                output_subfolder="filou_videos",
                client=self.client,
                output_root=tmpdir,
            )
            self.assertEqual(status, "completed")
            self.assertTrue(video_url.endswith(".mp4"))
            self.assertTrue(os.path.isfile(mp4_path))
            self.assertGreater(os.path.getsize(mp4_path), 1024)
            self.assertEqual(cost_eur, 0.0)
            self.assertEqual(refunded_eur, 0.0)
            self.assertIn("SANDBOX", raw)


if __name__ == "__main__":
    unittest.main(verbosity=2)
