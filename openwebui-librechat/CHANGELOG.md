# Changelog — Open WebUI & LibreChat Filou.dev Pack

## 1.6.0 — 2026-12-29

### Security, Reliability & Contract Alignment
- **Open WebUI (`filou_media_tool.py`)**:
  - Removed mutable `FILOU_BASE_URL` Valve; pinned origin strictly to `https://filou.dev` with HTTP redirects disabled and bounded JSON/error stream reads (`Accept-Encoding: identity`).
  - Fixed `FILOU_API_KEY` env-var shadowing: default Valve is now `""` with explicit `ALLOW_SANDBOX_FALLBACK = True` and visible `SANDBOX · €0.00` vs `PRODUCTION` banners.
  - Added `restore_photo` (2K HD €0.15), `end_image_url`, `expected_pricing_version`, strict HTTPS input URL checks, `duration` bounds (`2..30`), `UserValves` dict + BaseModel support, `asyncio.CancelledError` cleanup, GET-only retries (zero retry on billable POSTs), and Markdown/error sanitization.
- **LibreChat (`librechat-filou.yaml`)**:
  - Fixed MCP tool list to the exact 9 live MCP v1.5.1 tools (`filora_animate_photo`, not `filora_animate_memory`), added `User-Agent: LibreChat-Filou/1.6.0`, enabled per-user `customUserVars` by default (with commented shared-key Block B), and removed incompatible `endpoints.custom` chat section.
