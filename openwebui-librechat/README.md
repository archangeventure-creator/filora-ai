# Filou.dev Tool & Config Pack for Open WebUI & LibreChat

Bring **35 cloud Photo (1K–8K), editable Vector `.SVG`, 2K Archival Photo Restoration & 4K Video AI models** into **Open WebUI** and **LibreChat** with one prepaid EUR API key from **[filou.dev](https://filou.dev/en/)** — zero monthly subscription, instant automatic recredit on failed video jobs, and a **€0 instant Sandbox**.

---

## 1. Installation (1 minute)

### Open WebUI — Native Tool (`filou_media_tool.py`, v1.6.0)
1. Open **Workspace → Tools → + Create New Tool**.
2. Paste [`filou_media_tool.py`](./filou_media_tool.py) and click **Save**.
3. Enable the **Filou.dev** tool toggle in any chat.

*(Open WebUI v0.6+ also supports importing `https://filou.dev/openapi.json` as an OpenAPI 3.1 Tool Server with Bearer auth.)*

### LibreChat — Remote Streamable HTTP MCP (`librechat-filou.yaml`, MCP Server v1.5.1)
1. Copy **Block A** (`mcpServers.filou`) from [`librechat-filou.yaml`](./librechat-filou.yaml) into your `librechat.yaml` (supports per-user keys via `customUserVars`; see commented **Block B** for a shared `.env` key).
2. Restart LibreChat — all **9 live Filou MCP tools** appear automatically (`https://filou.dev/mcp`).

---

## 2. Instant €0 Sandbox Trial (2 minutes, Zero Card)

- **Open WebUI**: Leave `FILOU_API_KEY` empty and keep `ALLOW_SANDBOX_FALLBACK = True` in Tool Valves. Ask your LLM:
  > *"Check my Filou balance and generate a 1:1 editable SVG logo for a coastal coffee roaster."*
- **LibreChat**: In the MCP user settings prompt, paste the **public, non-secret €0 Sandbox key**:
  ```text
  fk_test_filora_sandbox_000000000000000000000000
  ```
- **Expected output**: Every reply clearly prints **`SANDBOX · €0.00 · demo media`** with a real preview image / `.svg` / `.mp4` link and zero charge.

---

## 3. Switch to Production (Prepaid EUR, Zero Subscription)

1. Get your prepaid EUR key (`fk_live_...`) at **[https://filou.dev/en/](https://filou.dev/en/)**.
2. Paste it in **UserValves** (per-user), **Workspace Valves** (`FILOU_API_KEY`), or the server `FILOU_API_KEY` environment variable (in LibreChat, enter it in your `customUserVars` prompt).
3. Run `check_balance` (or `filora_balance` in LibreChat) to verify your real EUR credit.
4. Generate — outputs switch to **`PRODUCTION · €X.XX`**.

**Prepaid EUR Bonus Packs (`v242`, zero subscription — [filou.dev/partenaires/](https://filou.dev/partenaires/)):**
- **Solo creators & devs**: `WELCOME_DESKTOP` — **€10 → €13 credit** (+30% bonus)
- **Teams & agencies**: `PILOTE50` — **€50 → €60 credit** (+20% bonus)
- Higher-volume packs (`TEAM200`, `ENTERPRISE500`) & 15–20% partner commissions: [https://filou.dev/partenaires/](https://filou.dev/partenaires/)

*(All prices are net EUR — VAT not applicable, art. 293 B du CGI. Stripe invoice emailed on every top-up.)*

---

## 4. Available Functions & Live `v238.1` EUR Pricing

### Open WebUI Methods (6)
| Method | Endpoint | Purpose |
|---|---|---|
| `generate_image` | `POST /v1/images/generations` | 1K–8K raster images, optional HTTPS ref image, `max_cost_cents`, `expected_pricing_version` |
| `generate_svg` | `POST /v1/images/generations` | True editable `.SVG` via `recraft-v4.1-vector` (€0.10) |
| `restore_photo` | `POST /api/partner-v1.php?action=restore` | Face-preserving 2K HD archival restoration & colorization (€0.15) |
| `generate_video` | `POST /v1/videos/generations` + `GET /v1/videos/{id}` | 480p–4K video (2–30s), live status emitter, cancellation cleanup, `auto_refunded_cents` |
| `list_filou_models` | `GET /v1/models` | Live 35-model EUR pricing table with category & max-price filters (no key needed) |
| `check_balance` | `GET /v1/balance` | Remaining prepaid EUR credit & estimated model capacity |

### Popular Use Cases (`v238.1` Live EUR Rates)
| Use Case | Model | Unit / Resolution | Live EUR |
|---|---|---|---|
| Fast concept images | `muse-image-2` | 1K / 2K per image | **€0.01** |
| Flagship 2K–8K photos | `nano-banana-3` | 2K / 4K / 8K | **€0.04 / €0.08 / €0.15** |
| 4K typography & product | `gpt-image-2.6-sunburst` | 2K / 4K | **€0.04 / €0.07** |
| Editable Vector `.SVG` | `recraft-v4.1-vector` | `.svg` | **€0.10** |
| Archival photo restore | `restore_photo` | 2K HD | **€0.15** |
| Budget 720p video | `muse-video-2` | 720p · 5s (€0.03/s) | **€0.15** |
| Everyday 1080p video | `gemini-omni-1.2-flash` | 1080p · 5s (€0.05/s) | **€0.25** |
| Dynamic 2–15s cinema | `grok-imagine-video-1.5` | 720p / 1080p · 5s | **€0.45 / €0.80** |
| Portrait facial fidelity | `kling-4.5` | 1080p · 5s (€0.19/s) | **€0.95** |
| Flagship 1080p / 4K video | `seedance-2.6` | 1080p / 4K · 5s | **€2.05 / €3.30** |

---

## 5. Troubleshooting

| Error | Cause & Fix |
|---|---|
| `HTTP 401 / 403` | API key rejected — **no render started and no silent fallback to Sandbox**. Verify `FILOU_API_KEY`. |
| `HTTP 402` | Prepaid balance too low. Top up from €10 at [https://filou.dev/en/](https://filou.dev/en/). |
| `HTTP 403` (Edge WAF) | Cloudflare blocks raw `Python-urllib/*` User-Agents; this tool sends `OpenWebUI-Filou-Tool/1.6.0` automatically (and `LibreChat-Filou/1.6.0` in YAML). |
| `HTTP 409` | `MAX_COST_CENTS` or `expected_pricing_version` guard triggered — **€0.00 debited**. |
| `Local Polling Timed Out` | Job may still finish server-side; do **not** resubmit — poll the returned `job_id` later. |

---

## 6. Running Automated Tests

```bash
python -m unittest test_openwebui_tool.py -v
```

---

## 7. Security, Data Processing (GDPR) & License

- **Legal Operator**: Vincent CONIL — Filora (EI), `SIREN 804 182 855`, 99 avenue Achille Peretti, 92200 Neuilly-sur-Seine, France (`contact@filora.fr`). VAT not applicable (`art. 293 B du CGI`).
- **Infrastructure & Subprocessors**: API gateway & billing run on **OVHcloud France** (Stripe Europe payments). Upstream model inference runs on third-party specialist model providers depending on the model ID — see **[https://filou.dev/trust/data-processing.html](https://filou.dev/trust/data-processing.html)** for subprocessors, international transfer safeguards, 30-day transient media retention, and zero-training commitments.
- **Personal Portraits & Minors**: You act as Data Controller when submitting identifiable faces (`restore_photo`, Image-to-Video); ensure valid consent / legal basis (including parental consent for minors).
- **License**: **MIT License** ([`LICENSE`](./LICENSE)) — © 2026 Vincent CONIL (Filora). Covers this integration code only, not Filou.dev services or trademarks.
