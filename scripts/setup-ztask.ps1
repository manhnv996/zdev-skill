<#
.SYNOPSIS
  Install the ZTask MCP server for Claude Code (and optionally Codex) without the token ever passing through chat.

.DESCRIPTION
  Token source, first found wins (the token is never printed):
    1. environment variable ZTASK_PAT
    2. secrets file (default: <repo>\secrets\ztask.env, line ZTASK_PAT=<token>; git-ignored)
    3. the token of an existing "ztask" MCP entry in ~/.claude.json (re-install / add Codex on the same machine)
    4. -Prompt: hidden input in the user's own PowerShell window (not available to an agent's non-interactive shell)

  Steps: find or install uv -> claude mcp add (user scope) -> check "claude mcp get" reports Connected.
  Already installed and Connected: nothing to do (exit 0). Safe to run again.

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\setup-ztask.ps1
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\setup-ztask.ps1 -Prompt -Save   # user's own window
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\setup-ztask.ps1 -Check

.NOTES
  Exit codes: 0 ok | 2 no token | 3 uv missing | 4 claude CLI missing | 5 claude mcp add failed |
              6 installed but not Connected | 7 not installed (-Check) | 8 bad token format
#>
[CmdletBinding()]
param(
    [string]$SecretsFile = '',
    [switch]$Prompt,
    [switch]$Save,
    [switch]$Check,
    [switch]$Force,
    [switch]$Codex,
    [string]$CodexConfig = '',
    [string]$Name = 'ztask'
)

# Continue, not Stop: in Windows PowerShell 5.1 a native command writing to stderr (claude, pip) would otherwise throw.
$ErrorActionPreference = 'Continue'
$ServerUrl = 'https://ztask.zingplay.com/ztask-mcp.py'
$TokenPage = 'https://ztask.zingplay.com/account/tokens'
$RepoRoot = Split-Path -Parent $PSScriptRoot
if ($SecretsFile -eq '') { $SecretsFile = Join-Path $RepoRoot 'secrets\ztask.env' }
if ($CodexConfig -eq '') { $CodexConfig = Join-Path $env:USERPROFILE '.codex\config.toml' }

function Write-Step([string]$text) { Write-Host ('[setup-ztask] ' + $text) }

# #region Token
function Read-SecretsFile([string]$path) {
    if (-not (Test-Path -LiteralPath $path)) { return '' }
    foreach ($line in [IO.File]::ReadAllLines($path)) {
        $t = $line.Trim()
        if ($t -eq '' -or $t.StartsWith('#')) { continue }
        if ($t -match '^ZTASK_PAT\s*=\s*(.*)$') {
            $v = $Matches[1].Trim().Trim('"').Trim("'")
            if ($v -ne '') { return $v }
        }
    }
    return ''
}

function Read-ClaudeConfigToken {
    $path = Join-Path $env:USERPROFILE '.claude.json'
    if (-not (Test-Path -LiteralPath $path)) { return '' }
    $raw = [IO.File]::ReadAllText($path)
    try {
        $cfg = $raw | ConvertFrom-Json
        $server = $cfg.mcpServers.ztask
        if ($server -and $server.env -and $server.env.ZTASK_PAT) { return [string]$server.env.ZTASK_PAT }
        return ''
    } catch { }
    # ConvertFrom-Json of Windows PowerShell 5.1 refuses very large files: read the user-scope entry by pattern instead.
    $at = $raw.IndexOf('"mcpServers"')
    if ($at -lt 0) { return '' }
    $m = [regex]::Match($raw.Substring($at), '"ztask"\s*:\s*\{[^{}]*"env"\s*:\s*\{[^{}]*"ZTASK_PAT"\s*:\s*"([^"]+)"')
    if ($m.Success) { return $m.Groups[1].Value }
    return ''
}

function Read-HiddenToken {
    try {
        $secure = Read-Host -AsSecureString ('Paste your ZTask token (from ' + $TokenPage + ')')
        $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
        try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr).Trim() }
        finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
    } catch {
        return ''
    }
}

