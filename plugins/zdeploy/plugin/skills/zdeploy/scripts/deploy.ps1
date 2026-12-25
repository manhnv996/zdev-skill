# Deploy the current working directory via the portal's /api/deploy/from-skill
# endpoint. Assumes auth.ps1 has already run (~/.config/zdeploy-easy.env exists).
#
# Writes one JSON event per line to stdout, stripped from the SSE "data: ..."
# framing so the caller can pipe directly into ConvertFrom-Json.

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

$ConfigFile = Join-Path $env:USERPROFILE '.config\zdeploy-easy.env'
if (-not (Test-Path $ConfigFile)) {
    Write-Output '{"type":"error","code":"NO_AUTH","stage":"upload","msg":"Run auth.ps1 first"}'
    exit 1
}

# Parse KEY=VALUE lines from the env file (skip comments / blanks).
$envVars = @{}
foreach ($line in Get-Content $ConfigFile) {
    if ($line -match '^\s*#' -or $line -match '^\s*$') { continue }
    if ($line -match '^\s*([^=]+?)\s*=\s*(.*)\s*$') {
        $envVars[$Matches[1]] = $Matches[2]
    }
}
$ApiKey = $envVars['ZDEPLOY_API_KEY']
$Portal = $envVars['ZDEPLOY_PORTAL']

if (-not $ApiKey -or -not $Portal) {
    Write-Output '{"type":"error","code":"NO_AUTH","stage":"upload","msg":"Invalid creds file"}'
    exit 1
}

# Hard guardrail: refuse if a Dockerfile is present.
if (Test-Path -LiteralPath 'Dockerfile' -PathType Leaf) {
    Write-Output '{"type":"error","code":"HAS_DOCKERFILE","stage":"detect","msg":"Project has Dockerfile - use zdeploy-tool skill instead"}'
    exit 1
}

# Folder already bound to a CLI-mode app -> redeploy that app, never fork a
# second project + autogen domain.
if (Test-Path -LiteralPath '.zdeploy.yml' -PathType Leaf) {
    Write-Output '{"type":"error","code":"APP_EXISTS","stage":"detect","msg":"Folder already bound to a CLI app (.zdeploy.yml) - redeploy it in CLI mode, not HTTP mode"}'
    exit 1
}

# Derive a Dokploy-compatible slug from the current folder name.
$RawName = Split-Path -Leaf (Get-Location).Path
$AppName = $RawName.ToLower()
$AppName = ($AppName -replace '[^a-z0-9]+','-').Trim('-')
if ($AppName.Length -gt 32) { $AppName = $AppName.Substring(0, 32) }
if (-not $AppName) { $AppName = 'skill-app' }

# Stage files into a temp dir to apply ignore patterns, then zip the staged dir.
# Compress-Archive lacks an exclude flag, so we have to filter beforehand.
$Stage = Join-Path $env:TEMP ("zdeploy-easy-stage-" + [guid]::NewGuid().ToString('N'))
$Zip   = Join-Path $env:TEMP ("zdeploy-easy-zip-" + [guid]::NewGuid().ToString('N') + '.zip')

# Mirror the bash exclude list. Directory names match anywhere in the path;
# file patterns match by leaf name.
$ExcludeDirs  = @('.git','node_modules','dist','build','.next','.nuxt','.venv',
                  '__pycache__','.vscode','.idea','.claude','coverage','target')
$ExcludeFiles = @('.env','.DS_Store','.zdeploy.yml')
$ExcludeGlobs = @('*.pyc','*.log','*.db','*.db-wal','*.db-shm','.env.*')

