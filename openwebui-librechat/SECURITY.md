# Security Policy — Open WebUI & LibreChat Filou.dev Pack

## Reporting a Vulnerability

Please report security issues privately to **contact@filora.fr** (subject: `[SECURITY] openwebui-filou-tool`).

## Built-In Security Guarantees (v1.6.0)

- **Immutable API origin**: All authenticated requests are pinned strictly to `https://filou.dev` with HTTP redirects disabled (prevents SSRF and Bearer-token exfiltration).
- **Strict key precedence & no silent fallback**: `UserValves -> Workspace Valves -> env FILOU_API_KEY -> Sandbox (only if ALLOW_SANDBOX_FALLBACK=True)`. An invalid key (HTTP 401/403) always fails explicitly and never falls back to Sandbox.
- **Markdown & error sanitization**: All media URLs are validated against `{filou.dev, filora.studio, filora.fr}` (HTTPS, port 443) and Markdown-escaped before rendering; raw Cloudflare HTML is never echoed to users.
- **Public non-secret Sandbox key**: `fk_test_filora_sandbox_000000000000000000000000` is an intentional public €0 demo key.
