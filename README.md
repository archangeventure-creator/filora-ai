# filou.dev × Filora AI (`v2.0.0`) — 35-Model Photo 8K, Vector `.SVG` & 4K Video `/v1` Gateway + Official MCP, n8n, SDK & CLI

[![mcptry](https://mcptry.com/badge/io.github.archangeventure-creator/filora)](https://mcptry.com/servers/io.github.archangeventure-creator/filora)
[![Glama MCP server](https://glama.ai/mcp/servers/archangeventure-creator/filora-ai/badges/score.svg)](https://glama.ai/mcp/servers/@archangeventure-creator/filora-ai)
[![English Developer Hub](https://img.shields.io/badge/Portal-filou.dev%2Fen%2F-10382c?style=flat-square)](https://filou.dev/en/)
[![npm n8n-nodes-filou](https://img.shields.io/npm/v/n8n-nodes-filou?label=n8n-nodes-filou&color=0e3126&style=flat-square)](https://www.npmjs.com/package/n8n-nodes-filou)
[![npm filou-sdk](https://img.shields.io/npm/v/filou-sdk?label=filou-sdk&color=154536&style=flat-square)](https://www.npmjs.com/package/filou-sdk)
[![npm filou-cli](https://img.shields.io/npm/v/filou-cli?label=filou-cli&color=1d5642&style=flat-square)](https://www.npmjs.com/package/filou-cli)
[![1-Click Cursor & VS Code MCP](https://img.shields.io/badge/Cursor_%26_VS_Code-1--Click_MCP_Install-f4dfb0?style=flat-square)](https://filou.dev/en/#connexions)
[![OpenAPI 3.1](https://img.shields.io/badge/OpenAPI_3.1-filou.dev%2Fopenapi.json-1d5642?style=flat-square)](https://filou.dev/openapi.json)

Official multi-platform AI visual gateway & Model Context Protocol (MCP) suite by **Filora France** ([filou.dev](https://filou.dev/) API & MCP Portal · [filora.fr](https://filora.fr/) Monteur Pro 4K · [filora.studio](https://filora.studio/) 6-Language Self-Service Photo Animation · [Google Play Android App](https://play.google.com/store/apps/details?id=fr.filora.studio) — hosted in France on OVHcloud behind Cloudflare Global Edge 300+ PoPs, SIREN `804 182 855`, featured in [*Ouest-France*](https://www.ouest-france.fr/normandie/bieville-beuville-14112/jai-mesure-limpact-et-lemotion-que-ca-a-suscite-au-nord-de-caen-il-transforme-vos-vieilles-photos-et-en-fait-un-film-52473216-fd23-11f1-9174-017bc1fb2c8f)).

> **Disambiguation:** **Filora** (`filou.dev`, `filora.fr` & `filora.studio`, French SIREN `804 182 855` verified on [data.gouv.fr](https://annuaire-entreprises.data.gouv.fr/etablissement/80418285500069), registered office 99 avenue Achille Peretti, 92200 Neuilly-sur-Seine) is an independent French memory-film workshop and visual AI gateway, completely distinct from *Wondershare Filmora* software and *Filorga* cosmetics.


> **Breaking Security & Official MCP Registry Release (`v2.0.0` — 2026-12-30):** `api_key` is no longer accepted as an MCP tool argument (eliminating secret leakage into LLM chat logs; configure `FILOU_API_KEY` or `FILORA_API_KEY` via environment variables only), paid generation tools now declare `idempotentHint: false`, `filou.dev/mcp` is the sole canonical Remote MCP endpoint, and `.github/workflows/publish-mcp.yml` pins `actions/checkout@v7.0.1` (SHA) + `mcp-publisher v1.8.59`.

## Official Packages & Instant 15-Second Test (`€0` Sandbox)

```bash
# 1. Inspect all 35 live EUR models from any terminal (raw curl supported natively, zero auth)
curl -sS https://api.filou.dev/v1/models

# 2. Verify latency & sandbox connectivity via the official CLI
FILOU_BASE_URL=https://api.filou.dev/v1 \
FILOU_API_KEY=fk_test_filora_sandbox_000000000000000000000000 \
npx -y filou-cli doctor
```

| Package / Connector | Registry | Install / Endpoint | Highlights |
| :--- | :---: | :--- | :--- |
| **`n8n-nodes-filou`** | npm | `n8n-nodes-filou` *(n8n Community Nodes)* | 35 visual models + 4 turnkey workflows (Shopify UGC, Faceless Shorts, `.SVG` to Motion, Photo Restoration) |
| **`filou-sdk`** | npm | `npm install filou-sdk` | Zero-dependency typed JS/TS SDK, auto `Idempotency-Key`, 429/503 retries, `auto_refunded_cents`, HMAC webhooks |
| **`filou-cli`** | npm | `npx -y filou-cli mcp-config` | 1-click MCP config for Claude / Cursor / Windsurf / VS Code + `filou doctor` + `filou generate` |
| **`filora-studio-mcp`** | npm | `npx -y filora-studio-mcp` | Official stdio & Remote Streamable HTTP MCP bridge (`v1.5.0`) |
| **Remote HTTP MCP** | Live | `https://filou.dev/mcp` | Zero local install · 9 tools · Official MCP Registry + Glama verified · AI Catalog `/.well-known/ai-catalog.json` |
| **Filou Studio Desktop (`v1.2.1`)** | GitHub Release | [`filou-studio-v1.2.1`](https://github.com/archangeventure-creator/filora-ai/releases/tag/filou-studio-v1.2.1) · [filou.dev/desktop](https://filou.dev/desktop/) | Free Windows x64 portable 4K NLE (0 € local export, FFmpeg 9.0.2 GPLv3 external binary + notices) + pay-per-use AI (`WELCOME_DESKTOP` €10→€13) |
| **Filou Studio Web** | Live Web | [`https://filou.dev/studio/`](https://filou.dev/studio/) | Browser 4-track video editor (0 € local export, 5 LUTs) connected live to 35 EUR models |
| **€0 Playground & ROI Calculator** | Live Web | [`https://filou.dev/playground/`](https://filou.dev/playground/) | Live €0 Sandbox tester for all 35 models + EUR ROI calculator vs fal.ai / Replicate |
| **ComfyUI Custom Nodes (`v2.2.0`)** | GitHub | [`comfyui-filou-api/`](./comfyui-filou-api) | 5 hardened nodes (zero key leak in PNG metadata, 24/24 tests) for 8K photo, `.SVG` & 4K video |
| **n8n Templates Pack (`v2.0.0`)** | GitHub | [`n8n/templates-2027/`](./n8n/templates-2027) | 5 one-click €0 Sandbox workflows + 5 Creator Hub Header Auth templates (0 `$env`, bounded polling) |
| **Open WebUI & LibreChat (`v1.6.0`)** | GitHub | [`openwebui-librechat/`](./openwebui-librechat) | Native Open WebUI tool + LibreChat 9-tool MCP YAML (`12/12` tests) |
| **Make.com Custom App** | GitHub | [`make-com-custom-app/`](./make-com-custom-app) | Strict Make IML schemas, 3 RPCs, deterministic idempotency (`121/121` checks) |
| **9 IDE & Agent 1-Click Pack** | GitHub | [`ide-1click-pack/`](./ide-1click-pack) | Cursor, Claude Code, Windsurf, Cline, Roo Code, VS Code, Gemini CLI, Continue, Dify 1.x plugin, Raycast (`83/83` checks) |

## Two Complementary Offers on One Prepaid Key (`fk_live_...` from €10, No Subscription)

- **Free €0 Developer Sandbox (No Credit Card Required):** `fk_test_filora_sandbox_000000000000000000000000`
- **Offer A — Direct 35-Model `/v1` Gateway (`https://api.filou.dev/v1` & `https://filou.dev/v1`, OpenAI SDK compatible, real-time ECB FX & FinOps `pricing_version`):**
  - **17 Photo & Vector `.SVG` Models (`POST /v1/images/generations` & `/edits`, `filora_generate_image`, 1K → 8K, from `€0.01`):** `muse-image-2` (€0.01 2K), `seedream-5.0-flash` (€0.02), `seedream-5.5` (€0.03 4K), `nano-banana-3` (€0.04 2K / €0.08 4K / €0.15 native 8K, up to 14 refs), `nano-banana-pro` (4K), `gpt-image-2.6-sunburst` (€0.04 2K / €0.07 4K), `gpt-image-2.6-flare`, `grok-imagine-image-2.0`, `kling-image-4.0`, `recraft-v4.1-vector` (native editable `.SVG`, €0.10), etc.
  - **18 Video Engines (`POST /v1/videos/generations`, `filora_generate_video`, Text-to-Video & Image-to-Video, 480p → 4K, 3–30s, First/Last Frame & Native Audio, from `€0.15` / 5s):** `muse-video-2` (€0.15 / 5s), `gemini-omni-1.2-flash` (€0.25 / 5s 1080p, €0.55 4K), `omni-fast` (€0.25 flat 10s), `grok-imagine-video-1.5` (€0.45 / 5s 720p · €0.80 / 5s 1080p), `magi-2`, `kling-4.0-flash`, `kling-4.0` (up to 4K), `kling-4.5` (€0.95 / 5s 1080p), `kling-4.5-multi`, `seedance-2.6-flash`, `seedance-2.6` (720p/1080p/4K), `pixverse-v7`, `happywan` & `happywan-prime` (Wan 4 4K), `wan-3.0` & `wan-3.0-prime`, `minimax-h3` & `minimax-h3-max`.
- **Offer B — Enriched Filora Studio Tools & 9-Tool MCP Server (`https://filou.dev/mcp`):**
  - Free discovery & exact estimator (`filora_catalog`, `filora_list_models`, `filora_estimate` — `€0`, no key needed).
  - Archival 2K HD photo restoration & natural B&W colorization (`filora_restore_photo` — `€0.15`).
  - Guided memory animation with **free €0 2K HD pre-restoration** & multi-engine failover (`filora_animate_photo` — from `€0.69`).
  - Automatic instant recredit on failed jobs + `max_cost_cents` & `expected_pricing_version` pre-debit spend guards + optional 3D Secure auto-recharge on [filou.dev](https://filou.dev/#activer-cle).
  - **Agency Sub-Keys (`fk_sub_...`), Affiliate Rev-Share (15–20% EUR) & Zero-Subscription Prepaid Packs (`v242.1`)**: [`https://filou.dev/partenaires/`](https://filou.dev/partenaires/) (`WELCOME_DESKTOP` €10→€13 · `PILOTE50` €50→€60 · `TEAM200` €200→€225 · `ENTERPRISE500` €500→€575).

---

## 1. Remote Streamable HTTP MCP (Recommended · Zero Local Install)

Primary HTTPS endpoint hosted in France: **`https://filou.dev/mcp`** (Discovery: [`/.well-known/mcp.json`](https://filou.dev/.well-known/mcp.json) · AI Catalog: [`/.well-known/ai-catalog.json`](https://filou.dev/.well-known/ai-catalog.json))

### Claude (`claude.ai` Connectors, Claude Desktop & Claude Code)
```bash
claude mcp add --transport http filou https://filou.dev/mcp \
  --header "Authorization: Bearer fk_live_your_prepaid_key"
```

### Gemini CLI (1-Command Extension or Remote MCP)
```bash
gemini extensions install https://github.com/archangeventure-creator/filora-ai
# Or direct HTTP MCP:
gemini mcp add --transport http filou https://filou.dev/mcp \
  -H "Authorization: Bearer fk_live_your_prepaid_key"
```

### Cursor, Windsurf, Google Antigravity & VS Code Copilot
```bash
npx -y filou-cli mcp-config --client cursor
```
```json
{
  "mcpServers": {
    "filou": {
      "url": "https://filou.dev/mcp",
      "headers": {
        "Authorization": "Bearer fk_live_your_prepaid_key"
      }
    }
  }
}
```

---

## 2. Local `stdio` MCP via `npx` (npm · Zero External Dependencies)

```json
{
  "mcpServers": {
    "filou": {
      "command": "npx",
      "args": ["-y", "filora-studio-mcp"],
      "env": {
        "FILORA_API_KEY": "fk_live_your_prepaid_key"
      }
    }
  }
}
```

---

## 3. ChatGPT Custom GPT Actions (OpenAPI 3.1), Python/Node `/v1` & Agent Skill

- **OpenAPI 3.1 Schema URL**: [`https://filou.dev/openapi.json`](https://filou.dev/openapi.json)
- **Live 35-Model Pricing JSON**: [`https://api.filou.dev/v1/models`](https://api.filou.dev/v1/models) · **Health**: [`https://api.filou.dev/v1/health`](https://api.filou.dev/v1/health)
- **Universal Agent Skill**: `npx skills add archangeventure-creator/filora-ai` (or [`https://filou.dev/SKILL.md`](https://filou.dev/SKILL.md))

---

## 4. Engineering Blueprints & Technical Guides (`https://filou.dev/blog/`)

- [Why We Built an OpenAI-Compatible Media Gateway in EUR (Honest Comparison vs fal.ai, Replicate & Runware)](https://filou.dev/blog/openai-compatible-35-media-models-eur)
- [How We Automated 5 Vertical UGC Video Ads in n8n for €2.24 Total (Architecture, Cost Math & JSON Blueprint)](https://filou.dev/blog/n8n-ugc-video-factory-2-24-eur)
- [MCP Authorization 2025-11-25: Implementing OAuth 2.1 + Rolling 24h Agent Spend Caps](https://filou.dev/blog/mcp-oauth21-agent-budget-guardrails)
- [EU AI Act Article 50 Audio Provenance: C2PA v2.1, PerTh Watermark & Open-Weights License Audit](https://filou.dev/blog/eu-ai-act-art50-c2pa-audio-provenance)
- [GDPR, Data Routing & Sub-Processor Transparency Matrix](https://filou.dev/trust/data-processing.html)
- [Full Single-File LLM / RAG Spec (`llms-full.txt`)](https://filou.dev/llms-full.txt)

---

## Verified Official Profiles & Independent Press

- **Ouest-France (Dec 22, 2026 — France's #1 daily newspaper)**: [Read feature](https://www.ouest-france.fr/normandie/bieville-beuville-14112/jai-mesure-limpact-et-lemotion-que-ca-a-suscite-au-nord-de-caen-il-transforme-vos-vieilles-photos-et-en-fait-un-film-52473216-fd23-11f1-9174-017bc1fb2c8f)
- **French Government Business Registry (`data.gouv.fr`)**: [SIREN 804 182 855 · SIRET 804 182 855 00069](https://annuaire-entreprises.data.gouv.fr/etablissement/80418285500069)
- **Google Reviews (5/5) & Trustpilot**: [Google Business Profile](https://www.google.com/maps?cid=2656164349181516127) · [Trustpilot (`filora.fr`)](https://fr.trustpilot.com/review/filora.fr) · [Official Guarantees](https://filora.fr/avis-et-garanties-filora.html)

## License
MIT © Filora France ([filou.dev](https://filou.dev) · [filora.fr](https://filora.fr) · [filora.studio](https://filora.studio))
