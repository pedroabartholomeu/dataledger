param(
    [int]$Port = 8000
)

$ErrorActionPreference = "SilentlyContinue"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$PidFile = Join-Path $RepoRoot ".dpo_hub.pid"
$AppUrl = "http://127.0.0.1:$Port"

try {
    Invoke-WebRequest -Uri "$AppUrl/api/v1/system/shutdown" -Method POST -UseBasicParsing -TimeoutSec 2 | Out-Null
    Write-Host "Solicitud de apagado enviada a $AppUrl."
} catch {
    # Fallback al archivo PID si el servidor no responde HTTP
}

if (Test-Path $PidFile) {
    $PidRaw = (Get-Content -Path $PidFile -Raw).Trim()
    if ($PidRaw -match '^\d+$') {
        $Proc = Get-Process -Id ([int]$PidRaw) -ErrorAction SilentlyContinue
        if ($Proc) {
            Start-Sleep -Milliseconds 500
            if (-not $Proc.HasExited) {
                Stop-Process -Id $Proc.Id -Force -ErrorAction SilentlyContinue
                Write-Host "Proceso uvicorn detenido (PID $PidRaw)."
            }
        }
    }
    Remove-Item -Path $PidFile -Force -ErrorAction SilentlyContinue
}

Write-Host "DPO Ops Hub detenido."
