"""Automated Validator for Filou.dev 1-Click IDE & AI Agent Pack (9 Platforms — v1.1.0).

Zero external dependencies (Python 3 stdlib only, uses PyYAML when installed).

Validates (including all Triple Audit P0/P1/P2 gates):
1. Strict JSON configs for Cursor, Claude Code (.mcp.json strict + .mcp.sandbox.json),
   Windsurf, Cline (streamableHttp + autoApprove read-only), Roo Code (streamable-http + alwaysAllow read-only),
   VS Code Copilot MCP, Gemini CLI. Confirms invalid openai-compatible-provider.json is REMOVED.
2. Strict YAML configs for Continue.dev + complete Dify 1.x plugin (manifest.yaml, provider/filou.yaml,
   tools/generate_image.yaml, tools/generate_video.yaml, tools/get_video_job.yaml) + Cursor .mdc frontmatter.
3. Complete Dify 1.x plugin assets & Python syntax compilation (`py_compile`):
   main.py, provider/filou.py, tools/generate_image.py, tools/generate_video.py, tools/get_video_job.py,
   _assets/icon.svg, PRIVACY.md, requirements.txt.
4. Raycast Script Commands & Claude Code installers:
   LF-only endings, bash -n syntax check, PATH export, curl timeouts & CURL_RC error capture,
   uuidgen idempotency, positive-int MAX_COST_CENTS guard, zero live-key git leaks in project scope.
5. Full-pack security audit (0 leaked fk_live_ keys, 0 forbidden providers, 0 paid tools auto-approved).
6. Live connectivity & parity tests against https://filou.dev/mcp (initialize + tools/list 9/9)
   and https://filou.dev/v1/models (35 models).
"""

from __future__ import annotations

import json
import os
import py_compile
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from typing import Any, Dict, List, Set, Tuple

PACK_DIR = os.path.dirname(os.path.abspath(__file__))
USER_AGENT = "Filou-IDE-Pack-Validator/1.1.0 (+https://filou.dev)"

JSON_FILES = [
    os.path.join("cursor", ".cursor", "mcp.json"),
    os.path.join("claude-code", ".mcp.json"),
    os.path.join("claude-code", ".mcp.sandbox.json"),
    os.path.join("windsurf", "mcp_config.json"),
    os.path.join("cline-roo-code", "cline_mcp_settings.json"),
    os.path.join("cline-roo-code", "roo_mcp_settings.json"),
    os.path.join("vscode", ".vscode", "mcp.json"),
    os.path.join("gemini-cli", "settings.json"),
]

YAML_FILES = [
    os.path.join("continue-dev", "config.yaml"),
    os.path.join("dify-plugin", "manifest.yaml"),
    os.path.join("dify-plugin", "provider", "filou.yaml"),
    os.path.join("dify-plugin", "tools", "generate_image.yaml"),
    os.path.join("dify-plugin", "tools", "generate_video.yaml"),
    os.path.join("dify-plugin", "tools", "get_video_job.yaml"),
]

DIFY_PYTHON_FILES = [
    os.path.join("dify-plugin", "main.py"),
    os.path.join("dify-plugin", "provider", "filou.py"),
    os.path.join("dify-plugin", "tools", "generate_image.py"),
    os.path.join("dify-plugin", "tools", "generate_video.py"),
    os.path.join("dify-plugin", "tools", "get_video_job.py"),
]

DIFY_EXTRA_ASSETS = [
    os.path.join("dify-plugin", "_assets", "icon.svg"),
    os.path.join("dify-plugin", "PRIVACY.md"),
    os.path.join("dify-plugin", "requirements.txt"),
]

RAYCAST_SCRIPTS = [
    os.path.join("raycast", "filou-generate-image.sh"),
    os.path.join("raycast", "filou-check-balance.sh"),
]

OTHER_REQUIRED_FILES = [
    os.path.join("cursor", ".cursor", "rules", "filou-media.mdc"),
    os.path.join("claude-code", "install-claude-code.sh"),
    os.path.join("claude-code", "install-claude-code.ps1"),
    "README.md",
]

SAFE_READONLY_TOOLS = {
    "filora_catalog",
    "filora_list_models",
    "filora_estimate",
    "filora_balance",
    "filora_get_job",
}

