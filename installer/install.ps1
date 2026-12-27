# NonnaHub installer for Windows (Docker Desktop). Launched by INSTALL.bat.
# Mirrors INSTALL.sh; written for Windows PowerShell 5.1 (no PowerShell 7 syntax).
#
#   INSTALL.bat             first install, or re-configure + restart
#   INSTALL.bat step NAME   do or redo one setup step (basics, access, features, services, proxy,
#                           account, family)
#   INSTALL.bat password [NAME]  a new password for someone who is locked out (no NAME: list the accounts)
#   INSTALL.bat status | update | links | logs [svc] | stop
#
# The setup itself is Python (installer\wizard.py and steps.py, as on Linux). On first use this
# script downloads python.org's official "embeddable" Python into installer\.python (about
# 12 MB, checked against the hash below; nothing is installed in Windows, no admin rights).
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

# ------------------------------------------------------------------ Python
# Bump together: the version and the SHA-256 of each zip, as python.org publishes them.
$PyVersion = "3.14.10"
$PyHashes = @{
    "amd64" = "90905e64a840557d8c1bc4f5b74db3d7ee85e3ffb217611cac1c7813acea4159"
    "arm64" = "bbe116bb1248820359cbf25127ac5c7794ea161869d83686cfbc9a45203ff836"
}
$PyDir = Join-Path $PSScriptRoot ".python"

function Get-PortablePython {
    $exe = Join-Path $PyDir "python.exe"
    $stamp = Join-Path $PyDir "nonnahub-version.txt"
    if ((Test-Path $exe) -and (Test-Path $stamp) -and ((Get-Content $stamp -Raw).Trim() -eq $PyVersion)) { return $exe }
    $arch = $env:PROCESSOR_ARCHITEW6432  # set when a 32-bit PowerShell runs on 64-bit Windows
    if (-not $arch) { $arch = $env:PROCESSOR_ARCHITECTURE }
    $arch = "$arch".ToLower()
    if (-not $PyHashes.ContainsKey($arch)) { return $null }
    $name = "python-$PyVersion-embed-$arch.zip"
    $zip = Join-Path $PSScriptRoot "$name.download"
    Write-Bold "Downloading Python $PyVersion for the installer (about 12 MB, once; nothing is installed in Windows)"
    $oldProgress = $ProgressPreference
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
        $ProgressPreference = "SilentlyContinue"  # the progress bar makes downloads very slow in PS 5.1
        Invoke-WebRequest -Uri "https://www.python.org/ftp/python/$PyVersion/$name" -OutFile $zip -UseBasicParsing
        $hash = (Get-FileHash -Algorithm SHA256 -Path $zip).Hash.ToLower()
        if ($hash -ne $PyHashes[$arch]) {
            Write-Warn "The downloaded Python does not match its expected checksum: not used."
            return $null
        }
        if (Test-Path $PyDir) { Remove-Item $PyDir -Recurse -Force }
        Expand-Archive -Path $zip -DestinationPath $PyDir -Force
        Set-Content -Path $stamp -Value $PyVersion -Encoding ASCII
        Write-Ok "Python $PyVersion ready in installer\.python"
        return $exe
    } catch {
        Write-Warn "Could not download Python ($($_.Exception.Message))."
        return $null
    } finally {
        $ProgressPreference = $oldProgress
        if (Test-Path $zip) { Remove-Item $zip -Force }
    }
}

function Get-SystemPython {
    foreach ($c in @("python", "py")) {
        $cmd = Get-Command $c -ErrorAction SilentlyContinue
        # Skip the Microsoft Store stub (WindowsApps\python.exe), which only opens the Store.
        if ($cmd -and $cmd.Source -notlike "*WindowsApps*") {
            & $cmd.Source -c "import sys; sys.exit(sys.version_info < (3, 9))" 2>$null
            if ($LASTEXITCODE -eq 0) { return $cmd.Source }
        }
    }
    return $null
}

# The portable Python, else an installed Python 3.9+, else $null (then the questions run in a
# container and a few steps are done by hand, as before).
$script:Py = $null
$script:PyChecked = $false
function Get-Python {
    if (-not $script:PyChecked) {
        $script:Py = Get-PortablePython
        if (-not $script:Py) { $script:Py = Get-SystemPython }
        $script:PyChecked = $true
    }
    return $script:Py
}

