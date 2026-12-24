# Filora AI (`v1.2.0`) — Official MCP Server, Gemini CLI Extension, OpenAPI 3.1 & Agent Skill

Official multi-platform integration suite for **Filora France** ([filora.fr](https://filora.fr) Monteur Pro 4K, [photo-ia.html](https://filora.fr/photo-ia.html) 2K HD Photo AI & [filora.studio](https://filora.studio) Self-Service Photo Animation — hosted in France, SIREN `804182855`).

- **100% Free Advisory & Exact Simulator** (`filora_catalog`, `filora_estimate`) — no API key required.
- **Prepaid 2K Photo Restoration, 2K AI Image Generation & Video Animation (`fk_live_...` from 10 €)** — zero subscription, zero overage, automatic instant recredit on failure ([activate key](https://filora.fr/integrations-ia.html)):
  - `filora_restore_photo`: **2K HD vintage photo restoration & colorization** (`0,15 €` TTC on prepaid API; Web packs from `0,19 €/image` — pack of 40 at `7,60 €` — or `0,69 €` single on [filora.fr/photo-ia.html](https://filora.fr/photo-ia.html)).
  - `filora_generate_image`: **2K HD watermark-free AI image generation & faithful photo editing** (`0,15 €` TTC on prepaid API).
  - `filora_animate_photo` + `filora_get_job`: **720p / 1080p Full HD MP4 photo animation** (`0,69 €` / `0,99 €` / `1,49 €` TTC, **2K HD pre-restoration included at `0 €`**).

---

## 1. Remote Streamable HTTP MCP (Recommended · Zero Local Install)

Direct HTTPS endpoint hosted in France: **`https://filora.fr/mcp`** (Discovery: [`https://filora.fr/.well-known/mcp.json`](https://filora.fr/.well-known/mcp.json))

### Claude (`claude.ai` Connectors, Claude Desktop & Claude Code)
```bash
claude mcp add --transport http filora https://filora.fr/mcp \
  --header "Authorization: Bearer fk_live_votre_cle_prepayee"
```

### Gemini CLI (1-Command Official Extension or Remote MCP)
```bash
# Install complete Gemini CLI extension (MCP + GEMINI.md context):
gemini extensions install https://github.com/archangeventure-creator/filora-ai

# Or register the remote HTTP MCP server directly:
gemini mcp add --transport http filora https://filora.fr/mcp \
  -H "Authorization: Bearer fk_live_votre_cle_prepayee"
```

### Cursor, Windsurf, Google Antigravity & VS Code Copilot
```json
{
  "mcpServers": {
    "filora": {
      "url": "https://filora.fr/mcp",
      "headers": {
        "Authorization": "Bearer fk_live_votre_cle_prepayee"
      }
    }
  }
}
```

---

## 2. Local `stdio` MCP via `npx` (Direct from GitHub · Zero npm Account Needed)

For `claude_desktop_config.json` or any `stdio`-only MCP host (Node.js >= 18):

```json
{
  "mcpServers": {
    "filora": {
      "command": "npx",
      "args": ["-y", "github:archangeventure-creator/filora-ai"],
      "env": {
        "FILORA_API_KEY": "fk_live_votre_cle_prepayee"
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
- **Ready-to-import n8n Workflow**: [`n8n/filora-restore-animate-workflow.json`](n8n/filora-restore-animate-workflow.json)

---

## License
MIT © Filora France ([filora.fr](https://filora.fr))
