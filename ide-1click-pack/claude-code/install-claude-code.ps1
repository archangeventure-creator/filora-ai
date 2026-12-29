# 1-Click Installer — Filou.dev Remote MCP Server for Claude Code (Windows PowerShell)
# Usage:
#   .\install-claude-code.ps1                # Installs in "local" scope using $env:FILOU_API_KEY
#   .\install-claude-code.ps1 -Sandbox       # Installs with the free €0.00 Developer Sandbox key
#   .\install-claude-code.ps1 -Scope user    # Installs in "user" scope (local | user | project)
#
# SECURITY: In "project" scope without -Sandbox, writes literal ${FILOU_API_KEY} so live secrets are never committed to Git.
# Get a prepaid EUR key (from €10, zero subscription) at https://filou.dev/#activer-cle

param(
    [ValidateSet("local", "user", "project")]
    [string]$Scope = "local",
    [switch]$Sandbox
)

$ErrorActionPreference = "Stop"

if (-not (Get-Command claude -ErrorAction SilentlyContinue)) {
    Write-Error "Error: 'claude' CLI not found in PATH. Install Claude Code first."
    exit 1
}

if ($Sandbox) {
    $AuthHeader = 'Authorization: Bearer fk_test_filora_sandbox_000000000000000000000000'
    Write-Host "Installing Filou.dev MCP [SANDBOX €0] into Claude Code (scope: $Scope)..." -ForegroundColor Cyan
} elseif ($Scope -eq "project") {
    $AuthHeader = 'Authorization: Bearer ${FILOU_API_KEY}'
    Write-Host 'Installing Filou.dev MCP into project .mcp.json using literal ${FILOU_API_KEY} (set $env:FILOU_API_KEY in your shell).' -ForegroundColor Cyan
} else {
    if (-not $env:FILOU_API_KEY) {
        Write-Error 'FILOU_API_KEY is not set. Set $env:FILOU_API_KEY or rerun with -Sandbox to test at €0.00.'
        exit 1
    }
    $AuthHeader = "Authorization: Bearer $($env:FILOU_API_KEY)"
    Write-Host "Installing Filou.dev MCP into Claude Code (scope: $Scope)..." -ForegroundColor Cyan
}

# Positional <name> <url> come BEFORE variadic --header flags
& claude mcp add `
    --transport http `
    --scope $Scope `
    filou `
    https://filou.dev/mcp `
    --header $AuthHeader `
    --header "Accept: application/json, text/event-stream"

Write-Host "Done! Verify with: claude mcp list" -ForegroundColor Green
Write-Host 'First test prompt: "List Filou.dev image models and estimate a 16:9 hero visual (do not generate yet)."' -ForegroundColor Yellow
