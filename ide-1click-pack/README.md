# Filou.dev — 1-Click Adoption Pack for 9 IDEs & AI Agent Platforms (v1.1.0)

Connect **any major AI coding IDE, CLI agent, workflow builder, or desktop launcher** to **`https://filou.dev/mcp`** (Streamable HTTP MCP — **zero local Node/Python server to run**) and **`https://filou.dev/v1`** (35 Photo 1K–8K, Native Vector `.SVG`, and Video 480p–4K models in **prepaid EUR**).

- **Test Without a Credit Card (€0.00 Developer Sandbox Key):** `fk_test_filora_sandbox_000000000000000000000000`
- **Live Prepaid EUR Key (from €10, zero subscription):** https://filou.dev/#activer-cle
- **Triple-Audited (`GPT-6.3 Astra` × `Claude Fable 5.2` × `Claude Opus 5.6`):** Zero leaked secrets, zero auto-approved paid tools, complete Dify 1.x plugin package.

---

## First Test Prompt (Right After Install — €0.00)

Paste this prompt in your IDE/Agent right after connecting `filou` to confirm live MCP connectivity without spending a cent:

> *"List all image models on Filou.dev and estimate the cost of a 16:9 hero visual — do not generate yet."*

---

## 1-Click Install Matrix (All 9 Platforms)

| # | Platform | Config Files Included | Destination Path / Install Action & Key Notes |
|---|---|---|---|
| 1 | **Cursor** | `cursor/.cursor/mcp.json`<br>`cursor/.cursor/rules/filou-media.mdc` | Copy `.cursor/` into your project root (or `~/.cursor/mcp.json` globally) and export `FILOU_API_KEY`. *Note:* On macOS, launching Cursor from the Dock may not inherit `.zshrc` — launch from terminal or configure `~/.cursor/mcp.json` globally if `${env:FILOU_API_KEY}` is not expanded on older Cursor builds. |
| 2 | **Claude Code** | `claude-code/.mcp.json`<br>`claude-code/.mcp.sandbox.json`<br>`claude-code/install-claude-code.sh`<br>`claude-code/install-claude-code.ps1` | Run `./claude-code/install-claude-code.sh --sandbox` (macOS/Linux) or `.\claude-code\install-claude-code.ps1 -Sandbox` (Windows) to test at €0.00 in `local` scope, or export `FILOU_API_KEY` and run without `--sandbox`. `.mcp.json` uses strict `${FILOU_API_KEY}` (zero silent fallback, never writes a live key into Git). |
| 3 | **Windsurf** | `windsurf/mcp_config.json` | Merge into global `~/.codeium/windsurf/mcp_config.json` and export `FILOU_API_KEY` (Windsurf config is global-only; verify `${env:...}` support on your installed version). |
| 4 | **Cline & Roo Code** | `cline-roo-code/cline_mcp_settings.json`<br>`cline-roo-code/roo_mcp_settings.json` | Separate native MCP configs: **Cline** (`type: "streamableHttp"`, `autoApprove` — global settings only, replace placeholder directly) and **Roo Code** (`type: "streamable-http"`, `alwaysAllow`). Only the 5 free/read-only tools are pre-approved; paid tools always require confirmation. *(Note: `filou.dev/v1` is a media-only gateway without `/chat/completions` — always connect via MCP, never as a chat LLM provider.)* |
| 5 | **VS Code (GitHub Copilot MCP)** | `vscode/.vscode/mcp.json` | Copy `.vscode/mcp.json` into your workspace (`servers` root + secure `promptString` password input `${input:filou-api-key}`). |
| 6 | **Gemini CLI** | `gemini-cli/settings.json` | Merge into `~/.gemini/settings.json` (`httpUrl` Streamable HTTP, `trust: false`). Ensure `FILOU_API_KEY` is exported before launching (`echo "$FILOU_API_KEY"`), otherwise an empty `Bearer ` header causes HTTP 401. |
| 7 | **Continue.dev** | `continue-dev/config.yaml` | Copy into `~/.continue/config.yaml` (or `.continue/mcpServers/filou.yaml`), store `FILOU_API_KEY` in Continue Hub secrets or `.continue/.env`, and switch Continue to **Agent mode** to invoke MCP tools. |
| 8 | **Dify (Native MCP + Full 1.x Plugin)** | `dify-plugin/` (`manifest.yaml`, `PRIVACY.md`, `requirements.txt`, `_assets/icon.svg`, `main.py`, `provider/filou.*`, `tools/generate_image.*`, `tools/generate_video.*`, `tools/get_video_job.*`) | **Fastest path:** connect `https://filou.dev/mcp` directly in Dify's native Streamable HTTP MCP settings. **Marketplace / Self-Hosted package:** package `./dify-plugin` with `dify plugin package ./dify-plugin` (complete 3-tool Python + YAML plugin including async `get_video_job` polling). |
| 9 | **Raycast Script Commands (macOS)** | `raycast/filou-generate-image.sh`<br>`raycast/filou-check-balance.sh` | macOS prerequisite (`chmod +x raycast/*.sh`), add `raycast/` in Raycast → Settings → Extensions → Script Commands. Scripts fix non-login `PATH`, read `FILOU_API_KEY` or macOS Keychain (`security add-generic-password -a "$USER" -s "filou-api-key" -w "fk_live_..."`), validate `FILOU_MAX_COST_CENTS` / `FILOU_ASPECT_RATIO`, and print `FILOU_IDEMPOTENCY_KEY` on timeout for zero double-charge retries. |

