# Filou.dev — Official Make.com Custom App (IML Submission Dossier v1.1.0)

> **Target Ecosystem:** Make.com — #1 no-code automation platform across European digital, e-commerce, and creative agencies billing in **EUR**.  
> **Test Without a Credit Card (€0.00 Sandbox Key):** `fk_test_filora_sandbox_000000000000000000000000`  
> **Status:** Triple-audited (`GPT-6.3 Astra` × `Claude Fable 5.2` × `Claude Opus 5.6`) — ready for Make Developer Portal import & DevTool verification (zero external publication performed yet).

---

## 1. Why European Make.com Agencies Adopt Filou.dev

| Agency Pain Point on US AI APIs | Filou.dev Make.com App Advantage |
|---|---|
| Multiple USD subscriptions & FX bank fees | **1 single prepaid EUR wallet** (from €10, **€0/month** subscription, French EUR invoice) |
| Runaway scenario loops draining credit cards | **You set the ceiling, the API enforces it:** `max_cost_cents` (`HTTP 409`, **€0.00 debited**) + required `Idempotency-Key` |
| Lost budget when upstream video render fails | Automatic wallet credit returned in **`auto_refunded_cents`** / **`auto_refunded_eur`** |
| Hardcoded outdated model lists | Live deterministic RPCs (`listImageModels`, `listVideoModels`, `listModels`) synced with all **35 models** on `GET /v1/models` (`mappable: true`) |
| Complex API testing before client sign-off | Instant **€0.00 Sandbox mode** with identical JSON schemas across images, SVG, restoration & video |

---

## 2. Package Architecture (Official Make IML Layout)

```text
make-com-custom-app/
├── base.imljson                   # Base URL (https://filou.dev), Bearer auth, HTTP 401/402/403/409/429/5xx error map, log.sanitize
├── connection.imljson             # Autonomous API Key connection (full https://filou.dev/v1/balance URL, parameters.apiKey, log.sanitize)
├── rpcs/
│   ├── listImageModels.imljson    # Deterministic dropdown RPC for all 17 live Image & Vector .SVG models
│   ├── listVideoModels.imljson    # Deterministic dropdown RPC for all 18 live Video models (480p–4K)
│   └── listModels.imljson         # General catalog RPC (all 35 live models, optional category filter)
├── modules/
│   ├── generateImage.imljson      # POST /v1/images/generations (17 Photo 1K–8K & Recraft V4.1 Vector .SVG models)
│   ├── generateVideo.imljson      # POST /v1/videos/generations (18 Async Video models 480p–4K, HTTP 202)
│   ├── getVideoJob.imljson        # GET  /v1/videos/{{encodeURL(trim(parameters.job_id))}} (MP4 URL + auto_refunded_cents)
│   ├── restorePhoto.imljson       # POST /api/partner-v1.php?action=restore (2K HD restoration & colorization, €0.15)
│   └── checkBalance.imljson       # GET  /v1/balance (Prepaid EUR balance, 3DS auto-recharge, remaining capacity, low-balance flag)
├── validate_make_app.py           # Zero-dependency strict Make IML validator + live Sandbox HTTP replay suite
└── README-MAKE-SUBMISSION.md      # This Make Developer Portal & Partner Review dossier
```

---

## 3. Built-In Production Guardrails (Agency-Grade Reliability)

1. **Required Deterministic `Idempotency-Key` (Zero Double-Charge on Retries):**
   Every paid action module (`generateImage`, `generateVideo`, `restorePhoto`) requires an explicit `idempotency_key` mapped from your upstream business ID — **never** a random UUID and **never** a scenario execution ID (which changes on manual rerun and collides across Iterator bundles):
   - Recommended Make mapping: `filou-img-{{1.id}}-v1` (or `filou-vid-{{1.record_id}}-v1`, `filou-rst-{{1.file_id}}-v1`).
   - Increment `-v1` → `-v2` whenever you intentionally want to regenerate an asset.
   - Make `ConnectionError` (5xx) and `RateLimitError` (429) retries safely replay the same `Idempotency-Key` with zero extra charge.
2. **`max_cost_cents` & `expected_pricing_version` (`HTTP 409` → Make `DataError`):**
   Every paid action — including `restorePhoto` — supports a hard EUR-cent ceiling (`validate.min: 1`). If live price exceeds your margin cap, Filou.dev returns **HTTP 409** (**€0.00 debited**) and Make stops cleanly without retrying.