function Save-SecretsFile([string]$path, [string]$token) {
    $dir = Split-Path -Parent $path
    if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
    $text = "# ZTask personal token (git-ignored). Page: $TokenPage`r`nZTASK_PAT=$token`r`n"
    [IO.File]::WriteAllText($path, $text, (New-Object Text.UTF8Encoding $false))
}

function Get-Token {
    if ($env:ZTASK_PAT) { Write-Step 'token: environment variable ZTASK_PAT'; return $env:ZTASK_PAT.Trim() }
    $fromFile = Read-SecretsFile $SecretsFile
    if ($fromFile -ne '') { Write-Step ('token: ' + $SecretsFile); return $fromFile }
    $fromCfg = Read-ClaudeConfigToken
    if ($fromCfg -ne '') { Write-Step 'token: existing ztask entry in ~/.claude.json'; return $fromCfg }
    if ($Prompt) {
        $typed = Read-HiddenToken
        if ($typed -ne '') {
            if ($Save) { Save-SecretsFile $SecretsFile $typed; Write-Step ('token saved to ' + $SecretsFile) }
            return $typed
        }
    }
    return ''
}
# #endregion

# #region Tools
function Find-Claude {
    $cmds = @(Get-Command claude -All -ErrorAction SilentlyContinue | Where-Object {
        $_.CommandType -eq 'Application' -and ($_.Source -like '*.exe' -or $_.Source -like '*.cmd') })
    if ($cmds.Count -gt 0) { return $cmds[0].Source }
    return ''
}

function Find-Uv {
    $cmd = Get-Command uv -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($cmd) { return $cmd.Source }
    $patterns = @(
        (Join-Path $env:USERPROFILE '.local\bin\uv.exe'),
        (Join-Path $env:APPDATA 'Python\Python3*\Scripts\uv.exe'),
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python3*\Scripts\uv.exe'),
        (Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Links\uv.exe')
    )
    foreach ($p in $patterns) {
        $hit = Get-ChildItem -Path $p -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | Select-Object -First 1
        if ($hit) { return $hit.FullName }
    }
    return ''
}

function Install-Uv {
    $py = Get-Command py -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($py) {
        Write-Step 'uv not found: py -3 -m pip install --user uv'
        & $py.Source -3 -m pip install --user --quiet uv
        return
    }
    $python = Get-Command python -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($python) {
        Write-Step 'uv not found: python -m pip install --user uv'
        & $python.Source -m pip install --user --quiet uv
    }
}

# claude mcp get prints the environment (the token): only the Status line is read, nothing is echoed.
function Get-McpStatus([string]$claude) {
    $prev = [Console]::OutputEncoding
    try {
        [Console]::OutputEncoding = [Text.Encoding]::UTF8
        $out = & $claude mcp get $Name 2>&1 | Out-String
    } finally {
        [Console]::OutputEncoding = $prev
    }
    if ($out -notmatch '(?m)^\s*Status:') { return 'missing' }
    if ($out -match '(?m)^\s*Status:.*\bConnected\b' -and $out -notmatch '(?m)^\s*Status:.*(Failed|failed|not connected)') { return 'connected' }
    return 'not-connected'
}

function Hide-Token([string]$text, [string]$token) {
    if ($token -ne '') { return $text.Replace($token, '<token>') }
    return $text
}
# #endregion

# #region Codex
function Set-CodexServer([string]$uv, [string]$token) {
    $header = "[mcp_servers.$Name]"
    $text = ''
    if (Test-Path -LiteralPath $CodexConfig) { $text = [IO.File]::ReadAllText($CodexConfig) }
    if ($text.Contains($header)) {
        if (-not $Force) { Write-Step ('Codex: ' + $header + ' already in ' + $CodexConfig + ' (use -Force to replace)'); return }
        Copy-Item -LiteralPath $CodexConfig -Destination ($CodexConfig + '.bak-setup-ztask') -Force
        $kept = New-Object System.Collections.Generic.List[string]
        $skip = $false
        foreach ($line in ($text -split "`r?`n")) {
            $t = $line.Trim()
            if ($t -eq $header -or $t -eq "[mcp_servers.$Name.env]") { $skip = $true; continue }
            if ($skip -and $t.StartsWith('[')) { $skip = $false }
            if (-not $skip) { $kept.Add($line) }
        }
        $text = ($kept -join "`r`n").TrimEnd() + "`r`n"
    } elseif (Test-Path -LiteralPath $CodexConfig) {
        Copy-Item -LiteralPath $CodexConfig -Destination ($CodexConfig + '.bak-setup-ztask') -Force
    } else {
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $CodexConfig) | Out-Null
    }
    $block = "`r`n$header`r`ncommand = '$uv'`r`nargs = [""run"", ""$ServerUrl""]`r`n`r`n[mcp_servers.$Name.env]`r`nZTASK_PAT = ""$token""`r`n"
    [IO.File]::WriteAllText($CodexConfig, $text.TrimEnd() + "`r`n" + $block, (New-Object Text.UTF8Encoding $false))
    Write-Step ('Codex: wrote ' + $header + ' to ' + $CodexConfig + ' (open a new Codex session to load it)')
}
# #endregion

