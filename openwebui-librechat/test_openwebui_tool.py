# SPDX-License-Identifier: MIT
"""Comprehensive security, stability & live €0 Sandbox tests for openwebui-filou-tool v1.6.0 + LibreChat."""

from __future__ import annotations

import asyncio
import io
import json
import os
import sys
import unittest
import urllib.error
import urllib.request
from unittest.mock import AsyncMock, patch

TOOL_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOL_DIR not in sys.path:
    sys.path.insert(0, TOOL_DIR)

from filou_media_tool import (  # noqa: E402
    SANDBOX_API_KEY,
    Tools,
    USER_AGENT,
    __version__,
    _escape_md_url,
    _validate_api_url,
    _validate_input_image_url,
    _validate_media_url,
)


class _FakeOpener:
    def __init__(self, handler) -> None:
        self._handler = handler
        self.requests: list[urllib.request.Request] = []

    def open(self, req: urllib.request.Request, timeout: float = 30.0):
        self.requests.append(req)
        return self._handler(req, timeout)


class TestOpenWebUIFilouTool(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.tool = Tools()
        self.tool.valves.FILOU_API_KEY = ""
        self.tool.valves.ALLOW_SANDBOX_FALLBACK = True
        self.tool.valves.POLL_INTERVAL_SECONDS = 1.0
        self.events = []

    async def _emitter(self, event: dict) -> None:
        self.events.append(event)

    def test_version_user_agent_and_no_mutable_base_url(self) -> None:
        self.assertEqual(__version__, "1.6.0")
        self.assertEqual(USER_AGENT, "OpenWebUI-Filou-Tool/1.6.0")
        self.assertFalse(hasattr(self.tool.valves, "FILOU_BASE_URL"))

    def test_key_resolution_precedence_and_dict_vs_model_user_valves(self) -> None:
        # 1) Empty Valve + empty env + ALLOW_SANDBOX_FALLBACK=True -> Sandbox
        with patch.dict(os.environ, {}, clear=True):
            key, is_sb = self.tool._resolve_key_with_mode()
            self.assertEqual(key, SANDBOX_API_KEY)
            self.assertTrue(is_sb)

            # Disabled fallback -> ValueError
            self.tool.valves.ALLOW_SANDBOX_FALLBACK = False
            with self.assertRaises(ValueError):
                self.tool._resolve_key_with_mode()
            self.tool.valves.ALLOW_SANDBOX_FALLBACK = True

        # 2) Environment variable is NOT shadowed by default Valve!
        with patch.dict(os.environ, {"FILOU_API_KEY": "fk_live_from_env_test"}, clear=True):
            key, is_sb = self.tool._resolve_key_with_mode()
            self.assertEqual(key, "fk_live_from_env_test")
            self.assertFalse(is_sb)

            # 3) Workspace Valve overrides env
            self.tool.valves.FILOU_API_KEY = "fk_live_from_valve_test"
            self.assertEqual(self.tool._resolve_key(), "fk_live_from_valve_test")

            # 4) UserValves as Pydantic BaseModel overrides workspace Valve
            uv_model = Tools.UserValves(FILOU_API_KEY="fk_live_user_model", MAX_COST_CENTS=42)
            self.assertEqual(self.tool._resolve_key({"valves": uv_model}), "fk_live_user_model")
            self.assertEqual(self.tool._resolve_max_cost(None, {"valves": uv_model}), 42)
            self.assertEqual(self.tool._resolve_max_cost(99, {"valves": uv_model}), 99)

            # 5) UserValves as plain dict (some Open WebUI versions) also works!
            uv_dict = {"FILOU_API_KEY": "fk_live_user_dict", "MAX_COST_CENTS": 77}
            self.assertEqual(self.tool._resolve_key({"valves": uv_dict}), "fk_live_user_dict")
            self.assertEqual(self.tool._resolve_max_cost(None, {"valves": uv_dict}), 77)

    def test_security_origin_media_and_input_validation(self) -> None:
        self.assertEqual(_validate_api_url("/v1/models"), "https://filou.dev/v1/models")
        for bad_api in ("https://evil.example/v1/models", "//evil.example/v1/models", "/v1/renders/assemble"):
            with self.assertRaises(ValueError):
                _validate_api_url(bad_api)

        self.assertEqual(_validate_media_url("https://filora.studio/assets/a.webp"), "https://filora.studio/assets/a.webp")
        for bad_media in (
            "http://filou.dev/a.png",
            "https://evil.example/a.png",
            "https://filou.dev.evil.com/a.png",
            "https://filou.dev/a.png)![x](https://evil",
        ):
            with self.assertRaises(RuntimeError):
                _validate_media_url(bad_media)

        for bad_input in ("http://example.com/a.jpg", "https://127.0.0.1/a.jpg", "https://169.254.169.254/meta"):
            with self.assertRaises(ValueError):
                _validate_input_image_url(bad_input)

        self.assertEqual(_escape_md_url("https://filou.dev/a(1).png"), "https://filou.dev/a%281%29.png")

    async def test_401_and_cloudflare_html_never_fall_back_or_leak_html(self) -> None:
        html_403 = b"<html><body>Attention Required | Cloudflare</body></html>"

        def handler(req: urllib.request.Request, _timeout: float):
            hdrs = {k.lower(): v for k, v in req.header_items()}
            self.assertEqual(hdrs.get("user-agent"), USER_AGENT)
            raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, io.BytesIO(html_403))

        opener = _FakeOpener(handler)
        tool = Tools(opener=opener)
        tool.valves.FILOU_API_KEY = "fk_live_bad_key"
        tool.valves.ALLOW_SANDBOX_FALLBACK = True

        with self.assertRaises(RuntimeError) as ctx:
            await tool.check_balance()
        self.assertNotIn("<html", str(ctx.exception).lower())
        self.assertIn("no render started", str(ctx.exception).lower())
        # Must NOT retry or fall back to sandbox!
        self.assertEqual(len(opener.requests), 1)

    async def test_paid_post_never_retries_on_5xx_and_duration_bounds(self) -> None:
        calls = {"n": 0}

        def fail_503(req: urllib.request.Request, _timeout: float):
            calls["n"] += 1
            raise urllib.error.HTTPError(req.full_url, 503, "Unavailable", {}, io.BytesIO(b'{"message":"busy"}'))

        tool = Tools(opener=_FakeOpener(fail_503))
        tool.valves.FILOU_API_KEY = SANDBOX_API_KEY
        with self.assertRaises(RuntimeError):
            await tool.generate_image(prompt="test single post")
        self.assertEqual(calls["n"], 1)

        with self.assertRaises(ValueError):
            await tool.generate_video(prompt="bad duration", duration=999)
        with self.assertRaises(ValueError):
            await tool.generate_video(prompt="bad duration", duration=1)

    async def test_cancelled_error_propagates_cleanly_during_video_polling(self) -> None:
        submit_resp = {"ok": True, "id": "fjob_cancel_01", "status": "in_progress", "cost_cents": 25, "poll_after_seconds": 5}
        with patch.object(self.tool, "_request", new=AsyncMock(return_value=submit_resp)):
            task = asyncio.create_task(
                self.tool.generate_video(prompt="Cancel test", model="gemini-omni-1.2-flash", __event_emitter__=self._emitter)
            )
            await asyncio.sleep(0.05)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        self.assertTrue(any("Cancelled" in e["data"]["description"] and e["data"]["done"] for e in self.events))

    async def test_mock_video_auto_refund_reporting(self) -> None:
        submit_resp = {
            "ok": True,
            "id": "fjob_mock_fail_01",
            "status": "in_progress",
            "cost_cents": 95,
            "poll_after_seconds": 0.2,
        }
        poll_resp = {
            "ok": True,
            "id": "fjob_mock_fail_01",
            "status": "failed",
            "auto_refunded_cents": 95,
            "error": "Simulated render node error",
        }
        with patch.object(self.tool, "_request", new=AsyncMock(side_effect=[submit_resp, poll_resp])):
            md = await self.tool.generate_video(
                prompt="Test auto-refund",
                model="kling-4.5",
                __event_emitter__=self._emitter,
            )
        self.assertIn("Automatic Recredit Applied", md)
        self.assertIn("€0.95", md)
        self.assertIn("95", md)

    async def test_live_list_filou_models(self) -> None:
        md = await self.tool.list_filou_models(category="all", __event_emitter__=self._emitter)
        for required in (
            "nano-banana-3",
            "gpt-image-2.6-sunburst",
            "recraft-v4.1-vector",
            "gemini-omni-1.2-flash",
            "grok-imagine-video-1.5",
            "kling-4.5",
            "seedance-2.6",
            "muse-video-2",
        ):
            self.assertIn(required, md)
        self.assertIn("€0.80", md)  # grok-imagine-video-1.5 1080p 5s
        self.assertIn("€3.30", md)  # seedance-2.6 4K 5s
        self.assertGreaterEqual(len(self.events), 2)

        cheap_images = await self.tool.list_filou_models(category="image", max_unit_eur=0.05)
        self.assertIn("muse-image-2", cheap_images)
        self.assertNotIn("kling-4.5", cheap_images)

    async def test_live_sandbox_check_balance(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            md = await self.tool.check_balance(__event_emitter__=self._emitter)
        self.assertIn("€25.00", md)
        self.assertIn("SANDBOX", md)

    async def test_live_sandbox_generate_image_svg_and_restore(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            img_md = await self.tool.generate_image(
                prompt="Minimalist French atelier desk in warm sunlight",
                model="nano-banana-3",
                resolution="2k",
                aspect_ratio="16:9",
                __event_emitter__=self._emitter,
            )
            self.assertIn("![Generated Image](https://", img_md)
            self.assertIn("SANDBOX · €0.00", img_md)

            svg_md = await self.tool.generate_svg(
                prompt="Geometric owl icon in flat navy blue",
                aspect_ratio="1:1",
                __event_emitter__=self._emitter,
            )
            self.assertIn("recraft-v4.1-vector", svg_md)
            self.assertIn(".svg", svg_md)
            self.assertIn("SANDBOX · €0.00", svg_md)

            res_md = await self.tool.restore_photo(
                image_url="https://filora.studio/assets/images/filora-studio-preview-poster.webp",
                colorize=True,
                __event_emitter__=self._emitter,
            )
            self.assertIn("Archival Photo Restored", res_md)
            self.assertIn("SANDBOX · €0.00", res_md)

    async def test_live_sandbox_generate_video_with_polling(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            vid_md = await self.tool.generate_video(
                prompt="Calm ocean wave rolling onto golden sand at sunrise",
                model="gemini-omni-1.2-flash",
                resolution="1080p",
                duration=5,
                aspect_ratio="16:9",
                __event_emitter__=self._emitter,
            )
        self.assertIn("Video Generated", vid_md)
        self.assertIn(".mp4", vid_md)
        self.assertIn("SANDBOX · €0.00", vid_md)
        self.assertTrue(any(e["data"].get("done") for e in self.events))

    def test_librechat_yaml_structure_and_contract(self) -> None:
        yaml_path = os.path.join(TOOL_DIR, "librechat-filou.yaml")
        self.assertTrue(os.path.isfile(yaml_path))
        with open(yaml_path, "r", encoding="utf-8") as fh:
            text = fh.read()
        for expected in (
            "mcpServers:",
            "streamable-http",
            "https://filou.dev/mcp",
            "customUserVars:",
            "{{FILOU_API_KEY}}",
            "startup: false",
            "User-Agent: \"LibreChat-Filou/1.6.0\"",
            "filora_animate_photo",
            "filora_restore_photo",
            "filora_get_job",
            "WELCOME_DESKTOP",
            "PILOTE50",
        ):
            self.assertIn(expected, text)
        # Disallowed regressions
        self.assertNotIn("fk_live_", text)
        self.assertNotIn("filora_animate_memory", text)
        self.assertNotIn("endpoints:", text)
        self.assertNotIn("Agency 249", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
