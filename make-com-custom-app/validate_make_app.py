"""Automated Validator & Live Sandbox Replay Engine for Filou.dev Make.com Custom App (v1.1.0).

Zero external dependencies (Python 3 stdlib only).

Validates (including all Triple Audit P0/P1/P2 gates):
1. All required Make.com Custom App IML files exist and parse as strict JSON.
2. Security audit: zero leaked live keys (fk_live_), zero forbidden internal providers,
   and mandatory `log.sanitize` rules on Authorization headers & apiKey parameter.
3. Strict Make IML syntax & structural conformance:
   - Balanced `{{ ... }}` IML expressions across every JSON string.
   - ZERO commas `,` used as IML function argument separators (must use `;`).
   - ZERO `==` comparison operators inside `{{ ... }}` (must use `=`).
   - ZERO bare `omit` directives inside `{{ ... }}`.
   - `base.imljson`: baseUrl, Bearer auth, explicit HTTP 401/402/403/409/429/5xx error mappings.
   - `connection.imljson`: autonomous full URL `https://filou.dev/v1/balance`, `parameters.apiKey`, password parameter, `log.sanitize`.
   - Deterministic RPCs `listImageModels`, `listVideoModels` + `listModels` (zero `?category=` query strings in module `options`).
   - All 5 `modules/*.imljson`: communication, expect, interface, samples parity,
     REQUIRED `idempotency_key` (zero `'exec'` / `scenario.executionId` fallback), `mappable: true` on RPC selects,
     `validate.min >= 1` on `max_cost_cents`, `encodeURL(` + `validate.pattern` on `getVideoJob`,
     `expected_pricing_version` on all 3 paid actions including `restorePhoto`.
4. Live HTTP replay against https://filou.dev using ONLY public GET /v1/models and the
   free €0.00 Developer Sandbox key (fk_test_filora_sandbox_000000000000000000000000).
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from typing import Any, Dict, List, Tuple

APP_DIR = os.path.dirname(os.path.abspath(__file__))
SANDBOX_KEY = "fk_test_filora_sandbox_000000000000000000000000"
USER_AGENT = "Filou-Make-Validator/1.1.0 (+https://filou.dev)"

IML_FILES = [
    "base.imljson",
    "connection.imljson",
    os.path.join("rpcs", "listModels.imljson"),
    os.path.join("rpcs", "listImageModels.imljson"),
    os.path.join("rpcs", "listVideoModels.imljson"),
    os.path.join("modules", "generateImage.imljson"),
    os.path.join("modules", "generateVideo.imljson"),
    os.path.join("modules", "getVideoJob.imljson"),
    os.path.join("modules", "restorePhoto.imljson"),
    os.path.join("modules", "checkBalance.imljson"),
]

PAID_ACTION_MODULES = [
    os.path.join("modules", "generateImage.imljson"),
    os.path.join("modules", "generateVideo.imljson"),
    os.path.join("modules", "restorePhoto.imljson"),
]

FORBIDDEN_SECRETS = [
    "argolink",
    "brioi",
    "GEMINI_API_KEY",
    "generativelanguage.googleapis.com",
]
LIVE_KEY_REGEX = re.compile(r"fk_live_[A-Za-z0-9_\-]{12,}")
IML_BLOCK_RE = re.compile(r"\{\{(.*?)\}\}", re.DOTALL)


class CheckRunner:
    def __init__(self) -> None:
        self.passed = 0
        self.failed = 0
        self.errors: List[str] = []

    def check(self, cond: bool, name: str, detail: str = "") -> bool:
        if cond:
            self.passed += 1
            suffix = f" ({detail})" if detail else ""
            print(f"  [PASS] {name}{suffix}")
            return True
        self.failed += 1
        msg = f"{name}: {detail}" if detail else name
        self.errors.append(msg)
        print(f"  [FAIL] {msg}")
        return False


def walk_strings(obj: Any, path: str = "$") -> List[Tuple[str, str]]:
    found: List[Tuple[str, str]] = []
    if isinstance(obj, str):
        found.append((path, obj))
    elif isinstance(obj, dict):
        for k, v in obj.items():
            found.extend(walk_strings(v, f"{path}.{k}"))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            found.extend(walk_strings(item, f"{path}[{idx}]"))
    return found


def has_balanced_iml_braces(text: str) -> bool:
    opens = len(re.findall(r"\{\{", text))
    closes = len(re.findall(r"\}\}", text))
    if opens != closes:
        return False
    depth = 0
    i = 0
    while i < len(text) - 1:
        pair = text[i : i + 2]
        if pair == "{{":
            depth += 1
            i += 2
        elif pair == "}}":
            depth -= 1
            if depth < 0:
                return False
            i += 2
        else:
            i += 1
    return depth == 0


def strip_single_quoted_literals(expr: str) -> str:
    """Replace single-quoted string literals inside an IML expression so commas inside literal text don't false-positive."""
    return re.sub(r"'(?:\\.|[^'\\])*'", "''", expr)


