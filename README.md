# filou.dev × Filora AI (`v1.5.0`) — 35-Model Photo, Vector SVG & 4K Video `/v1` Gateway + Official MCP Server

[![mcptry](https://mcptry.com/badge/io.github.archangeventure-creator/filora)](https://mcptry.com/servers/io.github.archangeventure-creator/filora)
[![English Developer Hub](https://img.shields.io/badge/Portal-filou.dev%2Fen%2F-10382c?style=flat-square)](https://filou.dev/en/)
[![1-Click Cursor & VS Code MCP](https://img.shields.io/badge/Cursor_%26_VS_Code-1--Click_MCP_Install-f4dfb0?style=flat-square)](https://filou.dev/en/#connexions)
[![OpenAPI 3.1](https://img.shields.io/badge/OpenAPI_3.1-filou.dev%2Fopenapi.json-1d5642?style=flat-square)](https://filou.dev/openapi.json)

Official multi-platform AI visual gateway & Model Context Protocol (MCP) suite by **Filora France** ([filou.dev](https://filou.dev/) API & MCP Portal · [filora.fr](https://filora.fr/) Monteur Pro 4K · [filora.studio](https://filora.studio/) 6-Language Self-Service Photo Animation · [Google Play Android App](https://play.google.com/store/apps/details?id=fr.filora.studio) — hosted in France on OVHcloud, SIREN `804 182 855`, featured in [*Ouest-France*](https://www.ouest-france.fr/normandie/bieville-beuville-14112/jai-mesure-limpact-et-lemotion-que-ca-a-suscite-au-nord-de-caen-il-transforme-vos-vieilles-photos-et-en-fait-un-film-52473216-fd23-11f1-9174-017bc1fb2c8f)).

> **Disambiguation:** **Filora** (`filou.dev`, `filora.fr` & `filora.studio`, French SIREN `804 182 855` verified on [data.gouv.fr](https://annuaire-entreprises.data.gouv.fr/etablissement/80418285500069), registered office 99 avenue Achille Peretti, 92200 Neuilly-sur-Seine) is an independent French memory-film workshop and visual AI gateway, completely distinct from *Wondershare Filmora* software and *Filorga* cosmetics.

## Two Complementary Offers on One Prepaid Key (`fk_live_...` from €10, No Subscription)

- **Free €0 Developer Sandbox (No Credit Card Required):** `fk_test_filora_sandbox_000000000000000000000000`
- **Offer A — Direct 35-Model `/v1` Gateway (`https://filou.dev/v1`, OpenAI SDK compatible, 18% to 65% below public pay-as-you-go rates):**
  - **17 Photo & Vector `.SVG` Models (`POST /v1/images/generations` & `/edits`, `filora_generate_image`, 1K → 8K, from `€0.01`):** `muse-image-2` (€0.01 2K), `seedream-5.0-flash` (€0.02), `seedream-5.5` (€0.03 4K), `nano-banana-3` (€0.04 2K / €0.08 4K / €0.15 native 8K, up to 14 refs), `nano-banana-pro` (4K), `gpt-image-2.6-sunburst` (€0.04 2K / €0.07 4K), `gpt-image-2.6-flare`, `grok-imagine-image-2.0`, `kling-image-4.0`, `recraft-v4.1-vector` (native editable `.SVG`), etc.
  - **18 Video Engines (`POST /v1/videos/generations`, `filora_generate_video`, Text-to-Video & Image-to-Video, 480p → 4K, 3–30s, First/Last Frame & Native Audio, from `€0.15` / 5s):** `muse-video-2` (€0.15 / 5s), `gemini-omni-1.2-flash` (€0.25 / 5s 1080p, €0.55 4K), `omni-fast` (€0.25 flat 10s), `grok-imagine-video-1.5` (€0.40 / 5s 1080p — 65% off), `magi-2`, `kling-4.0-flash`, `kling-4.0` (up to 4K), `kling-4.5` (€0.95 / 5s 1080p), `kling-4.5-multi`, `seedance-2.6-flash`, `seedance-2.6` (720p/1080p/4K), `pixverse-v7`, `happywan` & `happywan-prime` (Wan 4 4K), `wan-3.0` & `wan-3.0-prime`, `minimax-h3` & `minimax-h3-max`.
- **Offer B — Enriched Filora Studio Tools & 9-Tool MCP Server (`https://filou.dev/mcp`):**
  - Free discovery & exact estimator (`filora_catalog`, `filora_list_models`, `filora_estimate` — `€0`, no key needed).
  - Archival 2K HD photo restoration & natural B&W colorization (`filora_restore_photo` — `€0.15`).
  - Guided memory animation with **free €0 2K HD pre-restoration** & multi-engine failover (`filora_animate_photo` — from `€0.69`).
  - Automatic instant recredit on failed jobs + optional 3D Secure auto-recharge (capped & 1-click pause on [filou.dev](https://filou.dev/#activer-cle)).

---

## 1. Remote Streamable HTTP MCP (Recommended · Zero Local Install)

Primary HTTPS endpoint hosted in France: **`https://filou.dev/mcp`** (Mirror: `https://filora.fr/mcp` · Discovery: [`https://filou.dev/.well-known/mcp.json`](https://filou.dev/.well-known/mcp.json))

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
- **Live 35-Model Pricing JSON**: [`https://filou.dev/v1/models`](https://filou.dev/v1/models)
- **Universal Agent Skill**: `npx skills add archangeventure-creator/filora-ai` (or [`https://filou.dev/SKILL.md`](https://filou.dev/SKILL.md))

---

## 4. Python SDK (`filou-ai`), ComfyUI Custom Nodes & n8n Workflow

- **Python SDK & CLI (`filou-ai` v1.5.0 — zero external dependencies)**:
  ```bash
  pip install "git+https://github.com/archangeventure-creator/filora-ai.git#subdirectory=python-sdk"
  filou-ai models
  ```
- **ComfyUI Custom Nodes ([`comfyui-filou-api/`](./comfyui-filou-api))**: Run Nano Banana 3 (8K), GPT Image 2.6 Sunburst (4K), Recraft V4.1 Editable Vector `.SVG`, Kling 4.5 and Seedance 2.6 (4K) directly inside ComfyUI without a 24 GB local GPU.
- **n8n 35-Model Starter Template**: [`n8n/filou-dev-35-models-starter-workflow.json`](./n8n/filou-dev-35-models-starter-workflow.json)
- **Technical Pillar Guides & GDPR Sub-Processor Matrix**:
  - [English Developer Portal (`https://filou.dev/en/`)](https://filou.dev/en/)
  - [Editable Vector `.SVG` API (`recraft-v4.1-vector`, €0.10)](https://filou.dev/en/models/recraft-v4-1-svg-api.html)
  - [Kling 4.5, Seedance 2.6 & Gemini Omni 1.2 4K Video API](https://filou.dev/en/models/kling-4-5-seedance-2-6-video-api.html)
  - [Nano Banana 3 (8K) & GPT Image 2.6 Sunburst (4K) API](https://filou.dev/en/models/nano-banana-3-gpt-image-2-6-api.html)
  - [Filou.dev vs fal.ai vs Replicate Comparison](https://filou.dev/en/compare/fal-ai-replicate-prepaid-eu-alternative.html)
  - [GDPR, Data Routing & Sub-Processor Transparency Matrix](https://filou.dev/trust/data-processing.html)
  - [Full Single-File LLM / RAG Spec (`llms-full.txt`)](https://filou.dev/llms-full.txt)

---

## Verified Official Profiles & Independent Press

- **Ouest-France (Dec 22, 2026 — France's #1 daily newspaper)**: [Read feature](https://www.ouest-france.fr/normandie/bieville-beuville-14112/jai-mesure-limpact-et-lemotion-que-ca-a-suscite-au-nord-de-caen-il-transforme-vos-vieilles-photos-et-en-fait-un-film-52473216-fd23-11f1-9174-017bc1fb2c8f)
- **French Government Business Registry (`data.gouv.fr`)**: [SIREN 804 182 855 · SIRET 804 182 855 00069](https://annuaire-entreprises.data.gouv.fr/etablissement/80418285500069)
- **Google Reviews (5/5) & Trustpilot**: [Google Business Profile](https://www.google.com/maps?cid=2656164349181516127) · [Trustpilot (`filora.fr`)](https://fr.trustpilot.com/review/filora.fr) · [Official Guarantees](https://filora.fr/avis-et-garanties-filora.html)

## License
MIT © Filora France ([filou.dev](https://filou.dev) · [filora.fr](https://filora.fr) · [filora.studio](https://filora.studio))