---

## Live Remote MCP Tools Exposed by `https://filou.dev/mcp` (9 Tools)

| MCP Tool | Auth Required | Auto-Approve Safe? | Purpose |
|---|---|---|---|
| `filora_list_models` | Free (no key) | Yes (read-only) | Live EUR catalog of all 35 Photo (1K–8K), Vector `.SVG`, and Video (480p–4K) models |
| `filora_catalog` | Free (no key) | Yes (read-only) | Filora Monteur Pro 4K, Filora Studio & API offer summary |
| `filora_estimate` | Free (no key) | Yes (read-only) | Exact EUR TTC cost simulator for memory films |
| `filora_balance` | `fk_live_` or Sandbox | Yes (read-only) | Prepaid EUR balance, Stripe 3DS auto-recharge & remaining capacity |
| `filora_get_job` | `fk_live_` or Sandbox | Yes (read-only) | Poll async video/animation job + inspect `auto_refunded_cents` |
| `filora_generate_image` | `fk_live_` or `sandbox: true` | **Never** (paid) | 17 Photo (1K–8K) & Vector `.SVG` models from **€0.01** (`max_cost_cents`, `idempotency_key`) |
| `filora_generate_video` | `fk_live_` or `sandbox: true` | **Never** (paid) | 18 Text/Image-to-Video models (480p–4K) from **€0.15 / 5s** |
| `filora_restore_photo` | `fk_live_` or `sandbox: true` | **Never** (paid) | Archival 2K HD restoration & optional colorization (**€0.15** flat rate) |
| `filora_animate_photo` | `fk_live_` or `sandbox: true` | **Never** (paid) | Heritage photo animation with free 2K pre-restoration (from **€0.69**) |

---

## Manual Smoke Test (`initialize` + `tools/list`)

```bash
curl -sS -X POST https://filou.dev/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
```

## Automated Validation & Live Connectivity Test

```bash
python validate_ide_pack.py
```

Validates all JSON/YAML schemas, Dify Python compilation (`py_compile`), Raycast shell syntax (`bash -n`) + LF endings, zero leaked secrets, and live `POST https://filou.dev/mcp` (`9/9` tools) + `GET https://filou.dev/v1/models` (`35` models).
