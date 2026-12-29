# Filou.dev — 5 Native n8n Templates Pack (2027 · `v238.1` EUR)

Import **5 production-ready, 100% built-in n8n workflows** powered by **[Filou.dev](https://filou.dev/en/)** (35 Photo 8K, editable Vector `.SVG`, 2K Archival Restoration & 4K Video models with one prepaid EUR key, zero subscription, and instant auto-recredit on failed jobs).

---

## 1. Quick Import (1 minute)

Choose the edition matching your workflow:
- **Instant €0 Sandbox Testing (GitHub / Self-Hosted / Cloud)**: import any JSON directly from this folder (`01..05.json`) via **Workflows → Import from File**.
- **n8n Creator Hub / Credential-Only Production**: import from [`./creator-hub/`](./creator-hub/) (generated via `python build_templates.py` with **zero embedded keys** and native **Header Auth** credentials).

All 5 templates use **100% built-in n8n nodes** (`httpRequest`, `code`, `set`, `splitInBatches`, `wait`, `if`, `merge`, `stickyNote`, `manualTrigger`, `formTrigger`, `shopifyTrigger`, `googleDriveTrigger`) — zero unverified community-node dependencies.

---

## 2. Instant €0 Sandbox Trial (2 minutes, Zero Card)

1. Import `01-shopify-ugc-5-ads-eur.json` (or any template `01..05.json`).
2. Click **Test workflow** immediately — it runs against Filou's **public, non-secret €0 Sandbox key** (`fk_test_filora_sandbox_000000000000000000000000`), works even when `N8N_BLOCK_ENV_ACCESS_IN_NODE=true` (n8n 2.x & Cloud), and spends **€0.00**.
3. **Expected output**: Final bundle node emits `integrity_ok: true`, real demo media URLs, `cost_cents: 0`, and zero errors.

---

## 3. Switch to Production (3 Steps — Avoid Dual Auth Headers)

1. Get your prepaid EUR key (`fk_live_...`) at **[https://filou.dev/en/](https://filou.dev/en/)**.
2. In your imported workflow (or start from `./creator-hub/`):
   - **Step 1**: Delete the manual `Authorization` header on each Filou HTTP Request node (do **not** leave both manual header and credential active!).
   - **Step 2**: Set **Authentication → Generic Credential Type → Header Auth** (`Name: Authorization`, `Value: Bearer fk_live_YOUR_KEY`).
   - **Step 3**: Test 1 item first before enabling Shopify / Google Drive triggers.
3. Verify your credit at `GET https://filou.dev/v1/balance` (or enable execution pruning in n8n settings).

**Prepaid EUR Bonus Packs (`v242`, zero subscription — [filou.dev/partenaires/](https://filou.dev/partenaires/)):**
- **Solo builders & creators**: `WELCOME_DESKTOP` — **€10 → €13 credit** (+30% bonus)
- **Agencies & teams**: `PILOTE50` — **€50 → €60 credit** (+20% bonus)
- Higher-volume packs (`TEAM200`, `ENTERPRISE500`) & 15–20% n8n Creator Partner commissions: [https://filou.dev/partenaires/](https://filou.dev/partenaires/)

*(All prices are net EUR — VAT not applicable, art. 293 B du CGI. Stripe invoice emailed automatically.)*

---

## 4. Included Templates & Live `v238.1` EUR Pricing

| # | File | Creator Hub Title | Models Used | Real Production Cost (EUR) | Audience |
|---|---|---|---|---|---|
| 1 | `01-shopify-ugc-5-ads-eur.json` | Generate 5 Full HD 1080p Shopify UGC Video Ads for €2.02 | `gpt-image-2.6-sunburst` (4K €0.07), `gemini-omni-1.2-flash` (1080p 5s €0.25 × 4), `kling-4.5` (1080p 5s €0.95) | **€2.02 / product** | E-commerce brands, Meta/TikTok agencies |
| 2 | `02-youtube-shorts-faceless-factory.json` | Faceless YouTube Shorts & Reels Factory: 4 Vertical 9:16 Scenes from €0.76 | `nano-banana-3` (2K €0.04 × 4), `muse-video-2` (720p 5s €0.15 × 4) or `gemini-omni-1.2-flash` (1080p 5s €0.25 × 4) | **€0.76 (720p)** / **€1.16 (1080p)** | Faceless YouTube & Reels creators |
| 3 | `03-brand-svg-and-social-kit.json` | Client Brief to Editable Vector `.SVG` Logo + 3x 4K Social Kit (€0.31) | `recraft-v4.1-vector` (SVG €0.10), `gpt-image-2.6-sunburst` (4K €0.07 × 3) | **€0.31 / brand kit** | Web agencies, freelancers, SaaS founders |
| 4 | `04-photographer-archival-restore-animate.json` | Restore & Colorize Archival Photos in 2K HD + Animate with Kling 4.5 | Filora Restore 2K (€0.15), `kling-4.5` (1080p 5s €0.95) | **€1.10 / photo** | Photographers, genealogists, family archives |
| 5 | `05-real-estate-photo-to-video-tour.json` | Turn Real Estate Listing Photos into a 16:9 1080p Video Tour (€0.25/Room) | `gemini-omni-1.2-flash` (1080p 5s €0.25 × 4) | **€1.00 / 4-room tour** | Real estate agencies, Airbnb managers |

*Want alternative video engines? Swap any model ID with live `v238.1` options such as `grok-imagine-video-1.5` (€0.45 720p / €0.80 1080p · 5s) or `seedance-2.6` (€0.95 720p / €2.05 1080p / €3.30 4K · 5s) — see `GET https://filou.dev/v1/models`.*

---

## 5. Build, Validate & Creator Hub Pre-Submission Checklist

```bash
# 1) Regenerate zero-key Creator Hub variants into ./creator-hub/
python build_templates.py

# 2) Run full structural, security, state-machine & live API/Sandbox validation
python validate_templates.py
```

### Creator Hub Metadata (`https://n8n.io/creators/`)
- **Creator Name**: `Filou.dev (Filora France)`
- **Website**: `https://filou.dev/en/`
- **Categories**: Template 1 (`Marketing`/`Sales`), Template 2 (`Content Creation`), Template 3 (`Design`/`Marketing`), Template 4 (`Creative`/`Productivity`), Template 5 (`Real Estate`/`Marketing`).
- **Troubleshooting**:
  - `HTTP 401/403`: Verify Header Auth credential and remove duplicate manual `Authorization` headers; keep `User-Agent: Filou-n8n-Template/1.0`.
  - `HTTP 402`: Prepaid EUR balance too low — top up at [filou.dev/en/](https://filou.dev/en/).
  - `HTTP 409`: `max_cost_cents` quote guard triggered (€0.00 debited).
  - `local_poll_timeout`: Job exceeded the 10-minute per-item window — **not refunded**; check `manual_check_url` without resubmitting.
- **Publication Status**: Ready locally for Vincent's review before upload to `n8n.io/workflows`.

---

## 6. Security, Data Processing (GDPR) & License

- **Legal Operator**: Vincent CONIL — Filora (EI), `SIREN 804 182 855`, 99 avenue Achille Peretti, 92200 Neuilly-sur-Seine, France (`contact@filora.fr`). VAT not applicable (`art. 293 B du CGI`).
- **Infrastructure & Subprocessors**: API gateway & billing are hosted in France on **OVHcloud France** (Stripe Europe payments). Upstream model inference runs on third-party specialist AI providers depending on the model ID — see **[https://filou.dev/trust/data-processing.html](https://filou.dev/trust/data-processing.html)** for subprocessors, international transfer safeguards, 30-day transient media retention, and zero-training commitments.
- **Privacy & Portraits**: Template `01` sends Shopify product fields only (zero customer PII). Template `04` processes client portraits — obtain valid consent (including parental consent for minors) and configure n8n execution history pruning.
- **License**: **MIT License** ([`LICENSE`](./LICENSE)) — © 2026 Vincent CONIL (Filora). Covers these workflow templates only, not Filou.dev services or trademarks.
