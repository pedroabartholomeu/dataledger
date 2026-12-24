param(
    [int]$Port = 8000,
    [switch]$BuildFrontend,
    [switch]$NoBrowser,
    [switch]$Background
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$UvicornExe = Join-Path $RepoRoot ".venv\Scripts\uvicorn.exe"
$PythonExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$FrontendDir = Join-Path $RepoRoot "frontend"
$DistIndex = Join-Path $FrontendDir "dist\index.html"
$PidFile = Join-Path $RepoRoot ".dpo_hub.pid"
$AppUrl = "http://127.0.0.1:$Port"

function Open-DesktopAppWindow {
    param([string]$Url)

    $EdgeCandidates = @(
        (Get-Command msedge.exe -ErrorAction SilentlyContinue | ForEach-Object { $_.Source }),
        "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
        "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe"
    )
    foreach ($Path in $EdgeCandidates) {
        if ($Path -and (Test-Path $Path)) {
            Start-Process -FilePath $Path -ArgumentList "--app=$Url" | Out-Null
            return "Microsoft Edge (modo app)"
        }
    }

    $ChromeCandidates = @(
        (Get-Command chrome.exe -ErrorAction SilentlyContinue | ForEach-Object { $_.Source }),
        "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
        "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe"
    )
    foreach ($Path in $ChromeCandidates) {
        if ($Path -and (Test-Path $Path)) {
            Start-Process -FilePath $Path -ArgumentList "--app=$Url" | Out-Null
            return "Google Chrome (modo app)"
        }
    }

    Start-Process $Url | Out-Null
    return "navegador predeterminado"
}

function Test-ServerHealthy {
    param([string]$Url)
    try {
        $Resp = Invoke-WebRequest -Uri "$Url/health" -UseBasicParsing -TimeoutSec 1
        return ($Resp.StatusCode -eq 200)
    } catch {
        return $false
    }
}

# Si ya está activo, abrir ventana directamente sin duplicar uvicorn
if (Test-ServerHealthy -Url $AppUrl) {
    if (-not $NoBrowser) {
        Open-DesktopAppWindow -Url $AppUrl | Out-Null
    }
    exit 0
}

if (-not (Test-Path $UvicornExe)) {
    Write-Error "No se encontró .venv\Scripts\uvicorn.exe. Ejecuta: python -m venv .venv; .\.venv\Scripts\pip.exe install -e `".[dev]`""
    exit 1
}

if ($BuildFrontend -or -not (Test-Path $DistIndex)) {
    $NpmCmd = Get-Command npm -ErrorAction SilentlyContinue
    if (-not $NpmCmd) {
        if (-not (Test-Path $DistIndex)) {
            Write-Error "Falta frontend\dist\index.html y npm no está disponible en PATH."
            exit 1
        }
    } else {
        Push-Location $FrontendDir
        try {
            & npm run build
            if ($LASTEXITCODE -ne 0) {
                throw "Fallo al compilar el frontend."
            }
        } finally {
            Pop-Location
        }
    }
}

$DemoDb = Join-Path $RepoRoot "data\workspaces\demo.db"
$SeedScript = Join-Path $RepoRoot "scripts\seed_demo_data.py"
if ((-not (Test-Path $DemoDb)) -and (Test-Path $PythonExe) -and (Test-Path $SeedScript)) {
    & $PythonExe $SeedScript
}

if ($Background) {
    $ServerProc = Start-Process `
        -FilePath $UvicornExe `
        -ArgumentList "backend.main:app", "--host", "127.0.0.1", "--port", "$Port" `
        -WorkingDirectory $RepoRoot `
        -WindowStyle Hidden `
        -PassThru
    Set-Content -Path $PidFile -Value $ServerProc.Id -Encoding ASCII

    $Ready = $false
    $Deadline = (Get-Date).AddSeconds(20)
    while ((Get-Date) -lt $Deadline) {
        if ($ServerProc.HasExited) {
            Remove-Item -Path $PidFile -Force -ErrorAction SilentlyContinue
            exit 1
        }
        if (Test-ServerHealthy -Url $AppUrl) {
            $Ready = $true
            break
        }
        Start-Sleep -Milliseconds 300
    }
    if (-not $Ready) {
        Stop-Process -Id $ServerProc.Id -Force -ErrorAction SilentlyContinue
        Remove-Item -Path $PidFile -Force -ErrorAction SilentlyContinue
        exit 1
    }
    if (-not $NoBrowser) {
        Open-DesktopAppWindow -Url $AppUrl | Out-Null
    }
    exit 0
}

Write-Host "Arrancando DPO Ops Hub en $AppUrl (solo loopback local)..."
$ServerProc = Start-Process `
    -FilePath $UvicornExe `
    -ArgumentList "backend.main:app", "--host", "127.0.0.1", "--port", "$Port" `
    -WorkingDirectory $RepoRoot `
    -NoNewWindow `
    -PassThru
Set-Content -Path $PidFile -Value $ServerProc.Id -Encoding ASCII

try {
    $Ready = $false
    $Deadline = (Get-Date).AddSeconds(20)
    while ((Get-Date) -lt $Deadline) {
        if ($ServerProc.HasExited) {
            throw "El servidor uvicorn terminó prematuramente con código $($ServerProc.ExitCode)."
        }
        if (Test-ServerHealthy -Url $AppUrl) {
            $Ready = $true
            break
        }
        Start-Sleep -Milliseconds 300
    }

    if (-not $Ready) {
        throw "Tiempo de espera agotado esperando $AppUrl/health."
    }

    if (-not $NoBrowser) {
        $OpenedWith = Open-DesktopAppWindow -Url $AppUrl
        Write-Host "Interfaz abierta en $OpenedWith."
    }

    Write-Host ""
    Write-Host "DPO Ops Hub activo en $AppUrl - Pulsa Ctrl+C para detener DPO Ops Hub."
    while (-not $ServerProc.HasExited) {
        Start-Sleep -Milliseconds 500
    }
} finally {
    if ($ServerProc -and -not $ServerProc.HasExited) {
        Write-Host ""
        Write-Host "Deteniendo DPO Ops Hub (PID $($ServerProc.Id))..."
        Stop-Process -Id $ServerProc.Id -Force -ErrorAction SilentlyContinue
        Write-Host "Servidor detenido limpiamente."
    }
    Remove-Item -Path $PidFile -Force -ErrorAction SilentlyContinue
}
