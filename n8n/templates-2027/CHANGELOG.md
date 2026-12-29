# Changelog — Filou.dev n8n Templates Pack

## 2.0.0 — 2026-12-29

### Triple-Audit Hardening & n8n Creator Hub Readiness
- Eliminated `$env` expressions (compatible with `N8N_BLOCK_ENV_ACCESS_IN_NODE=true` on n8n 2.x / Cloud) and eliminated `$json.filou_api_key` propagation across items.
- Added `build_templates.py` generating `creator-hub/01..05.json` with zero literal keys and native `httpHeaderAuth` credentials.
- Added `User-Agent: Filou-n8n-Template/1.0` & `Accept: application/json` to 100% of HTTP Request nodes (Cloudflare WAF compatible) and `retryOnFail: false` on every billable POST node.
- Replaced unbounded polling loops with native `SplitInBatches` v3 + per-item 10-minute deadline (`Init Per-Item Deadline`) + `encodeURIComponent` + `webhookId` on `Wait` + strict boolean `IF` + single aggregated `done` output correlated by stable item keys (zero `batch[idx]` mismatch).
- Removed non-contractual `/v1/renders/assemble` references in templates `02` and `05`; replaced with ordered clip playlists and local FFmpeg stitch recipes.
- Added Shopify `body_html` HTML stripping + HTTPS validation (`01`), Google Drive signed/public HTTPS access + GDPR consent warnings (`04`), MIT `LICENSE`, `SECURITY.md`, and live Sandbox smoke checks in `validate_templates.py`.