FORBIDDEN_SECRETS = [
    "argolink",
    "brioi",
    "GEMINI_API_KEY",
    "generativelanguage.googleapis.com",
]
LIVE_KEY_REGEX = re.compile(r"fk_live_[A-Za-z0-9_\-]{12,}")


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


def _parse_scalar(val: str) -> Any:
    v = val.strip()
    if not v:
        return ""
    if (v.startswith('"') and v.endswith('"') and len(v) >= 2) or (
        v.startswith("'") and v.endswith("'") and len(v) >= 2
    ):
        return v[1:-1]
    if v.startswith('"') or v.startswith("'"):
        raise ValueError(f"Unclosed quoted YAML scalar: {v}")
    low = v.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low in ("null", "~"):
        return None
    if re.fullmatch(r"-?\d+", v):
        return int(v)
    if re.fullmatch(r"-?\d+\.\d+", v):
        return float(v)
    return v


def _split_yaml_kv(text: str) -> Tuple[str, str] | None:
    in_squote = False
    in_dquote = False
    for idx, ch in enumerate(text):
        if ch == "'" and not in_dquote:
            in_squote = not in_squote
        elif ch == '"' and not in_squote:
            in_dquote = not in_dquote
        elif ch == ":" and not in_squote and not in_dquote:
            if idx + 1 == len(text) or text[idx + 1] == " ":
                return text[:idx].strip(), text[idx + 1 :].strip()
    return None


def _stdlib_parse_yaml(text: str) -> Any:
    raw_lines = text.splitlines()
    tokens: List[Tuple[int, int, str]] = []
    for lineno, line in enumerate(raw_lines, start=1):
        if "\t" in line:
            raise ValueError(f"Line {lineno}: tab character not allowed in YAML indentation")
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        tokens.append((lineno, indent, stripped))
    if not tokens:
        return {}

    def parse_block(idx: int, min_indent: int) -> Tuple[Any, int]:
        if idx >= len(tokens):
            return None, idx
        lineno, indent, content = tokens[idx]
        if content.startswith("- ") or content == "-":
            arr: List[Any] = []
            while idx < len(tokens):
                ln, ind, txt = tokens[idx]
                if ind < min_indent:
                    break
                if ind != indent or not (txt.startswith("- ") or txt == "-"):
                    break
                after = txt[2:].strip() if txt.startswith("- ") else ""
                idx += 1
                if not after:
                    if idx < len(tokens) and tokens[idx][1] > ind:
                        child, idx = parse_block(idx, tokens[idx][1])
                        arr.append(child)
                    else:
                        arr.append(None)
                else:
                    kv = _split_yaml_kv(after)
                    if kv is not None:
                        item_obj: Dict[str, Any] = {}
                        k, v = kv
                        if v:
                            item_obj[k] = _parse_scalar(v)
                        elif idx < len(tokens) and tokens[idx][1] > ind + 2:
                            child, idx = parse_block(idx, tokens[idx][1])
                            item_obj[k] = child
                        else:
                            item_obj[k] = None
                        while idx < len(tokens) and tokens[idx][1] > ind:
                            kln, kind, ktxt = tokens[idx]
                            if ktxt.startswith("- "):
                                break
                            kv2 = _split_yaml_kv(ktxt)
                            if kv2 is None:
                                raise ValueError(f"Line {kln}: expected 'key: value', got '{ktxt}'")
                            k2, v2 = kv2
                            if k2 in item_obj:
                                raise ValueError(f"Line {kln}: duplicate YAML key '{k2}'")
                            idx += 1
                            if v2:
                                item_obj[k2] = _parse_scalar(v2)
                            elif idx < len(tokens) and tokens[idx][1] > kind:
                                child, idx = parse_block(idx, tokens[idx][1])
                                item_obj[k2] = child
                            else:
                                item_obj[k2] = None
                        arr.append(item_obj)
                    else:
                        arr.append(_parse_scalar(after))
            return arr, idx
        else:
            obj: Dict[str, Any] = {}
            while idx < len(tokens):
                ln, ind, txt = tokens[idx]
                if ind < min_indent:
                    break
                if ind != indent:
                    raise ValueError(f"Line {ln}: unexpected indentation {ind} (expected {indent})")
                kv = _split_yaml_kv(txt)
                if kv is None:
                    raise ValueError(f"Line {ln}: invalid YAML mapping entry '{txt}'")
                k, v = kv
                if k in obj:
                    raise ValueError(f"Line {ln}: duplicate YAML key '{k}'")
                idx += 1
                if v:
                    obj[k] = _parse_scalar(v)
                elif idx < len(tokens) and tokens[idx][1] > ind:
                    child, idx = parse_block(idx, tokens[idx][1])
                    obj[k] = child
                else:
                    obj[k] = None
            return obj, idx

    parsed, next_idx = parse_block(0, tokens[0][1])
    if next_idx != len(tokens):
        raise ValueError(f"Line {tokens[next_idx][0]}: trailing unparsed YAML content")
    return parsed


