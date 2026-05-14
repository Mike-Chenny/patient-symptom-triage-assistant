$ProjectRoot = Split-Path -Parent $PSScriptRoot
$OllamaExe = Join-Path $ProjectRoot "tools\ollama\bin\ollama.exe"
$ModelDir = Join-Path $ProjectRoot "models\ollama"

if (-not (Test-Path -LiteralPath $OllamaExe)) {
    Write-Error "Ollama executable was not found at $OllamaExe"
    exit 1
}

New-Item -ItemType Directory -Force -Path $ModelDir | Out-Null
$env:OLLAMA_MODELS = $ModelDir

$listener = Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction SilentlyContinue
if (-not $listener) {
    $process = Start-Process -FilePath $OllamaExe -ArgumentList @("serve") -WindowStyle Hidden -PassThru
    Start-Sleep -Seconds 6
    Write-Host "Started local Ollama service. PID: $($process.Id)"
} else {
    Write-Host "Ollama is already listening on localhost:11434"
}

try {
    $response = Invoke-WebRequest -UseBasicParsing -Uri "http://localhost:11434/api/tags" -TimeoutSec 15
    Write-Host "Ollama status: HTTP $($response.StatusCode)"
    Write-Host "Model directory: $ModelDir"
} catch {
    Write-Warning "Ollama did not respond yet: $($_.Exception.Message)"
}