# Runs installer\wizard.py; stops the script if it fails (use Invoke-Step for checks and steps).
function Invoke-Wizard {
    $env:NONNA_HOST_OS = "windows"
    $py = Get-Python
    if ($py) {
        & $py -X utf8 (Join-Path $Root "installer\wizard.py") @args
    } else {
        docker run --rm -it -e NONNA_HOST_OS=windows -e NONNA_IN_CONTAINER=1 `
            -v "${Root}:/repo" -w /repo python:3.12-alpine python -I installer/wizard.py @args
    }
    if ($LASTEXITCODE -ne 0) { Stop-WithError "Setup wizard failed." }
}

# Steps, status and install: a step that is not done is not an error of this script.
function Invoke-Step {
    $env:NONNA_HOST_OS = "windows"
    & (Get-Python) -X utf8 (Join-Path $Root "installer\wizard.py") @args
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
    Test-Url "Admin dashboard" "http://127.0.0.1:$(Get-EnvValue 'HUB_PORT')/admin/" 60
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
# old copy, and "up -d" doesn't recreate an unchanged container; admin
# reads its code at start-up. So recreate both.
function Update-RepoChanges {
    Write-Bold "Applying the new NonnaHub files (tablet page, dashboard, Caddy config)"
    Invoke-Compose up -d --force-recreate --no-deps hub admin | Out-Null
    # The edge Caddyfile was regenerated (wizard upgrade-env): give it to whichever Caddy serves it.
    if (",$(Get-EnvValue 'COMPOSE_PROFILES')," -like "*,edge,*") {
        Invoke-Compose up -d --force-recreate --no-deps edge | Out-Null
    } elseif ((Get-EnvValue "PROXY_MODE") -eq "host") {
        Write-Warn "If docker\caddy\generated\edge.Caddyfile changed, copy it to your proxy again and reload it."
    }
}

# The first administrator, asked only when there is none. Without Python, the admin container asks.
function Add-Administrator {
    if (Get-Python) { Invoke-Step step account } else { docker exec -it nonna-admin python /app/people.py setup }
}

function Install-NonnaHub {
    Test-Prereqs
    Write-Host ""
    # With Python, the whole installation runs as steps (installer\steps.py), as on Linux.
    if (Get-Python) { Invoke-Step install; return }
    Write-Warn "No Python available: some steps will ask you to do things by hand."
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
    Add-Administrator
    Write-Bold "`nDone. Next: set up the tablet (docs\*\02-*) and the family (docs\*\03-*)."
}

if ($Command -ne "install" -and -not (Test-Path $EnvFile)) { Stop-WithError "Not configured yet. Run INSTALL.bat first." }

switch ($Command) {
    "install"    { Install-NonnaHub }
    "step"       {
        if (-not (Get-Python)) { Stop-WithError "Steps need Python, which could not be downloaded. Check the internet connection and retry." }
        Invoke-Step step @Rest
    }
    "password"   {
        if (-not (Get-Python)) { Stop-WithError "This needs Python, which could not be downloaded. Check the internet connection and retry." }
        Invoke-Step password @Rest
    }
    "caddy"      { if (Get-Python) { Invoke-Step step proxy } else { Write-Warn "Copy docker\caddy\generated\edge.Caddyfile to your proxy and reload it." } }
    "status"     { Invoke-Compose ps; if (Get-Python) { Invoke-Step status } else { Test-Health } }
    "update"     {
        Test-Prereqs; Invoke-Wizard upgrade-env
        if (Get-Python) {
            Invoke-Step step services
            Update-RepoChanges
        } else {
            Start-Stack; Update-RepoChanges; Test-Health
        }
        Add-Administrator
    }
    "links"      { Invoke-Wizard summary }
    "logs"       { Invoke-Compose logs -f --tail 100 @Rest }
    "stop"       { Invoke-Compose down }
    default      { Get-Content $PSCommandPath | Select-Object -Skip 1 -First 9; exit 2 }
}
