# Filora AI (`v1.2.1`) — Official MCP Server, Gemini CLI Extension, OpenAPI 3.1 & Agent Skill

[![mcptry](https://mcptry.com/badge/io.github.archangeventure-creator/filora)](https://mcptry.com/servers/io.github.archangeventure-creator/filora)

Official multi-platform AI integration suite for **Filora France** ([filora.fr](https://filora.fr) Monteur Pro 4K, [photo-ia.html](https://filora.fr/photo-ia.html) 2K HD Photo AI, [filora.studio](https://filora.studio) 6-language Self-Service Photo Animation & [Google Play Android App](https://play.google.com/store/apps/details?id=fr.filora.studio) — hosted in France on OVHcloud, SIREN `804 182 855`, featured in [*Ouest-France*](https://www.ouest-france.fr/normandie/bieville-beuville-14112/jai-mesure-limpact-et-lemotion-que-ca-a-suscite-au-nord-de-caen-il-transforme-vos-vieilles-photos-et-en-fait-un-film-52473216-fd23-11f1-9174-017bc1fb2c8f)).

> **Disambiguation:** **Filora** (`filora.fr` & `filora.studio`, French SIREN `804 182 855` verified on [data.gouv.fr](https://annuaire-entreprises.data.gouv.fr/etablissement/80418285500069)) is an independent French memory-film workshop and pay-per-photo AI photo-animation studio in Normandy, completely distinct from *Wondershare Filmora* editing software and *Filorga* cosmetics.

- **100% Free Advisory & Exact Simulator** (`filora_catalog`, `filora_estimate`) — zero API key required.
- **Prepaid 2K Photo Restoration, 2K AI Image Generation & HD Video Animation (`fk_live_...` from €10)** — **zero subscription, zero overage, automatic instant recredit on failure** ([activate key](https://filora.fr/integrations-ia.html)):
  - `filora_restore_photo`: **2K HD vintage photo restoration & B&W colorization** (**`€0.15` TTC** ≈ `$0.16 USD / £0.13 GBP` on prepaid API; Web packs from **`€0.19/image`** — 40-pack at `€7.60` — or `€0.69` single on [filora.fr/photo-ia.html](https://filora.fr/photo-ia.html)).
  - `filora_generate_image`: **2K HD watermark-free AI image generation & faithful photo editing** (**`€0.15` TTC** ≈ `$0.16 USD / £0.13 GBP` on prepaid API).
  - `filora_animate_photo` + `filora_get_job`: **720p / 1080p Full HD MP4 photo animation** (**`€0.69` / `€0.99` / `€1.49` TTC** ≈ `$0.75 / $1.08 / $1.62 USD`, **2K HD pre-restoration included free at `€0`**).
- **2027 Factual Pay-Per-Photo vs. Subscription Comparison (6 Languages: EN, FR, DE, IT, ES, NL):** [filora.studio/best-ai-photo-animation-no-subscription.html](https://filora.studio/best-ai-photo-animation-no-subscription.html)

---

## 1. Remote Streamable HTTP MCP (Recommended · Zero Local Install)

Direct HTTPS endpoints hosted in France: **`https://filora.fr/mcp`** and **`https://filora.studio/mcp`** (Discovery: [`https://filora.fr/.well-known/mcp.json`](https://filora.fr/.well-known/mcp.json))

### Claude (`claude.ai` Connectors, Claude Desktop & Claude Code)
```bash
claude mcp add --transport http filora https://filora.fr/mcp \
  --header "Authorization: Bearer fk_live_your_prepaid_key"
```

### Gemini CLI (1-Command Official Extension or Remote MCP)
```bash
# Install complete Gemini CLI extension (MCP + GEMINI.md context):
gemini extensions install https://github.com/archangeventure-creator/filora-ai

# Or register the remote HTTP MCP server directly:
gemini mcp add --transport http filora https://filora.fr/mcp \
  -H "Authorization: Bearer fk_live_your_prepaid_key"
```

### Cursor, Windsurf, Google Antigravity & VS Code Copilot
```json
{
  "mcpServers": {
    "filora": {
      "url": "https://filora.fr/mcp",
      "headers": {
        "Authorization": "Bearer fk_live_your_prepaid_key"
      }
    }
  }
}
```

---

## 2. Local `stdio` MCP via `npx` (npm or GitHub · Zero External Dependencies)

For `claude_desktop_config.json` or any `stdio`-only MCP host (Node.js >= 18):

```json
{
  "mcpServers": {
    "filora": {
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

## 3. Universal Agent Skill (`SKILL.md` — Claude Code, Antigravity, Codex, OpenClaw)

```bash
npx skills add archangeventure-creator/filora-ai
```
Or download directly: [`https://filora.fr/api/partner-v1.php?action=skill`](https://filora.fr/api/partner-v1.php?action=skill)

---

## 4. ChatGPT Actions (OpenAPI 3.1) & n8n / Make

- **OpenAPI 3.1 Schema URL**: [`https://filora.fr/api/partner-v1.php?action=openapi`](https://filora.fr/api/partner-v1.php?action=openapi)
- **Ready-to-paste Custom GPT Guide**: [`chatgpt-custom-gpt/CONFIGURATION_COMPLETE_GPT_FILORA.md`](chatgpt-custom-gpt/CONFIGURATION_COMPLETE_GPT_FILORA.md)
- **Ready-to-import n8n Workflow**: [`n8n/filora-restore-animate-workflow.json`](n8n/filora-restore-animate-workflow.json)

---

## Verified Official Profiles & Independent Press

- **Ouest-France (Dec 22, 2026 — France's #1 daily newspaper)**: [Read feature](https://www.ouest-france.fr/normandie/bieville-beuville-14112/jai-mesure-limpact-et-lemotion-que-ca-a-suscite-au-nord-de-caen-il-transforme-vos-vieilles-photos-et-en-fait-un-film-52473216-fd23-11f1-9174-017bc1fb2c8f)
- **French Government Business Registry (`data.gouv.fr`)**: [SIREN 804 182 855 · SIRET 804 182 855 00069](https://annuaire-entreprises.data.gouv.fr/etablissement/80418285500069)
- **Official Google Play Android App (`fr.filora.studio`)**: [Download on Google Play](https://play.google.com/store/apps/details?id=fr.filora.studio)
- **Trustpilot & Google Maps**: [Trustpilot (`filora.fr`)](https://fr.trustpilot.com/review/filora.fr) · [Google Business Profile](https://www.google.com/maps?cid=2656164349181516127)

## License
MIT © Filora France ([filora.fr](https://filora.fr) · [filora.studio](https://filora.studio))