# #region Main
$claude = Find-Claude
if ($claude -eq '') { Write-Step 'ERROR: Claude Code CLI (claude) not found. Install Claude Code first.'; exit 4 }

$status = Get-McpStatus $claude
if ($Check) {
    Write-Step ("MCP '" + $Name + "': " + $status)
    if ($status -eq 'connected') { exit 0 }
    if ($status -eq 'missing') { exit 7 }
    exit 6
}
if ($status -eq 'connected' -and -not $Force -and -not $Codex) {
    Write-Step ("MCP '" + $Name + "' is already installed and Connected. Nothing to do.")
    exit 0
}

$token = Get-Token
if ($token -eq '') {
    Write-Step ('NO TOKEN. Create one at ' + $TokenPage + ', then either:')
    Write-Step ('  a) put it in ' + $SecretsFile + ' as ZTASK_PAT=<token> (template: secrets\ztask.env.example), then run this script again; or')
    Write-Step '  b) run this script yourself with -Prompt -Save and paste the token at the hidden prompt.'
    exit 2
}
if ($token -notmatch '^[A-Za-z0-9._~+/=-]+$') { Write-Step 'ERROR: the token has unexpected characters (spaces, quotes?). Check the secrets file.'; exit 8 }

$uv = Find-Uv
if ($uv -eq '') { Install-Uv; $uv = Find-Uv }
if ($uv -eq '') { Write-Step 'ERROR: uv not found and could not be installed (needs Python 3: py -3 -m pip install --user uv).'; exit 3 }
Write-Step ('uv: ' + $uv)

if ($status -ne 'missing' -and ($Force -or $status -ne 'connected')) {
    Write-Step ("removing the old '" + $Name + "' entry (user scope)")
    $null = & $claude mcp remove $Name -s user 2>&1
}
$added = $false
if ($status -ne 'connected' -or $Force) {
    $addArgs = @('mcp', 'add', $Name, '--scope', 'user', '--env', ('ZTASK_PAT=' + $token), '--', $uv, 'run', $ServerUrl)
    $out = & $claude @addArgs 2>&1 | Out-String
    if ($LASTEXITCODE -ne 0) {
        Write-Step ('ERROR: claude mcp add failed: ' + (Hide-Token $out $token).Trim())
        exit 5
    }
    $added = $true
    Write-Step ("added MCP '" + $Name + "' (user scope)")
}

# The ZTask server checks the token when it starts: a wrong token or no network shows as not Connected.
$status = Get-McpStatus $claude
Write-Step ("MCP '" + $Name + "': " + $status)
if ($status -ne 'connected') {
    if ($added) {
        $null = & $claude mcp remove $Name -s user 2>&1
        Write-Step ("removed the '" + $Name + "' entry just added, so no broken server stays configured")
    }
    Write-Step ('Not Connected: check the token (' + $TokenPage + '), VPN / network to ztask.zingplay.com, then run again.')
    exit 6
}

if ($Codex) { Set-CodexServer $uv $token }
Write-Step 'OK. Open a new Claude Code session so the ztask tools load.'
exit 0
# #endregion