try {
    New-Item -ItemType Directory -Path $Stage | Out-Null
    $root = (Get-Location).Path

    Get-ChildItem -LiteralPath $root -Recurse -Force -File | ForEach-Object {
        $rel = $_.FullName.Substring($root.Length).TrimStart('\','/')
        $parts = $rel -split '[\\/]'

        # Skip if any path segment matches an excluded directory.
        foreach ($seg in $parts) {
            if ($ExcludeDirs -contains $seg) { return }
        }
        # Exact filename matches.
        if ($ExcludeFiles -contains $_.Name) { return }
        # Glob filename matches.
        foreach ($g in $ExcludeGlobs) {
            if ($_.Name -like $g) { return }
        }

        $dest = Join-Path $Stage $rel
        $destDir = Split-Path -Parent $dest
        if (-not (Test-Path $destDir)) { New-Item -ItemType Directory -Path $destDir -Force | Out-Null }
        Copy-Item -LiteralPath $_.FullName -Destination $dest -Force
    }

    # Compress-Archive needs at least one entry; if everything was filtered, fail loud.
    $staged = Get-ChildItem -LiteralPath $Stage -Recurse -Force -File
    if (-not $staged) {
        Write-Output '{"type":"error","code":"NO_FILES","stage":"upload","msg":"Nothing to zip after applying ignores"}'
        exit 1
    }

    Compress-Archive -Path (Join-Path $Stage '*') -DestinationPath $Zip -Force

    # Enforce server-side 50MB cap client-side.
    $size = (Get-Item $Zip).Length
    if ($size -gt (50 * 1024 * 1024)) {
        $mb = [int]($size / 1024 / 1024)
        Write-Output ('{"type":"error","code":"ZIP_TOO_LARGE","stage":"upload","msg":"Zip is ' + $mb + 'MB (max 50MB). Check .dockerignore - exclude node_modules, .git, dist, .next."}')
        exit 1
    }

    # Stream SSE response. Invoke-WebRequest can't stream easily; drop to HttpClient
    # via .NET so we can read the response line-by-line as it arrives.
    Add-Type -AssemblyName System.Net.Http

    $client = [System.Net.Http.HttpClient]::new()
    $client.Timeout = [System.Threading.Timeout]::InfiniteTimeSpan
    $client.DefaultRequestHeaders.Add('x-api-key', $ApiKey)

    $form = [System.Net.Http.MultipartFormDataContent]::new()
    $zipStream = [System.IO.File]::OpenRead($Zip)
    $zipContent = [System.Net.Http.StreamContent]::new($zipStream)
    $zipContent.Headers.ContentType = [System.Net.Http.Headers.MediaTypeHeaderValue]::new('application/zip')
    $form.Add($zipContent, 'zip', [System.IO.Path]::GetFileName($Zip))
    $form.Add([System.Net.Http.StringContent]::new($AppName), 'appName')

    $req = [System.Net.Http.HttpRequestMessage]::new('POST', "$Portal/api/deploy/from-skill")
    $req.Content = $form

    $resp = $client.SendAsync($req, [System.Net.Http.HttpCompletionOption]::ResponseHeadersRead).Result
    if (-not $resp.IsSuccessStatusCode) {
        $errBody = $resp.Content.ReadAsStringAsync().Result
        $escaped = ($errBody | ConvertTo-Json -Compress)
        Write-Output ('{"type":"warn","stage":"stream","msg":' + $escaped + '}')
        $zipStream.Dispose(); $client.Dispose()
        exit 1
    }

    $stream = $resp.Content.ReadAsStreamAsync().Result
    $reader = [System.IO.StreamReader]::new($stream)
    while (-not $reader.EndOfStream) {
        $line = $reader.ReadLine()
        if ($null -eq $line) { continue }
        if ($line.StartsWith('data: ')) {
            Write-Output $line.Substring(6)
        } elseif ($line.StartsWith(':') -or $line -eq '') {
            # heartbeat or framing whitespace - drop
        } else {
            $escaped = ($line | ConvertTo-Json -Compress)
            Write-Output ('{"type":"warn","stage":"stream","msg":' + $escaped + '}')
        }
    }
    $reader.Dispose(); $stream.Dispose(); $zipStream.Dispose(); $client.Dispose()
}
finally {
    if (Test-Path $Zip)   { Remove-Item -LiteralPath $Zip   -Force -ErrorAction SilentlyContinue }
    if (Test-Path $Stage) { Remove-Item -LiteralPath $Stage -Recurse -Force -ErrorAction SilentlyContinue }
}
