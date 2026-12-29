# Privacy Policy — Filou.dev Dify Plugin

**Publisher:** Vincent CONIL, entrepreneur individuel (EI) — Filora (SIREN 804 182 855, SIRET 804 182 855 00069), France (`contact@filora.fr`).

## Data Processed
When you invoke a Filou.dev tool inside Dify, the plugin transmits only:
- Your configured Filou.dev API key (`Authorization: Bearer ...`) to `https://filou.dev/v1/...` (or your configured `base_url`), never logged or stored outside Dify's encrypted credential vault.
- The generation parameters you pass (`prompt`, `model`, `resolution`, `aspect_ratio`, optional reference image URLs, `max_cost_cents`, `idempotency_key`, or `job_id`).

## Infrastructure & Subprocessors
- The `filou.dev` gateway and account ledger are hosted in France on **OVHcloud**.
- Submitted prompts and media inputs are forwarded strictly to execute your requested generation to the selected AI model inference provider (which may operate outside the EU depending on the selected model).
- Filora does not sell customer data or train proprietary models on submitted prompts or media.
- Full GDPR & subprocessor documentation: https://filou.dev/trust/data-processing.html
