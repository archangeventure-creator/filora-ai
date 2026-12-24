# Filora AI Ecosystem — Official MCP Server, Gemini CLI Extension, OpenAPI 3.1 & Agent Skill

Official multi-platform integration suite for **Filora France** ([filora.fr](https://filora.fr) Monteur Pro 4K & [filora.studio](https://filora.studio) Self-Service Photo Animation — hosted in France, SIREN `804182855`).

- **Zero subscription, zero overage**: free advisory & exact pricing tools (`filora_catalog`, `filora_estimate`), plus prepaid `fk_live_...` keys from **10 €** ([activate here](https://filora.fr/integrations-ia.html)) for **2K HD photo restoration (`0,50 €`)** and **720p/1080p MP4 photo animation (`1,20 €`–`2,40 €`, free 2K pre-restoration included)** with instant automatic recredit on failure.

---

## Quick Connect (All Platforms)

### 1. Remote Streamable HTTP MCP (Zero Install — Claude, Gemini CLI, ChatGPT Connectors, Cursor, Windsurf, Antigravity, n8n)
Endpoint: **`https://filora.fr/mcp`** (Discovery: `https://filora.fr/.well-known/mcp.json`)

- **Claude Code**:
  ```bash
  claude mcp add --transport http filora https://filora.fr/mcp --header "Authorization: Bearer fk_live_..."
  ```
- **Gemini CLI**:
  ```bash
  gemini mcp add --transport http filora https://filora.fr/mcp -H "Authorization: Bearer fk_live_..."
  ```
- **Cursor / Windsurf / Antigravity**:
  ```json
  {
    "mcpServers": {
      "filora": {
        "url": "https://filora.fr/mcp",
        "headers": {
          "Authorization": "Bearer fk_live_..."
        }
      }
    }
  }
  ```

### 2. ChatGPT Custom GPT Actions (OpenAPI 3.1)
Import schema URL: **`https://filora.fr/api/partner-v1.php?action=openapi`**

### 3. Universal Agent Skill (`SKILL.md`)
Download directly: **`https://filora.fr/api/partner-v1.php?action=skill`** (or copy `skills/filora-studio/SKILL.md`).

### 4. Local `stdio` MCP Package (`npm`)
```bash
FILORA_API_KEY=fk_live_... npx -y filora-studio-mcp
```

---

## License
MIT © Filora France (`https://filora.fr`)