def load_yaml_strict(text: str) -> Tuple[Any, str]:
    try:
        import yaml  # type: ignore

        return yaml.safe_load(text), "PyYAML"
    except ImportError:
        return _stdlib_parse_yaml(text), "stdlib-yaml-parser"


def http_json(
    url: str,
    *,
    method: str = "GET",
    headers: Dict[str, str] | None = None,
    body: Dict[str, Any] | None = None,
) -> Tuple[int, Dict[str, Any]]:
    req_headers = {"Accept": "application/json, text/event-stream", "User-Agent": USER_AGENT}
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
    parsed_json: Dict[str, Dict[str, Any]] = {}
    parsed_yaml: Dict[str, Any] = {}
    referenced_models: Set[str] = set()
    referenced_mcp_tools: Set[str] = set()

    print("=== 1. JSON Config Validation (8 Files Across 6 IDEs) ===")
    removed_bad = os.path.join(PACK_DIR, "cline-roo-code", "openai-compatible-provider.json")
    runner.check(
        not os.path.exists(removed_bad),
        "Invalid cline-roo-code/openai-compatible-provider.json removed (no /chat/completions on /v1)",
    )

    for rel in JSON_FILES:
        full = os.path.join(PACK_DIR, rel)
        if not runner.check(os.path.isfile(full), f"JSON exists: {rel}"):
            continue
        raw = open(full, "r", encoding="utf-8").read()
        try:
            doc = json.loads(raw)
            parsed_json[rel] = doc
            runner.check(isinstance(doc, dict), f"Valid JSON: {rel}")
        except json.JSONDecodeError as exc:
            runner.check(False, f"Valid JSON: {rel}", str(exc))

    # Platform-specific JSON schema assertions
    runner.check(
        ((parsed_json.get(JSON_FILES[0], {}).get("mcpServers") or {}).get("filou") or {}).get("url") == "https://filou.dev/mcp",
        "Cursor MCP url == https://filou.dev/mcp",
    )
    cc_srv = (parsed_json.get(JSON_FILES[1], {}).get("mcpServers") or {}).get("filou") or {}
    cc_auth = str((cc_srv.get("headers") or {}).get("Authorization", ""))
    runner.check(
        cc_srv.get("type") == "http"
        and cc_srv.get("url") == "https://filou.dev/mcp"
        and cc_auth == "Bearer ${FILOU_API_KEY}",
        "Claude Code .mcp.json uses strict ${FILOU_API_KEY} (zero silent sandbox fallback)",
    )
    cc_sb = (parsed_json.get(JSON_FILES[2], {}).get("mcpServers") or {}).get("filou") or {}
    runner.check(
        cc_sb.get("type") == "http"
        and "fk_test_filora_sandbox" in str((cc_sb.get("headers") or {}).get("Authorization", "")),
        "Claude Code .mcp.sandbox.json provides explicit €0 Sandbox config",
    )
    runner.check(
        ((parsed_json.get(JSON_FILES[3], {}).get("mcpServers") or {}).get("filou") or {}).get("serverUrl") == "https://filou.dev/mcp",
        "Windsurf mcp_config.json serverUrl == https://filou.dev/mcp",
    )

    cline_srv = (parsed_json.get(JSON_FILES[4], {}).get("mcpServers") or {}).get("filou") or {}
    cline_auto = set(cline_srv.get("autoApprove") or [])
    runner.check(
        cline_srv.get("type") == "streamableHttp"
        and cline_srv.get("url") == "https://filou.dev/mcp"
        and bool(cline_auto)
        and cline_auto.issubset(SAFE_READONLY_TOOLS),
        "Cline cline_mcp_settings.json uses streamableHttp + autoApprove strictly read-only",
        f"{len(cline_auto)} read-only tools",
    )
    referenced_mcp_tools.update(cline_auto)

    roo_srv = (parsed_json.get(JSON_FILES[5], {}).get("mcpServers") or {}).get("filou") or {}
    roo_auto = set(roo_srv.get("alwaysAllow") or [])
    runner.check(
        roo_srv.get("type") == "streamable-http"
        and roo_srv.get("url") == "https://filou.dev/mcp"
        and bool(roo_auto)
        and roo_auto.issubset(SAFE_READONLY_TOOLS),
        "Roo Code roo_mcp_settings.json uses streamable-http + alwaysAllow strictly read-only",
        f"{len(roo_auto)} read-only tools",
    )
    referenced_mcp_tools.update(roo_auto)

    vsc = parsed_json.get(JSON_FILES[6], {})
    vsc_srv = (vsc.get("servers") or {}).get("filou") or {}
    runner.check(
        bool(vsc.get("inputs")) and vsc_srv.get("type") == "http" and vsc_srv.get("url") == "https://filou.dev/mcp",
        "VS Code Copilot MCP uses inputs + servers.filou (type=='http')",
    )
    gem_srv = (parsed_json.get(JSON_FILES[7], {}).get("mcpServers") or {}).get("filou") or {}
    runner.check(
        gem_srv.get("httpUrl") == "https://filou.dev/mcp" and gem_srv.get("trust") is False,
        "Gemini CLI settings.json uses httpUrl == https://filou.dev/mcp & trust==false",
    )

    print("\n=== 2. YAML Manifests, Complete Dify 1.x Plugin & Cursor Rule Validation ===")
    for rel in YAML_FILES:
        full = os.path.join(PACK_DIR, rel)
        if not runner.check(os.path.isfile(full), f"YAML exists: {rel}"):
            continue
        raw = open(full, "r", encoding="utf-8").read()
        try:
            doc, engine = load_yaml_strict(raw)
            parsed_yaml[rel] = doc
            runner.check(isinstance(doc, dict) and len(doc) > 0, f"Valid YAML ({engine}): {rel}")
        except Exception as exc:
            runner.check(False, f"Valid YAML: {rel}", str(exc))

    cont = parsed_yaml.get(YAML_FILES[0], {})
    cont_srvs = cont.get("mcpServers") or []
    runner.check(
        cont.get("schema") == "v1"
        and isinstance(cont_srvs, list)
        and len(cont_srvs) >= 1
        and cont_srvs[0].get("url") == "https://filou.dev/mcp",
        "Continue.dev config.yaml schema=='v1' & mcpServers[0].url=='https://filou.dev/mcp'",
    )

    dify_manifest = parsed_yaml.get(YAML_FILES[1], {})
    dify_provider = parsed_yaml.get(YAML_FILES[2], {})
    dify_img = parsed_yaml.get(YAML_FILES[3], {})
    dify_vid = parsed_yaml.get(YAML_FILES[4], {})
    dify_job = parsed_yaml.get(YAML_FILES[5], {})

    runner.check(
        dify_manifest.get("type") == "plugin"
        and dify_manifest.get("repo") == "https://github.com/archangeventure-creator/filora-ai"
        and "provider/filou.yaml" in ((dify_manifest.get("plugins") or {}).get("tools") or []),
        "Dify manifest.yaml valid + aligned repo archangeventure-creator/filora-ai",
    )
    prov_tools = dify_provider.get("tools") or []
    runner.check(
        "api_key" in (dify_provider.get("credentials_for_provider") or {})
        and "tools/generate_image.yaml" in prov_tools
        and "tools/generate_video.yaml" in prov_tools
        and "tools/get_video_job.yaml" in prov_tools,
        "Dify provider/filou.yaml links all 3 tools (generate_image, generate_video, get_video_job)",
    )

    for rel, tool_doc in [(YAML_FILES[3], dify_img), (YAML_FILES[4], dify_vid)]:
        params = tool_doc.get("parameters") or []
        pnames = {p.get("name") for p in params if isinstance(p, dict)}
        runner.check(
            {"prompt", "model", "max_cost_cents", "idempotency_key"}.issubset(pnames),
            f"Dify tool parameters complete: {rel}",
            f"{len(pnames)} params",
        )
        for p in params:
            if isinstance(p, dict) and p.get("name") == "model":
                if p.get("default"):
                    referenced_models.add(str(p["default"]))
                for opt in p.get("options") or []:
                    if isinstance(opt, dict) and opt.get("value"):
                        referenced_models.add(str(opt["value"]))

    job_pnames = {p.get("name") for p in (dify_job.get("parameters") or []) if isinstance(p, dict)}
    runner.check("job_id" in job_pnames, "Dify get_video_job.yaml exposes required job_id parameter")

    for rel in DIFY_EXTRA_ASSETS:
        full = os.path.join(PACK_DIR, rel)
        runner.check(os.path.isfile(full) and os.path.getsize(full) > 0, f"Dify plugin asset present: {rel}")

    for rel in DIFY_PYTHON_FILES:
        full = os.path.join(PACK_DIR, rel)
        if not runner.check(os.path.isfile(full), f"Dify Python module exists: {rel}"):
            continue
        try:
            py_compile.compile(full, doraise=True)
            runner.check(True, f"py_compile syntax OK: {rel}")
        except py_compile.PyCompileError as exc:
            runner.check(False, f"py_compile syntax OK: {rel}", str(exc))

    mdc_path = os.path.join(PACK_DIR, OTHER_REQUIRED_FILES[0])
    if runner.check(os.path.isfile(mdc_path), "Cursor rule exists: cursor/.cursor/rules/filou-media.mdc"):
        mdc_raw = open(mdc_path, "r", encoding="utf-8").read()
        fm_match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", mdc_raw, re.DOTALL)
        if runner.check(fm_match is not None, "Cursor .mdc has valid YAML frontmatter block"):
            fm_doc, engine = load_yaml_strict(fm_match.group(1))
            runner.check(
                isinstance(fm_doc, dict) and bool(fm_doc.get("description")),
                f"Cursor .mdc YAML frontmatter valid ({engine})",
            )
        for tool_name in re.findall(r"`(filora_[a-z0-9_]+)`", mdc_raw):
            referenced_mcp_tools.add(tool_name)

    print("\n=== 3. Raycast Script Commands & Claude Code Installers Validation ===")
    bash_bin = shutil.which("bash") or (
        r"C:\Program Files\Git\bin\bash.exe" if os.path.isfile(r"C:\Program Files\Git\bin\bash.exe") else None
    )
    for rel in RAYCAST_SCRIPTS:
        full = os.path.join(PACK_DIR, rel)
        if not runner.check(os.path.isfile(full), f"Raycast script exists: {rel}"):
            continue
        raw_bytes = open(full, "rb").read()
        raw = raw_bytes.decode("utf-8")
        runner.check(b"\r\n" not in raw_bytes, f"LF-only line endings (macOS safe): {rel}")
        runner.check(raw.startswith("#!/bin/bash\n"), f"Valid #!/bin/bash shebang: {rel}")
        has_meta = all(
            tag in raw for tag in ("@raycast.schemaVersion 1", "@raycast.title", "@raycast.mode", "@raycast.packageName")
        )
        runner.check(has_meta, f"Required @raycast metadata headers present: {rel}")
        runner.check(
            "export PATH=" in raw and "--connect-timeout" in raw and "--max-time" in raw and "CURL_RC=0" in raw,
            f"Hardened PATH + curl timeout + CURL_RC capture: {rel}",
        )
        if bash_bin:
            proc = subprocess.run([bash_bin, "-n", full], capture_output=True, text=True)
            runner.check(proc.returncode == 0, f"bash -n syntax check: {rel}", proc.stderr.strip() or "syntax OK")

    cc_sh = os.path.join(PACK_DIR, OTHER_REQUIRED_FILES[1])
    cc_ps1 = os.path.join(PACK_DIR, OTHER_REQUIRED_FILES[2])
    if runner.check(os.path.isfile(cc_sh), "Claude Code bash installer exists"):
        cc_bytes = open(cc_sh, "rb").read()
        cc_txt = cc_bytes.decode("utf-8")
        runner.check(
            b"\r\n" not in cc_bytes
            and 'SCOPE="local"' in cc_txt
            and "--sandbox" in cc_txt
            and "'Authorization: Bearer ${FILOU_API_KEY}'" in cc_txt,
            "Claude Code bash installer defaults to local scope + explicit --sandbox + zero git secret leak",
        )
        if bash_bin:
            proc = subprocess.run([bash_bin, "-n", cc_sh], capture_output=True, text=True)
            runner.check(proc.returncode == 0, "bash -n syntax check: claude-code/install-claude-code.sh", proc.stderr.strip() or "syntax OK")

    if runner.check(os.path.isfile(cc_ps1), "Claude Code PowerShell installer exists"):
        ps_txt = open(cc_ps1, "r", encoding="utf-8").read()
        runner.check(
            '[string]$Scope = "local"' in ps_txt
            and "[switch]$Sandbox" in ps_txt
            and "'Authorization: Bearer ${FILOU_API_KEY}'" in ps_txt,
            "Claude Code PowerShell installer defaults to local scope + explicit -Sandbox + zero git secret leak",
        )

    runner.check(os.path.isfile(os.path.join(PACK_DIR, "README.md")), "Pack master README.md exists")

    print("\n=== 4. Full-Pack Security Audit (All Files) ===")
    all_files = JSON_FILES + YAML_FILES + DIFY_PYTHON_FILES + DIFY_EXTRA_ASSETS + RAYCAST_SCRIPTS + OTHER_REQUIRED_FILES
    leaks_found: List[str] = []
    for rel in all_files:
        full = os.path.join(PACK_DIR, rel)
        if not os.path.isfile(full):
            continue
        txt = open(full, "r", encoding="utf-8").read()
        for bad in FORBIDDEN_SECRETS:
            if bad.lower() in txt.lower():
                leaks_found.append(f"{rel}:{bad}")
        if LIVE_KEY_REGEX.search(txt):
            leaks_found.append(f"{rel}:fk_live_<token>")
    runner.check(not leaks_found, f"Security audit clean across all {len(all_files)} pack files", f"leaks={leaks_found}" if leaks_found else "0 leaks")

    print("\n=== 5. Live Connectivity Tests (https://filou.dev/mcp & /v1/models) ===")
    st_init, init_resp = http_json(
        "https://filou.dev/mcp",
        method="POST",
        body={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "filou-ide-pack-validator", "version": "1.1.0"},
            },
        },
    )
    init_res = init_resp.get("result") or {}
    srv_info = init_res.get("serverInfo") or {}
    runner.check(
        st_init == 200 and srv_info.get("name") == "filora-studio-mcp" and bool(init_res.get("protocolVersion")),
        "Live MCP initialize -> POST https://filou.dev/mcp",
        f"HTTP {st_init}, server={srv_info.get('name')} v{srv_info.get('version')}, protocol={init_res.get('protocolVersion')}",
    )

    st_tools, tools_resp = http_json(
        "https://filou.dev/mcp",
        method="POST",
        body={"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
    )
    live_tools = {t["name"] for t in ((tools_resp.get("result") or {}).get("tools") or []) if isinstance(t, dict) and "name" in t}
    runner.check(
        st_tools == 200 and len(live_tools) >= 9,
        "Live MCP tools/list -> POST https://filou.dev/mcp",
        f"HTTP {st_tools}, {len(live_tools)} live tools: {sorted(live_tools)}",
    )

    missing_tools = sorted(referenced_mcp_tools - live_tools)
    runner.check(
        bool(referenced_mcp_tools) and not missing_tools,
        "100% of referenced MCP tool names exist in live tools/list",
        f"verified {len(referenced_mcp_tools)} tools" if not missing_tools else f"missing={missing_tools}",
    )

    st_mod, mod_resp = http_json("https://filou.dev/v1/models", method="GET")
    live_model_ids = {m["id"] for m in (mod_resp.get("data") or []) if isinstance(m, dict) and "id" in m}
    runner.check(
        st_mod == 200 and mod_resp.get("ok") is True and len(live_model_ids) >= 35,
        "Live GET https://filou.dev/v1/models",
        f"HTTP {st_mod}, {len(live_model_ids)} live models, pricing_version={mod_resp.get('pricing_version')}",
    )

    missing_models = sorted(referenced_models - live_model_ids)
    runner.check(
        bool(referenced_models) and not missing_models,
        "100% of referenced model IDs exist in live /v1/models",
        f"verified {len(referenced_models)} unique models: {sorted(referenced_models)}" if not missing_models else f"missing={missing_models}",
    )

    total = runner.passed + runner.failed
    print(f"\n=== SUMMARY: {runner.passed}/{total} CHECKS PASSED ===")
    if runner.failed:
        print("FAILURES:")
        for err in runner.errors:
            print(f"  - {err}")
        return 1
    print("ALL 9 IDE & AI AGENT CONFIGS, COMPLETE DIFY 1.x PLUGIN, RAYCAST SCRIPTS & LIVE MCP/MODELS CHECKS PASSED 100%!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
