# Security Policy — ComfyUI-Filou

## Reporting a Vulnerability

Please report security issues privately to **contact@filora.fr** (subject: `[SECURITY] ComfyUI-Filou`). Do not open public GitHub issues for suspected credential leaks, SSRF, or path-traversal flaws.

## Built-In Security Guarantees (v2.2.0)

- **Zero API keys in workflows or PNG metadata**: API keys are read strictly from the `FILOU_API_KEY` environment variable or `~/.filou/api_key` — never stored in ComfyUI node widgets.
- **Immutable API origin**: All authenticated requests (`Authorization: Bearer`) are pinned to `https://filou.dev` with HTTP redirects disabled.
- **Isolated media downloads**: Media downloads never send `Authorization`, accept only HTTPS hosts in `{filou.dev, filora.studio, filora.fr}` on port 443, enforce `Accept-Encoding: identity`, stream with strict byte caps (SVG 5 MiB, Image 32 MiB, Video 256 MiB), and write atomically.
- **Public non-secret Sandbox key**: `fk_test_filora_sandbox_000000000000000000000000` is an intentional, public €0 demo key that cannot spend money or access user data.