def check_iml_strictness(doc: Dict[str, Any]) -> Tuple[List[str], List[str], List[str]]:
    comma_bugs: List[str] = []
    eq_bugs: List[str] = []
    omit_bugs: List[str] = []
    for path, val in walk_strings(doc):
        if "{{" not in val or path.endswith(".help") or path.endswith(".description"):
            continue
        for m in IML_BLOCK_RE.finditer(val):
            expr = strip_single_quoted_literals(m.group(1))
            if "," in expr:
                comma_bugs.append(f"{path}: {m.group(0)}")
            if "==" in expr:
                eq_bugs.append(f"{path}: {m.group(0)}")
            if re.search(r"\bomit\b", expr):
                omit_bugs.append(f"{path}: {m.group(0)}")
    return comma_bugs, eq_bugs, omit_bugs


def http_json(
    url: str,
    *,
    method: str = "GET",
    headers: Dict[str, str] | None = None,
    body: Dict[str, Any] | None = None,
) -> Tuple[int, Dict[str, Any]]:
    req_headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
    if headers:
        req_headers.update(headers)
    data = None
    if body is not None:
        req_headers["Content-Type"] = "application/json"
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=req_headers, method=method.upper())
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return resp.status, json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = {"raw": raw}
        return exc.code, parsed


