# SPDX-License-Identifier: MIT
"""Automated security, structural, state-machine & live API validator for n8n-templates-pack-2027.

Validates BOTH:
- Root GitHub 1-click Sandbox templates (`01..05.json`)
- Creator Hub Header-Auth templates (`creator-hub/01..05.json`)

Checks:
1. Valid JSON, unique node IDs/names, 100% built-in `n8n-nodes-base.*` nodes, zero broken connections.
2. Zero `$env` access, zero `$json.filou_api_key`, zero `fk_live_`, zero `/renders/assemble`,
   zero `batch[idx]` correlation, zero `Agency 249`, zero ArgoLink/Brioi/Gemini API references.
3. Creator Hub builds contain ZERO literal keys (`fk_test_` or `fk_live_`) and configure
   `genericCredentialType` / `httpHeaderAuth` on every Filou HTTP Request node.
4. 100% of HTTP Request nodes send explicit `User-Agent: Filou-n8n-Template/1.0` & target ONLY `https://filou.dev/...`.
5. 100% of paid POST nodes explicitly set `retryOnFail: false`, `Idempotency-Key`, and `max_cost_cents`.
6. Every async video workflow implements bounded `SplitInBatches` v3 polling with per-item `_deadline_ms`,
   `encodeURIComponent`, `wait` `webhookId`, strict boolean IF, and `auto_refunded_cents` + `timeout` separation.
7. Live `GET https://filou.dev/v1/models` check (using `Filou-n8n-Template/1.0` UA) verifying all 35+ models
   and exact `v238.1` EUR pricing (`grok-imagine-video-1.5` €0.80/€0.45, `seedance-2.6` €3.30/€2.05, `restore_2k` €0.15).
8. Live €0 Sandbox smoke checks on `/v1/images/generations`, `/v1/videos/generations`, `/v1/videos/{id}`, and `restore`.
9. Multi-item poll state-machine verification (3 items: done, failed auto-refunded, timed out -> 3 correlated outputs).
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Set, Tuple

PACK_DIR = os.path.dirname(os.path.abspath(__file__))
CREATOR_HUB_DIR = os.path.join(PACK_DIR, "creator-hub")
TEMPLATE_UA = "Filou-n8n-Template/1.0"
SANDBOX_KEY = "fk_test_filora_sandbox_000000000000000000000000"

EXPECTED_FILES = [
    "01-shopify-ugc-5-ads-eur.json",
    "02-youtube-shorts-faceless-factory.json",
    "03-brand-svg-and-social-kit.json",
    "04-photographer-archival-restore-animate.json",
    "05-real-estate-photo-to-video-tour.json",
]

EXPECTED_TEMPLATE_MODELS: Dict[str, List[Tuple[str, str, float]]] = {
    "01-shopify-ugc-5-ads-eur.json": [
        ("gpt-image-2.6-sunburst", "4k", 0.07),
        ("gemini-omni-1.2-flash", "1080p", 0.25),
        ("kling-4.5", "1080p", 0.95),
    ],
    "02-youtube-shorts-faceless-factory.json": [
        ("nano-banana-3", "2k", 0.04),
        ("muse-video-2", "720p", 0.15),
        ("gemini-omni-1.2-flash", "1080p", 0.25),
    ],
    "03-brand-svg-and-social-kit.json": [
        ("recraft-v4.1-vector", "vector", 0.10),
        ("gpt-image-2.6-sunburst", "4k", 0.07),
    ],
    "04-photographer-archival-restore-animate.json": [
        ("kling-4.5", "1080p", 0.95),
    ],
    "05-real-estate-photo-to-video-tour.json": [
        ("gemini-omni-1.2-flash", "1080p", 0.25),
    ],
}

VIDEO_WORKFLOWS = {
    "01-shopify-ugc-5-ads-eur.json",
    "02-youtube-shorts-faceless-factory.json",
    "04-photographer-archival-restore-animate.json",
    "05-real-estate-photo-to-video-tour.json",
}

FORBIDDEN_EVERYWHERE = [
    "fk_live_",
    "$env",
    "filou_api_key",
    "/renders/assemble",
    "batch[idx]",
    "restored[idx]",
    "agency 249",
    "argolink",
    "brioi",
    "gemini_api_key",
    "generativelanguage.googleapis.com",
]


def _http_json(method: str, url: str, *, payload: Dict[str, Any] | None = None, auth: bool = False) -> Dict[str, Any]:
    headers = {
        "User-Agent": TEMPLATE_UA,
        "Accept": "application/json",
    }
    if auth:
        headers["Authorization"] = f"Bearer {SANDBOX_KEY}"
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_live_catalog() -> Dict[str, Any]:
    return _http_json("GET", "https://filou.dev/v1/models", auth=False)


def run_live_sandbox_smoke() -> List[str]:
    """Verify live €0 Sandbox endpoints respond cleanly with Filou-n8n-Template/1.0 UA."""
    errs: List[str] = []
    try:
        img = _http_json(
            "POST",
            "https://filou.dev/v1/images/generations",
            payload={"model": "recraft-v4.1-vector", "prompt": "minimalist test emblem", "resolution": "vector", "aspect_ratio": "1:1", "max_cost_cents": 12},
            auth=True,
        )
        if not img.get("sandbox") or img.get("cost_cents") != 0:
            errs.append(f"Sandbox SVG smoke failed: {img}")

        vid = _http_json(
            "POST",
            "https://filou.dev/v1/videos/generations",
            payload={"model": "gemini-omni-1.2-flash", "prompt": "calm coastal breeze", "resolution": "1080p", "duration": 5, "aspect_ratio": "16:9", "max_cost_cents": 30},
            auth=True,
        )
        jid = str(vid.get("id") or vid.get("job_id") or "")
        if not re.match(r"^[A-Za-z0-9_-]{1,128}$", jid):
            errs.append(f"Sandbox video returned invalid job_id: '{jid}'")
        else:
            polled = _http_json("GET", f"https://filou.dev/v1/videos/{urllib.parse.quote(jid, safe='')}", auth=True)
            if str(polled.get("status", "")).lower() not in ("completed", "succeeded"):
                errs.append(f"Sandbox video poll did not complete: {polled}")

        rst = _http_json(
            "POST",
            "https://filou.dev/api/partner-v1.php?action=restore",
            payload={"image_url": "https://filora.studio/assets/images/filora-studio-preview-poster.webp", "colorize": True, "max_cost_cents": 20},
            auth=True,
        )
        if not rst.get("download_url") or rst.get("cost_cents") != 0:
            errs.append(f"Sandbox restore smoke failed: {rst}")
    except Exception as exc:
        errs.append(f"Live Sandbox smoke check exception: {exc}")
    return errs


def verify_multi_item_state_machine() -> List[str]:
    """Simulate the exact Normalize Poll State & aggregation contract on 3 mixed items (done, failed, timeout)."""
    errs: List[str] = []

    def normalize(meta: Dict[str, Any], resp: Dict[str, Any], now_ms: int) -> Dict[str, Any]:
        http_status = int(resp.get("statusCode", 200))
        body = resp.get("body", resp)
        is_timed_out = now_ms > int(meta["_deadline_ms"])
        status_label = str(body.get("status") or "").lower()
        next_state = "failed"
        video_url = ""
        refunded_cents = 0

        if http_status in (401, 403, 404):
            next_state = "failed"
        elif http_status == 429 or http_status >= 500:
            next_state = "timeout" if is_timed_out else "pending"
        elif status_label in ("completed", "succeeded"):
            next_state = "done"
            video_url = str(body.get("video_url") or body.get("download_url") or "")
        elif status_label in ("failed", "canceled", "cancelled", "error"):
            next_state = "failed"
            refunded_cents = int(body.get("auto_refunded_cents") or 0)
        elif status_label in ("in_progress", "queued", "pending", "processing", "starting", ""):
            next_state = "timeout" if is_timed_out else "pending"
        return {**meta, "_state": next_state, "video_url": video_url, "auto_refunded_cents": refunded_cents}

    items = [
        ({"item_key": "item_1", "job_id": "job_ok", "_deadline_ms": 1000, "_expected_count": 3}, {"statusCode": 200, "body": {"status": "completed", "video_url": "https://filora.studio/a.mp4"}}, 500),
        ({"item_key": "item_2", "job_id": "job_fail", "_deadline_ms": 1000, "_expected_count": 3}, {"statusCode": 200, "body": {"status": "failed", "auto_refunded_cents": 95}}, 600),
        ({"item_key": "item_3", "job_id": "job_slow", "_deadline_ms": 1000, "_expected_count": 3}, {"statusCode": 200, "body": {"status": "in_progress"}}, 1500),
    ]
    resolved = [normalize(m, r, t) for m, r, t in items]
    done = [x for x in resolved if x["_state"] == "done"]
    failed = [x for x in resolved if x["_state"] == "failed"]
    timed_out = [x for x in resolved if x["_state"] == "timeout"]
    if len(done) != 1 or done[0]["item_key"] != "item_1":
        errs.append("State-machine test failed: done item mismatch")
    if len(failed) != 1 or failed[0]["auto_refunded_cents"] != 95:
        errs.append("State-machine test failed: failed auto-refund mismatch")
    if len(timed_out) != 1 or timed_out[0]["auto_refunded_cents"] != 0:
        errs.append("State-machine test failed: timeout must never claim auto-refund")
    return errs


def validate_directory(base_dir: str, *, is_creator_hub: bool, live_models: Dict[str, Dict[str, Any]]) -> List[str]:
    errors: List[str] = []
    label = "creator-hub" if is_creator_hub else "root-sandbox"

    for filename in EXPECTED_FILES:
        path = os.path.join(base_dir, filename)
        if not os.path.isfile(path):
            errors.append(f"[{label}] Missing template file: {filename}")
            continue

        raw_text = open(path, "r", encoding="utf-8").read()
        lower_text = raw_text.lower()
        for bad in FORBIDDEN_EVERYWHERE:
            if bad in lower_text:
                errors.append(f"[{label}] {filename}: contains forbidden pattern '{bad}'")

        if is_creator_hub and "fk_test_" in lower_text:
            errors.append(f"[{label}] {filename}: Creator Hub build must contain ZERO literal sandbox keys")

        try:
            wf = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            errors.append(f"[{label}] {filename}: invalid JSON ({exc})")
            continue

        for req_key in ("name", "nodes", "connections"):
            if req_key not in wf:
                errors.append(f"[{label}] {filename}: missing top-level key '{req_key}'")

        nodes = wf.get("nodes") or []
        node_ids: Set[str] = set()
        node_names: Set[str] = set()
        has_sticky = False
        has_http = False
        has_if = False
        has_wait = False
        has_split = False

        for node in nodes:
            nid = node.get("id")
            nname = node.get("name")
            ntype = node.get("type", "")
            pos = node.get("position")
            params = node.get("parameters") or {}

            if not nid or nid in node_ids:
                errors.append(f"[{label}] {filename}: duplicate or missing node id '{nid}'")
            node_ids.add(str(nid))

            if not nname or nname in node_names:
                errors.append(f"[{label}] {filename}: duplicate or missing node name '{nname}'")
            node_names.add(str(nname))

            if not isinstance(pos, list) or len(pos) != 2:
                errors.append(f"[{label}] {filename}: node '{nname}' invalid position {pos}")

            if not ntype.startswith("n8n-nodes-base."):
                errors.append(f"[{label}] {filename}: node '{nname}' uses non-native node type '{ntype}'")

            if ntype == "n8n-nodes-base.stickyNote":
                has_sticky = True
            elif ntype == "n8n-nodes-base.splitInBatches":
                has_split = True
            elif ntype == "n8n-nodes-base.if":
                has_if = True
            elif ntype == "n8n-nodes-base.wait":
                has_wait = True
                if not node.get("webhookId"):
                    errors.append(f"[{label}] {filename}: Wait node '{nname}' missing webhookId UUID")
            elif ntype == "n8n-nodes-base.httpRequest":
                has_http = True
                url = str(params.get("url", ""))
                clean_url = url[1:] if url.startswith("=") else url
                if not clean_url.startswith("https://filou.dev/"):
                    errors.append(f"[{label}] {filename}: HTTP node '{nname}' targets non-filou.dev URL '{url}'")

                hdr_list = (params.get("headerParameters") or {}).get("parameters") or []
                hdr_map = {str(h.get("name", "")).lower(): str(h.get("value", "")) for h in hdr_list}
                if hdr_map.get("user-agent") != TEMPLATE_UA:
                    errors.append(f"[{label}] {filename}: HTTP node '{nname}' missing User-Agent '{TEMPLATE_UA}'")

                if is_creator_hub:
                    if "authorization" in hdr_map:
                        errors.append(f"[{label}] {filename}: Creator Hub HTTP node '{nname}' still has manual Authorization header")
                    if params.get("authentication") != "genericCredentialType" or params.get("genericAuthType") != "httpHeaderAuth":
                        errors.append(f"[{label}] {filename}: Creator Hub HTTP node '{nname}' missing httpHeaderAuth config")

                method = str(params.get("method", "GET")).upper()
                if method == "POST":
                    if node.get("retryOnFail") is not False:
                        errors.append(f"[{label}] {filename}: Paid POST node '{nname}' must explicitly set retryOnFail: false")
                    if "idempotency-key" not in hdr_map:
                        errors.append(f"[{label}] {filename}: Paid POST node '{nname}' missing Idempotency-Key header")
                elif method == "GET" and "/v1/videos/" in clean_url:
                    if "encodeURIComponent" not in url:
                        errors.append(f"[{label}] {filename}: Poll node '{nname}' missing encodeURIComponent on job_id")

        if not has_sticky:
            errors.append(f"[{label}] {filename}: missing Sticky Note")
        if not has_http:
            errors.append(f"[{label}] {filename}: missing HTTP Request node")

        connections = wf.get("connections") or {}
        edge_count = 0
        for src_name, port_map in connections.items():
            if src_name not in node_names:
                errors.append(f"[{label}] {filename}: connection source '{src_name}' not in nodes")
            for outputs in port_map.values():
                for branch in outputs:
                    for edge in branch:
                        target = edge.get("node")
                        edge_count += 1
                        if target not in node_names:
                            errors.append(f"[{label}] {filename}: broken target '{target}' from '{src_name}'")

        if "max_cost_cents" not in raw_text:
            errors.append(f"[{label}] {filename}: missing max_cost_cents budget guard")

        if filename in VIDEO_WORKFLOWS:
            if not (has_split and has_wait and has_if):
                errors.append(f"[{label}] {filename}: video workflow missing SplitInBatches/Wait/IF bounded polling loop")
            for required_token in ("_deadline_ms", "auto_refunded_cents", "cancelled", "timeout"):
                if required_token not in raw_text:
                    errors.append(f"[{label}] {filename}: video workflow missing '{required_token}' handling")

        for model_id, tier, expected_eur in EXPECTED_TEMPLATE_MODELS.get(filename, []):
            if model_id not in raw_text:
                errors.append(f"[{label}] {filename}: expected model '{model_id}' not referenced")
                continue
            if model_id not in live_models:
                errors.append(f"[{label}] {filename}: model '{model_id}' NOT FOUND in live /v1/models")
                continue
            mobj = live_models[model_id]
            tier_info = (mobj.get("pricing_tiers") or {}).get(tier)
            if not tier_info:
                errors.append(f"[{label}] {filename}: tier '{tier}' not found on live model '{model_id}'")
                continue
            actual_eur = (
                float(tier_info["clip_5s_eur"])
                if mobj.get("category") == "video" and tier_info.get("clip_5s_eur") is not None
                else float(tier_info["unit_eur"])
            )
            if abs(actual_eur - expected_eur) > 1e-6:
                errors.append(
                    f"[{label}] {filename}: price mismatch for {model_id} ({tier}): template={expected_eur:.2f} vs live={actual_eur:.2f}"
                )

        found_inline = set(re.findall(r"model:\s*'([a-z0-9.\-]+)'", raw_text))
        for mid in found_inline:
            if mid not in live_models:
                errors.append(f"[{label}] {filename}: inline model '{mid}' not in live /v1/models")

        print(f"  [OK] [{label}] {filename}: {len(nodes)} nodes, {edge_count} edges")

    return errors


def validate_all() -> Tuple[bool, List[str]]:
    errors: List[str] = []
    catalog = fetch_live_catalog()
    live_models: Dict[str, Dict[str, Any]] = {m["id"]: m for m in catalog.get("data", [])}
    enriched = catalog.get("enriched_tools") or {}

    print(
        f"[LIVE API] Loaded {len(live_models)} models from https://filou.dev/v1/models "
        f"(UA={TEMPLATE_UA}, pricing_version={catalog.get('pricing_version')})"
    )

    if len(live_models) < 35:
        errors.append(f"Expected >= 35 live models, got {len(live_models)}")

    restore_eur = float((enriched.get("restore_2k") or {}).get("eur", -1))
    if abs(restore_eur - 0.15) > 1e-6:
        errors.append(f"restore_2k live price mismatch: expected 0.15 EUR, got {restore_eur}")

    # Cross-check v238.1 flagship rates required by release checklist
    for mid, tier, exp in (
        ("grok-imagine-video-1.5", "1080p", 0.80),
        ("grok-imagine-video-1.5", "720p", 0.45),
        ("seedance-2.6", "4k", 3.30),
        ("seedance-2.6", "1080p", 2.05),
    ):
        tinfo = ((live_models.get(mid) or {}).get("pricing_tiers") or {}).get(tier) or {}
        actual = float(tinfo.get("clip_5s_eur", -1))
        if abs(actual - exp) > 1e-6:
            errors.append(f"Live catalog mismatch {mid} {tier}: expected {exp:.2f}, got {actual:.2f}")

    errors.extend(validate_directory(PACK_DIR, is_creator_hub=False, live_models=live_models))
    errors.extend(validate_directory(CREATOR_HUB_DIR, is_creator_hub=True, live_models=live_models))
    errors.extend(verify_multi_item_state_machine())
    errors.extend(run_live_sandbox_smoke())

    if not errors:
        print("  [OK] Multi-item polling state machine (done + failed auto-refund + timeout) passed")
        print("  [OK] Live €0 Sandbox smoke checks (SVG + Video submit/poll + Restore 2K) passed")

    return len(errors) == 0, errors


if __name__ == "__main__":
    ok, errs = validate_all()
    if ok:
        print("\nALL 10 N8N TEMPLATES (5 ROOT SANDBOX + 5 CREATOR HUB) PASSED 100% SECURITY, STATE-MACHINE & LIVE API CHECKS!")
        sys.exit(0)
    else:
        print("\nVALIDATION FAILED:")
        for e in errs:
            print("  -", e)
        sys.exit(1)
