# NonnaHub installer for Windows (Docker Desktop). Launched by INSTALL.bat.
# Mirrors INSTALL.sh; written for Windows PowerShell 5.1 (no PowerShell 7 syntax).
#
#   INSTALL.bat             first install, or re-configure + restart
#   INSTALL.bat ha-token    paste the Home Assistant token
#   INSTALL.bat immich-key  paste the Immich API key
#   INSTALL.bat status | update | links | logs [svc] | stop
param([string]$Command = "install", [Parameter(ValueFromRemainingArguments = $true)][string[]]$Rest)

# Native tools (docker) write progress to stderr; "Stop" would turn that into exceptions in PS 5.1.
$ErrorActionPreference = "Continue"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$Root = Split-Path -Parent $PSScriptRoot
$DockerDir = Join-Path $Root "docker"
$EnvFile = Join-Path $DockerDir ".env"

function Write-Bold($m) { Write-Host $m -ForegroundColor White }
function Write-Ok($m) { Write-Host "  [OK] $m" -ForegroundColor Green }
function Write-Warn($m) { Write-Host "  [!]  $m" -ForegroundColor Yellow }
function Stop-WithError($m) { Write-Host "`n[X] $m" -ForegroundColor Red; exit 1 }

function Test-Prereqs {
    Write-Bold "Checking prerequisites / Verification des prerequis"
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
        Stop-WithError "Docker Desktop is not installed. Download it from https://www.docker.com/products/docker-desktop/ , start it once, then run INSTALL.bat again."
    }
    Write-Ok (docker --version)
    docker compose version *> $null
    if ($LASTEXITCODE -ne 0) { Stop-WithError "Docker Compose v2 is missing. Update Docker Desktop." }
    docker info *> $null
    if ($LASTEXITCODE -ne 0) { Stop-WithError "Docker Desktop is not running. Start it (whale icon in the taskbar), wait until it says 'running', then retry." }
    Write-Ok "Docker Desktop is running"
}