3. **Strict Make HTTP Error Classification (`base.imljson`):**
   - `401` → `InvalidAccessTokenError` (Invalid or revoked API key)
   - `402` → `RuntimeError` (Insufficient prepaid EUR balance + direct top-up link `https://filou.dev/#activer-cle`)
   - `403` → `DataError` (Action forbidden / sub-key scope denied — reconnecting won't fix)
   - `409` → `DataError` (Quote/budget guard `€0.00` debited or idempotency conflict)
   - `429` → `RateLimitError` (Respects `Retry-After`, safe retry with same `Idempotency-Key`)
   - `500 / 502 / 503 / 504` → `ConnectionError` (Transient upstream error; surfaces `auto_refunded_cents`)
4. **Synchronous Timeout Note (`restorePhoto`):**
   Make custom app modules enforce a ~40 s HTTP timeout. Heavy archival scans on `restorePhoto` can approach this limit; the required deterministic `Idempotency-Key` ensures any automatic retry returns the completed job without double billing.
5. **Strict Secret Redaction (`log.sanitize`):**
   Both `base.imljson` and `connection.imljson` sanitize `request.headers.authorization`, `request.headers.Authorization`, and `parameters.apiKey`.

---

## 4. Three Ready-to-Clone Agency Make.com Scenarios

1. **Airtable / Google Sheets → Hero Visuals → Google Drive**
   `[Watch Records] → [Check Balance] → [Generate Image (idempotency_key: filou-img-{{1.id}}-v1, max_cost_cents: 15)] → [HTTP: Get a File] → [Google Drive: Upload]`
2. **Shopify Product Created → 4K Studio Packshot (`GPT Image 2.6 Sunburst` €0.07)**
   `[Shopify: Watch Products] → [Generate Image (model: gpt-image-2.6-sunburst, resolution: 4k, idempotency_key: shopify-{{1.id}}-hero-v1, max_cost_cents: 10)] → [Shopify: Add Product Image]`
3. **Archival Photo Intake → 2K Restoration & Colorization → Client Email (€0.15)**
   `[Typeform / Tally Watch] → [Restore Photo (idempotency_key: rst-{{1.response_id}}-v1, colorize: true, max_cost_cents: 20)] → [Gmail / Resend: Deliver 2K Link]`

**Async Video Polling Pattern:**
```text
[Check Balance] → [Generate Video (HTTP 202, idempotency_key: vid-{{1.id}}-v1)]
  → [Tools: Repeater (max 15)] → [Tools: Sleep (10s)] → [Get Video Job Status]
  → [Router]
       ├── Route 1 (is_completed = true) → Upload MP4 to Google Drive / Shopify / Frame.io
       └── Route 2 (is_failed = true)    → Slack Alert with `auto_refunded_eur` + `error_message`
```

---

## 5. Step-by-Step Import & Verification in Make Developer Portal

1. Log in to **Make.com → My Apps → Create a new app** (`Filou.dev`, theme `#0E3126`, square `512×512` logo).
2. Paste `base.imljson` into **Base**, `connection.imljson` into **Connection**, the 3 RPC files (`listImageModels`, `listVideoModels`, `listModels`) into **RPCs**, and the 5 action modules into **Modules**.
3. Run pre-submission validation locally:
   ```bash
   python validate_make_app.py
   ```
4. **Make DevTool Acceptance Checklist before App Store Submission:**
   - Verify empty optional fields (`max_cost_cents`, `expected_pricing_version`, `image_urls`) are absent from the serialized JSON body in Make DevTool.
   - Replay the same `Idempotency-Key` twice and verify only 1 debit occurs.
   - Verify `401`, `402`, `409`, and `429` error handling in scenario test runs.

---

## 6. Make App Review Submission Metadata (Draft — Ready for Vincent)

- **Publisher:** Filora France (`https://filou.dev/#activer-cle`)
- **Support Email:** `contact@filora.fr`
- **Category:** `AI Tools` / `Images & Videos` / `Marketing`
- **Reviewer Test Account (No Card Required):** Paste `fk_test_filora_sandbox_000000000000000000000000` in the Connection API Key field to run all 5 modules end-to-end at **€0.00**.
- **Publication Gate:** Not yet submitted to Make App Store; awaiting Vincent's go-ahead.
