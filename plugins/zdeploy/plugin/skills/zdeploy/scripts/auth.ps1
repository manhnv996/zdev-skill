# Browser-based auth flow for zdeploy-easy skill (Windows / PowerShell port of auth.sh).
# Force UTF-8 so Vietnamese strings in HTTP response + console output render correctly.
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
#
# Idempotent: if %USERPROFILE%\.config\zdeploy-easy.env already exists, exits 0.
# Otherwise: picks a free loopback port, opens portal /cli-setup with callback,
# listens via System.Net.HttpListener, exchanges one-time token for real creds,
# writes them to %USERPROFILE%\.config\zdeploy-easy.env.

$ErrorActionPreference = 'Stop'

$ConfigDir  = Join-Path $env:USERPROFILE '.config'
$ConfigFile = Join-Path $ConfigDir 'zdeploy-easy.env'
$PortalUrl  = if ($env:ZDEPLOY_EASY_PORTAL) { $env:ZDEPLOY_EASY_PORTAL } else { 'https://deploy.zingplay.com' }

if (Test-Path $ConfigFile) { exit 0 }

if (-not (Test-Path $ConfigDir)) { New-Item -ItemType Directory -Path $ConfigDir | Out-Null }

# Pick a free port in the reserved loopback range.
$Port = $null
foreach ($p in 51100,51101,51102,51103,51104) {
    $inUse = $false
    try {
        $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $p)
        $listener.Start()
        $listener.Stop()
    } catch { $inUse = $true }
    if (-not $inUse) { $Port = $p; break }
}
if (-not $Port) {
    Write-Error 'All callback ports 51100-51104 are in use. Close other skill sessions and retry.'
    exit 1
}

$State = [guid]::NewGuid().ToString('N')
$Url   = "$PortalUrl/cli-setup?callback=http://localhost:$Port&state=$State"

# HttpListener replaces `nc -l` from the bash version.
$http = [System.Net.HttpListener]::new()
$http.Prefixes.Add("http://localhost:$Port/")
$http.Start()

# Best-effort browser open. Fall back to printing URL.
try { Start-Process $Url | Out-Null } catch {
    Write-Host 'Open this URL in your browser to continue:'
    Write-Host "    $Url"
}

# Wait up to 5 minutes for browser callback.
$ctxTask = $http.GetContextAsync()
if (-not $ctxTask.Wait(300000)) {
    $http.Stop()
    Write-Error "Auth timeout - browser didn't send callback within 5 minutes. Re-run and complete SSO."
    exit 1
}
$ctx = $ctxTask.Result

$query     = $ctx.Request.Url.Query  # e.g. "?state=xxx&token=yyy"
$RecvState = $null
$OneTime   = $null
if ($query -match 'state=([^&]+)') { $RecvState = $Matches[1] }
if ($query -match 'token=([^&]+)') { $OneTime   = $Matches[1] }

# Serve the shared branded success page (fox logo inlined, self-contained so it
# works on a loopback listener). Fall back to a one-liner if the file is missing.
$successPage = Join-Path $PSScriptRoot 'login-success.html'
if (Test-Path $successPage) {
  $body = [System.IO.File]::ReadAllText($successPage, [System.Text.Encoding]::UTF8)
} else {
  # ASCII-only fallback: this file may be read as a non-UTF-8 codepage on Windows,
  # and non-ASCII bytes here break the PowerShell parser (real bug, 2026-07-17).
  # The branded Vietnamese page lives in login-success.html and is read as bytes.
  $body = '<!doctype html><meta charset="utf-8"><title>OK</title><h1>Logged in - you can close this tab.</h1>'
}
$bytes = [System.Text.Encoding]::UTF8.GetBytes($body)
$ctx.Response.ContentType     = 'text/html; charset=utf-8'
$ctx.Response.ContentLength64 = $bytes.Length
$ctx.Response.OutputStream.Write($bytes, 0, $bytes.Length)
$ctx.Response.OutputStream.Close()
$http.Stop()

if (-not $OneTime -or -not $RecvState) {
    Write-Error 'Auth callback malformed - missing token or state.'
    exit 1
}
if ($RecvState -ne $State) {
    Write-Error 'State mismatch - possible CSRF attempt. Aborting.'
    exit 1
}

# Exchange one-time token for real credentials.
try {
    $creds = Invoke-RestMethod -Uri "$PortalUrl/api/cli/exchange?token=$OneTime" -Method Get
} catch {
    Write-Error "Token exchange failed (server may be down or token expired). $_"
    exit 1
}

if (-not $creds.apiKey -or -not $creds.server) {
    Write-Error "Server returned invalid creds response: $($creds | ConvertTo-Json -Compress)"
    exit 1
}

@"
# zdeploy-easy credentials - keep secret, do not commit
ZDEPLOY_API_KEY=$($creds.apiKey)
ZDEPLOY_DOKPLOY_SERVER=$($creds.server)
ZDEPLOY_PORTAL=$PortalUrl
"@ | Set-Content -Path $ConfigFile -Encoding UTF8

# Restrict ACL to current user (Windows equivalent of chmod 600).
try {
    $acl = Get-Acl $ConfigFile
    $acl.SetAccessRuleProtection($true, $false)
    $rule = New-Object System.Security.AccessControl.FileSystemAccessRule(
        $env:USERNAME, 'FullControl', 'Allow')
    $acl.SetAccessRule($rule)
    Set-Acl -Path $ConfigFile -AclObject $acl
} catch {
    Write-Warning "Could not tighten ACL on $ConfigFile - file is still saved."
}

Write-Host "Auth OK - credentials saved to $ConfigFile"
