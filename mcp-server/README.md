# filora-studio-mcp — Serveur MCP Officiel Filora (France)

Connectez **Filora** (`https://filora.fr` Monteur Pro 4K & `https://filora.studio`) à **Claude**, **Gemini CLI**, **Google Antigravity**, **ChatGPT Connectors**, **Cursor**, **Windsurf** ou **n8n** en quelques secondes.

## Option 1 — Connexion HTTPS directe (recommandée · 0 installation)

Point d'accès MCP Streamable HTTP hébergé en France : **`https://filora.fr/mcp`**

- **Claude Code :**
  ```bash
  claude mcp add --transport http filora https://filora.fr/mcp --header "Authorization: Bearer fk_live_votre_cle"
  ```
- **Gemini CLI :**
  ```bash
  gemini mcp add --transport http filora https://filora.fr/mcp -H "Authorization: Bearer fk_live_votre_cle"
  ```
- **Cursor / Windsurf / Antigravity (`mcp.json` / `mcp_config.json`) :**
  ```json
  {
    "mcpServers": {
      "filora": {
        "url": "https://filora.fr/mcp",
        "headers": {
          "Authorization": "Bearer fk_live_votre_cle"
        }
      }
    }
  }
  ```

## Option 2 — Serveur local `stdio` via `npx`

```json
{
  "mcpServers": {
    "filora": {
      "command": "npx",
      "args": ["-y", "filora-studio-mcp"],
      "env": {
        "FILORA_API_KEY": "fk_live_votre_cle"
      }
    }
  }
}
```

## Outils inclus

- `filora_catalog` & `filora_estimate` : **gratuits sans clé API** (conseil & devis TTC exact film souvenir 4K ou Filora Studio).
- `filora_balance` : solde prépayé restant en euros et capacité photo.
- `filora_restore_photo` : restauration & colorisation HD 2K (`0,50 €` TTC, recrédit auto en cas d'échec).
- `filora_animate_photo` & `filora_get_job` : animation vidéo MP4 sans filigrane (`1,20 €` à `2,40 €` TTC, restauration HD 2K préalable offerte à `0 €`).

Clés prépayées sans abonnement dès 10 € : **https://filora.fr/integrations-ia.html**