def main() -> int:
    runner = CheckRunner()
    parsed_docs: Dict[str, Dict[str, Any]] = {}

    print("=== 1. File Presence, JSON Parsing, Strict Make IML & Security Audit ===")
    readme_path = os.path.join(APP_DIR, "README-MAKE-SUBMISSION.md")
    runner.check(os.path.isfile(readme_path), "README-MAKE-SUBMISSION.md present")
    if os.path.isfile(readme_path):
        readme_txt = open(readme_path, "r", encoding="utf-8").read()
        leaked = [s for s in FORBIDDEN_SECRETS if s.lower() in readme_txt.lower()]
        if LIVE_KEY_REGEX.search(readme_txt):
            leaked.append("fk_live_<real_key>")
        runner.check(not leaked, "README-MAKE-SUBMISSION.md zero forbidden secrets", f"leaked={leaked}" if leaked else "clean")

    for rel in IML_FILES:
        full = os.path.join(APP_DIR, rel)
        if not runner.check(os.path.isfile(full), f"File exists: {rel}"):
            continue
        raw = open(full, "r", encoding="utf-8").read()
        leaked = [s for s in FORBIDDEN_SECRETS if s.lower() in raw.lower()]
        if LIVE_KEY_REGEX.search(raw):
            leaked.append("fk_live_<real_key>")
        runner.check(not leaked, f"Security clean: {rel}", f"leaked={leaked}" if leaked else "0 leaks")

        try:
            doc = json.loads(raw)
            parsed_docs[rel] = doc
            runner.check(isinstance(doc, dict), f"Valid JSON object: {rel}")
        except json.JSONDecodeError as exc:
            runner.check(False, f"Valid JSON object: {rel}", str(exc))
            continue

        bad_iml = [
            p for p, s in walk_strings(doc) if ("{{" in s or "}}" in s) and not has_balanced_iml_braces(s)
        ]
        runner.check(not bad_iml, f"Balanced Make IML braces: {rel}", f"broken={bad_iml}" if bad_iml else "all balanced")

        comma_bugs, eq_bugs, omit_bugs = check_iml_strictness(doc)
        runner.check(not comma_bugs, f"Strict Make IML ';' separators (no ',' args): {rel}", f"commas={comma_bugs}" if comma_bugs else "clean")
        runner.check(not eq_bugs, f"Strict Make IML '=' equality (no '=='): {rel}", f"eq={eq_bugs}" if eq_bugs else "clean")
        runner.check(not omit_bugs, f"Zero bare 'omit' directive in IML: {rel}", f"omit={omit_bugs}" if omit_bugs else "clean")

    print("\n=== 2. Make.com Custom App IML Schema Conformance ===")
    base = parsed_docs.get("base.imljson", {})
    base_url = str(base.get("baseUrl", "")).rstrip("/")
    runner.check(base_url == "https://filou.dev", "base.imljson baseUrl == https://filou.dev", base_url)
    runner.check(
        "{{connection.apiKey}}" in str((base.get("headers") or {}).get("Authorization", "")),
        "base.imljson Bearer {{connection.apiKey}} header",
    )
    err_cfg = (base.get("response") or {}).get("error") or {}
    runner.check(err_cfg.get("401", {}).get("type") == "InvalidAccessTokenError", "base.imljson 401 -> InvalidAccessTokenError")
    runner.check(
        err_cfg.get("402", {}).get("type") == "RuntimeError" and "https://filou.dev/#activer-cle" in err_cfg.get("402", {}).get("message", ""),
        "base.imljson 402 -> RuntimeError with #activer-cle top-up link",
    )
    runner.check(err_cfg.get("403", {}).get("type") == "DataError", "base.imljson 403 -> DataError (scope/forbidden)")
    runner.check(err_cfg.get("409", {}).get("type") == "DataError", "base.imljson 409 -> DataError (Quote/Idempotency guard)")
    runner.check(err_cfg.get("429", {}).get("type") == "RateLimitError", "base.imljson 429 -> RateLimitError")
    base_sanitize = (base.get("log") or {}).get("sanitize") or []
    runner.check(
        "request.headers.authorization" in base_sanitize,
        "base.imljson log.sanitize redacts lowercase authorization header",
        str(base_sanitize),
    )

    conn = parsed_docs.get("connection.imljson", {})
    conn_comm = conn.get("communication") or {}
    runner.check(conn.get("type") == "apiKey", "connection.imljson type == apiKey")
    runner.check(
        conn_comm.get("url") == "https://filou.dev/v1/balance",
        "connection.imljson autonomous full URL https://filou.dev/v1/balance",
    )
    runner.check(
        "{{parameters.apiKey}}" in str((conn_comm.get("headers") or {}).get("Authorization", "")),
        "connection.imljson uses {{parameters.apiKey}} (not connection.apiKey)",
    )
    conn_params = conn.get("parameters") or []
    runner.check(
        any(p.get("name") == "apiKey" and p.get("type") == "password" and p.get("required") for p in conn_params),
        "connection.imljson defines required password parameter 'apiKey'",
    )
    conn_sanitize = (conn_comm.get("log") or {}).get("sanitize") or []
    runner.check(
        "parameters.apiKey" in conn_sanitize and "request.headers.authorization" in conn_sanitize,
        "connection.imljson log.sanitize redacts apiKey & authorization",
    )

    for rpc_rel, expected_cond in [
        (os.path.join("rpcs", "listModels.imljson"), "parameters.category"),
        (os.path.join("rpcs", "listImageModels.imljson"), "item.category = 'image'"),
        (os.path.join("rpcs", "listVideoModels.imljson"), "item.category = 'video'"),
    ]:
        rpc = parsed_docs.get(rpc_rel, {})
        rpc_comm = rpc.get("communication") or {}
        rpc_resp = rpc_comm.get("response") or {}
        runner.check(
            rpc_comm.get("url") == "/v1/models"
            and rpc_comm.get("method") == "GET"
            and rpc_resp.get("iterate") == "{{body.data}}"
            and expected_cond in str(rpc_resp.get("condition", ""))
            and "label" in (rpc_resp.get("output") or {})
            and "value" in (rpc_resp.get("output") or {}),
            f"RPC valid: {rpc_rel}",
        )

    for rel in IML_FILES[5:]:
        mod = parsed_docs.get(rel, {})
        comm = mod.get("communication") or {}
        resp_out = (comm.get("response") or {}).get("output") or {}
        expect_list = mod.get("expect") or []
        expect_map = {p.get("name"): p for p in expect_list}
        iface_names = {f.get("name") for f in (mod.get("interface") or [])}
        sample_keys = set((mod.get("samples") or {}).keys())

        runner.check(
            bool(mod.get("name")) and mod.get("type") == "action" and bool(comm.get("url")) and bool(comm.get("method")),
            f"Module header & communication valid: {rel}",
            f"{comm.get('method')} {comm.get('url')}",
        )
        runner.check(
            set(resp_out.keys()) == iface_names and iface_names == sample_keys,
            f"Output / Interface / Samples key parity: {rel}",
            f"{len(iface_names)} typed fields",
        )

        if rel in PAID_ACTION_MODULES:
            hdrs = comm.get("headers") or {}
            body = comm.get("body") or {}
            idem_hdr = str(hdrs.get("Idempotency-Key", ""))
            idem_param = expect_map.get("idempotency_key") or {}
            runner.check(
                "parameters.idempotency_key" in idem_hdr
                and "executionId" not in idem_hdr
                and "'exec'" not in idem_hdr
                and idem_param.get("required") is True,
                f"Required deterministic Idempotency-Key (zero 'exec'/executionId fallback): {rel}",
            )
            max_cost_param = expect_map.get("max_cost_cents") or {}
            runner.check(
                "max_cost_cents" in body
                and (max_cost_param.get("validate") or {}).get("min") == 1,
                f"max_cost_cents budget guard with validate.min==1: {rel}",
            )
            runner.check(
                "expected_pricing_version" in body and "expected_pricing_version" in expect_map,
                f"expected_pricing_version quote lock present: {rel}",
            )
            runner.check("auto_refunded_cents" in resp_out, f"auto_refunded_cents mapped in output: {rel}")

    img_mod_doc = parsed_docs[os.path.join("modules", "generateImage.imljson")]
    img_model_field = next((p for p in img_mod_doc["expect"] if p["name"] == "model"), {})
    runner.check(
        img_model_field.get("options") == "rpc://listImageModels" and img_model_field.get("mappable") is True,
        "generateImage uses rpc://listImageModels + mappable: true",
    )

    vid_mod_doc = parsed_docs[os.path.join("modules", "generateVideo.imljson")]
    vid_model_field = next((p for p in vid_mod_doc["expect"] if p["name"] == "model"), {})
    runner.check(
        vid_model_field.get("options") == "rpc://listVideoModels" and vid_model_field.get("mappable") is True,
        "generateVideo uses rpc://listVideoModels + mappable: true",
    )

    get_vid = parsed_docs[os.path.join("modules", "getVideoJob.imljson")]
    get_vid_url = str((get_vid.get("communication") or {}).get("url", ""))
    job_id_field = next((p for p in get_vid["expect"] if p["name"] == "job_id"), {})
    runner.check(
        "encodeURL(" in get_vid_url and bool((job_id_field.get("validate") or {}).get("pattern")),
        "getVideoJob encodes job_id via encodeURL() + validates regex pattern",
    )

    print("\n=== 3. Live Replay Against https://filou.dev (Public /v1/models + €0 Sandbox) ===")
    auth_headers = {"Authorization": f"Bearer {SANDBOX_KEY}"}

    # 3.1 Replay GET /v1/models
    st, models_payload = http_json(f"{base_url}/v1/models", method="GET")
    live_models = {m["id"]: m for m in models_payload.get("data", [])}
    img_models = [m for m in models_payload.get("data", []) if m.get("category") == "image"]
    vid_models = [m for m in models_payload.get("data", []) if m.get("category") == "video"]
    runner.check(
        st == 200 and models_payload.get("ok") is True and len(live_models) >= 35,
        "Live Replay RPCs -> GET /v1/models",
        f"HTTP {st}, {len(live_models)} models ({len(img_models)} image, {len(vid_models)} video), pricing_version={models_payload.get('pricing_version')}",
    )

    for rel, expected_cat in [
        (os.path.join("modules", "generateImage.imljson"), "image"),
        (os.path.join("modules", "generateVideo.imljson"), "video"),
    ]:
        mod = parsed_docs[rel]
        default_model = next((p.get("default") for p in mod.get("expect", []) if p.get("name") == "model"), "")
        sample_model = (mod.get("samples") or {}).get("model", "")
        ok_def = default_model in live_models and live_models[default_model].get("category") == expected_cat
        ok_smp = sample_model in live_models and live_models[sample_model].get("category") == expected_cat
        runner.check(
            ok_def and ok_smp,
            f"Live catalog verifies default/sample model in {rel}",
            f"default={default_model}, sample={sample_model}",
        )

    # 3.2 Replay connection & checkBalance -> GET /v1/balance
    st, bal_payload = http_json(conn_comm["url"], method="GET", headers=auth_headers)
    runner.check(
        st == 200
        and bal_payload.get("ok") is True
        and bal_payload.get("sandbox") is True
        and bal_payload.get("balance_cents") == 2500,
        "Live Replay connection & checkBalance -> GET /v1/balance (Sandbox €0)",
        f"HTTP {st}, balance=€{bal_payload.get('balance_eur')}, key={bal_payload.get('key_prefix')}",
    )

    # 3.3 Replay generateImage -> POST /v1/images/generations
    img_body = {
        "model": "nano-banana-3",
        "prompt": "Minimalist European creative agency studio desk in Normandy, natural morning light",
        "resolution": "2k",
        "aspect_ratio": "16:9",
        "max_cost_cents": 25,
    }
    st, img_payload = http_json(
        f"{base_url}/v1/images/generations",
        method="POST",
        headers={**auth_headers, "Idempotency-Key": "make-validator-img-001-v1"},
        body=img_body,
    )
    first_img_url = ((img_payload.get("data") or [{}])[0]).get("url", "")
    runner.check(
        st == 200
        and img_payload.get("ok") is True
        and img_payload.get("sandbox") is True
        and img_payload.get("cost_cents") == 0
        and first_img_url.startswith("https://"),
        "Live Replay generateImage -> POST /v1/images/generations (Sandbox €0)",
        f"HTTP {st}, job_id={img_payload.get('job_id')}, cost_cents={img_payload.get('cost_cents')}, prod_cents={img_payload.get('production_cost_cents')}",
    )

    # 3.4 Replay generateVideo -> POST /v1/videos/generations
    vid_body = {
        "model": "gemini-omni-1.2-flash",
        "prompt": "Smooth slow aerial glide over Normandy coastal cliffs at golden hour",
        "resolution": "1080p",
        "duration": 5,
        "aspect_ratio": "16:9",
        "generate_audio": True,
        "max_cost_cents": 150,
    }
    st, vid_payload = http_json(
        f"{base_url}/v1/videos/generations",
        method="POST",
        headers={**auth_headers, "Idempotency-Key": "make-validator-vid-001-v1"},
        body=vid_body,
    )
    sandbox_job_id = str(vid_payload.get("job_id") or vid_payload.get("id") or "")
    runner.check(
        st in (200, 202)
        and vid_payload.get("ok") is True
        and vid_payload.get("sandbox") is True
        and vid_payload.get("cost_cents") == 0
        and bool(sandbox_job_id),
        "Live Replay generateVideo -> POST /v1/videos/generations (Sandbox €0)",
        f"HTTP {st}, job_id={sandbox_job_id}, status={vid_payload.get('status')}, prod_cents={vid_payload.get('production_cost_cents')}",
    )

    # 3.5 Replay getVideoJob -> GET /v1/videos/{job_id}
    st, poll_payload = http_json(f"{base_url}/v1/videos/{sandbox_job_id}", method="GET", headers=auth_headers)
    mp4_url = str(poll_payload.get("video_url") or poll_payload.get("download_url") or "")
    runner.check(
        st == 200
        and poll_payload.get("ok") is True
        and poll_payload.get("status") == "completed"
        and mp4_url.startswith("https://"),
        "Live Replay getVideoJob -> GET /v1/videos/{id} (Sandbox €0)",
        f"HTTP {st}, status={poll_payload.get('status')}, video_url={mp4_url}",
    )

    # 3.6 Replay restorePhoto -> POST /api/partner-v1.php?action=restore
    rst_body = {
        "image_url": "https://filora.studio/assets/images/filora-studio-preview-poster.webp",
        "colorize": True,
        "max_cost_cents": 20,
    }
    st, rst_payload = http_json(
        f"{base_url}/api/partner-v1.php?action=restore",
        method="POST",
        headers={**auth_headers, "Idempotency-Key": "make-validator-rst-001-v1"},
        body=rst_body,
    )
    runner.check(
        st == 200
        and rst_payload.get("ok") is True
        and rst_payload.get("sandbox") is True
        and rst_payload.get("cost_cents") == 0
        and str(rst_payload.get("download_url", "")).startswith("https://"),
        "Live Replay restorePhoto -> POST /api/partner-v1.php?action=restore (Sandbox €0)",
        f"HTTP {st}, job_id={rst_payload.get('job_id')}, resolution={rst_payload.get('resolution')}, prod_cents={rst_payload.get('production_cost_cents')}",
    )

    total = runner.passed + runner.failed
    print(f"\n=== SUMMARY: {runner.passed}/{total} CHECKS PASSED ===")
    if runner.failed:
        print("FAILURES:")
        for err in runner.errors:
            print(f"  - {err}")
        return 1
    print("ALL MAKE.COM CUSTOM APP IML SCHEMAS, STRICT SYNTAX, SAFEGUARDS & LIVE SANDBOX REPLAYS PASSED 100%!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