function Invoke-Wizard {
    $py = $null
    foreach ($c in @("python", "py")) {
        $cmd = Get-Command $c -ErrorAction SilentlyContinue
        # Skip the Microsoft Store stub (WindowsApps\python.exe), which only opens the Store.
        if ($cmd -and $cmd.Source -notlike "*WindowsApps*") { $py = $cmd.Source; break }
    }
    $env:NONNA_HOST_OS = "windows"
    if ($py) {
        & $py (Join-Path $Root "installer\wizard.py") @args
    } else {
        docker run --rm -it -e NONNA_HOST_OS=windows -e NONNA_IN_CONTAINER=1 `
            -v "${Root}:/repo" -w /repo python:3.12-alpine python -I installer/wizard.py @args
    }
    if ($LASTEXITCODE -ne 0) { Stop-WithError "Setup wizard failed." }
}

function Get-EnvValue($key) {
    if (-not (Test-Path $EnvFile)) { return "" }
    $line = Get-Content $EnvFile | Where-Object { $_ -match "^$key=" } | Select-Object -Last 1
    if ($line) { return $line.Substring($key.Length + 1) } else { return "" }
}

function Invoke-Compose {
    Push-Location $DockerDir
    try { docker compose @args } finally { Pop-Location }
}

function Test-Url($name, $url, $timeout) {
    $waited = 0
    Write-Host "  ... $name " -NoNewline
    while ($waited -lt $timeout) {
        try {
            Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 5 | Out-Null
            Write-Host ""; Write-Ok "$name ($url)"; return
        } catch {
            if ($_.Exception.Response) { Write-Host ""; Write-Ok "$name ($url)"; return }  # 4xx = up
        }
        Start-Sleep -Seconds 3; $waited += 3; Write-Host "." -NoNewline
    }
    Write-Host ""; Write-Warn "$name did not answer at $url after ${timeout}s. Check: INSTALL.bat logs"
}

function Test-Health {
    Write-Bold "Checking services / Verification des services"
    $profiles = ",$(Get-EnvValue 'COMPOSE_PROFILES'),"
    Test-Url "Tablet hub" "http://127.0.0.1:$(Get-EnvValue 'HUB_PORT')/config.json" 60
    Test-Url "Home Assistant" "http://127.0.0.1:$(Get-EnvValue 'HA_PORT')/" 180
    if ($profiles -like "*,photos,*") { Test-Url "Immich (photos)" "http://127.0.0.1:$(Get-EnvValue 'PHOTOS_PORT')/api/server/ping" 240 }
    if ($profiles -like "*,meet,*") { Test-Url "Jitsi (video)" "http://127.0.0.1:$(Get-EnvValue 'MEET_PORT')/" 120 }
}

function Start-Stack {
    Write-Bold "Downloading images (first time can take several minutes)"
    Invoke-Compose pull
    Write-Bold "Starting NonnaHub"
    $out = Invoke-Compose up -d --remove-orphans 2>&1 | Out-String
    Write-Host $out
    if ($LASTEXITCODE -ne 0) {
        if ($out -match "port is already allocated|address already in use|ports are not available") {
            Stop-WithError "A port is already used by another program. Edit the *_PORT values in docker\.env (or stop that program), then run INSTALL.bat again."
        }
        Stop-WithError "Docker could not start the stack (see above)."
    }
}

# After a git pull: the hub mounts its Caddyfile as a single file, which keeps pointing at the
# old copy, and "up -d" doesn't recreate an unchanged container. Home Assistant only reads its
# packages at start-up. So recreate the (stateless) hub and restart Home Assistant.
function Update-RepoChanges {
    Write-Bold "Applying the new NonnaHub files (hub page/API, Caddy config, Home Assistant package)"
    Invoke-Compose up -d --force-recreate --no-deps hub | Out-Null
    Invoke-Compose restart homeassistant | Out-Null
    # The edge Caddyfile was regenerated (wizard upgrade-env): give it to whichever Caddy serves it.
    if (",$(Get-EnvValue 'COMPOSE_PROFILES')," -like "*,edge,*") {
        Invoke-Compose up -d --force-recreate --no-deps edge | Out-Null
    } elseif ((Get-EnvValue "PROXY_MODE") -eq "host") {
        Write-Warn "If docker\caddy\generated\edge.Caddyfile changed, copy it to your proxy again and reload it."
    }
}

# Admin calls to Home Assistant (installer\ha_api.py runs inside its container, with HA's own
# aiohttp). The token is passed by name (-e HA_TOKEN), so it never shows on a command line.
function Invoke-HaApi {
    $token = Get-EnvValue "HA_TOKEN"
    if (-not $token) { return }
    $env:HA_TOKEN = $token
    Get-Content -Raw (Join-Path $Root "installer\ha_api.py") | docker exec -i -e HA_TOKEN nonna-homeassistant python3 - @args
    Remove-Item Env:HA_TOKEN
}

# Home Assistant's reverse-proxy setting (UI-only since HA 2026.8), done over its API: stored,
# checked through the care link, then confirmed. A no-op when it is already in place.
function Set-HaProxy {
    $careUrl = (Invoke-Wizard url care | Out-String).Trim()
    Invoke-HaApi reverse-proxy $careUrl
}

function Read-HaToken {
    Write-Bold "`nHome Assistant token"
    Write-Host "  The caregiver link answers '400: Bad Request' until this is done: the installer then allows it."
    Write-Host "  1. On this PC, open Home Assistant DIRECTLY: http://localhost:$(Get-EnvValue 'HA_PORT')"
    Write-Host "  2. Create the owner account."
    Write-Host "  3. Click your name (bottom-left) > Security > Long-lived access tokens > Create token."
    Write-Host "  4. Paste it here (or press Enter to do it later with: INSTALL.bat ha-token)."
    $token = Read-Host "  Token"
    if ($token) {
        Invoke-Wizard set HA_TOKEN $token
        Invoke-Compose up -d hub | Out-Null
        Write-Ok "Token saved, the tablet will now show the family note."
        Set-HaProxy
        Invoke-HaApi default-dashboard
    }
}

function Read-ImmichKey {
    Write-Bold "`nImmich API key (tablet slideshow)"
    $photosUrl = (Invoke-Wizard url photos | Out-String).Trim()
    Write-Host "  1. Open $photosUrl and create the Immich admin account."
    Write-Host "  2. Account settings > API Keys > New API Key (keep all permissions selected)."
    Write-Host "  3. Paste it here (or press Enter to do it later with: INSTALL.bat immich-key)."
    $key = Read-Host "  API key"
    if ($key) {
        Invoke-Wizard set IMMICH_API_KEY $key
        Write-Ok "Key saved."
        Set-TabletAlbum
    }
}

# Create (or find) the "Tablet" album and point the slideshow at it. Safe to re-run.
function Set-TabletAlbum {
    Invoke-Wizard immich-album
    Invoke-Compose up -d slideshow hub | Out-Null
}

function Install-NonnaHub {
    Test-Prereqs
    Write-Host ""
    Invoke-Wizard configure
    $go = Read-Host "Start NonnaHub now? / Demarrer maintenant ? [Y/n]"
    if ($go -match "^[nN]") { Write-Host "Run INSTALL.bat again when ready."; return }
    Start-Stack
    Test-Health
    Invoke-Wizard summary
    if ((Get-EnvValue "PROXY_MODE") -eq "host") {
        # The links above only work once the existing reverse proxy imports the generated file.
        Write-Bold "Do the Caddy step above now, then reload your Caddy."
        Read-Host "  Press Enter once Caddy is reloaded / Appuyez sur Entree une fois Caddy recharge" | Out-Null
    }
    if (-not (Get-EnvValue "HA_TOKEN")) { Read-HaToken }
    if ((",$(Get-EnvValue 'COMPOSE_PROFILES')," -like "*,photos,*") -and -not (Get-EnvValue "IMMICH_API_KEY")) { Read-ImmichKey }
    Write-Bold "`nDone. Next: set up the tablet (docs\*\02-*) and the family (docs\*\03-*)."
}

if ($Command -ne "install" -and -not (Test-Path $EnvFile)) { Stop-WithError "Not configured yet. Run INSTALL.bat first." }

switch ($Command) {
    "install"    { Install-NonnaHub }
    "ha-token"   { Read-HaToken }
    "immich-key" { Read-ImmichKey }
    "status"     { Invoke-Compose ps; Test-Health }
    "update"     {
        Test-Prereqs; Invoke-Wizard upgrade-env; Invoke-Wizard ha-bootstrap; Start-Stack; Update-RepoChanges; Test-Health
        Set-HaProxy
        Invoke-HaApi default-dashboard
        if (",$(Get-EnvValue 'COMPOSE_PROFILES')," -like "*,photos,*") { Set-TabletAlbum }
    }
    "links"      { Invoke-Wizard summary }
    "logs"       { Invoke-Compose logs -f --tail 100 @Rest }
    "stop"       { Invoke-Compose down }
    default      { Get-Content $PSCommandPath | Select-Object -Skip 1 -First 6; exit 2 }
}
