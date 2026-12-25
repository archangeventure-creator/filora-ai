# filora-studio-mcp (`v1.2.1`) — Serveur MCP Officiel Filora (France)

[![mcptry](https://mcptry.com/badge/io.github.archangeventure-creator/filora)](https://mcptry.com/servers/io.github.archangeventure-creator/filora)

Connectez **Filora** (`https://filora.fr` Monteur Pro 4K, `https://filora.fr/photo-ia.html` Photo IA HD 2K & `https://filora.studio`) à **Claude**, **Gemini CLI**, **Google Antigravity**, **ChatGPT Connectors**, **Cursor**, **Windsurf** ou **n8n** en quelques secondes.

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
      "args": ["-y", "github:archangeventure-creator/filora-ai"],
      "env": {
        "FILORA_API_KEY": "fk_live_votre_cle"
      }
    }
  }
}
```

## Les 7 outils inclus (`v1.2.1`)

- `filora_catalog` & `filora_estimate` : **gratuits sans clé API** (conseil & devis TTC exact film souvenir 4K, Photo IA HD 2K ou Filora Studio ; `photos_count` requis sur `filora_estimate`).
- `filora_balance` : solde prépayé restant en euros et capacité image/vidéo.
- `filora_restore_photo` : restauration & colorisation HD 2K (`0,15 €` TTC sur API prépayée, recrédit auto en cas d'échec).
- `filora_generate_image` : génération ou retouche d'image IA HD 2K sans filigrane (`0,15 €` TTC sur API prépayée, recrédit auto en cas d'échec).
- `filora_animate_photo` & `filora_get_job` : animation vidéo MP4 sans filigrane (`0,69 €` en 720p · 5 s, `0,99 €` en 1080p · 5 s, `1,49 €` en Cinéma 1080p · 8 s, restauration HD 2K préalable offerte à `0 €`).

Clés prépayées sans abonnement dès 10 € : **https://filora.fr/integrations-ia.html**
