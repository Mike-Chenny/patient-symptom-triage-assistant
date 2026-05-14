$ProjectRoot = Split-Path -Parent $PSScriptRoot
$OllamaExe = Join-Path $ProjectRoot "tools\ollama\bin\ollama.exe"
$ModelDir = Join-Path $ProjectRoot "models\ollama"

if (-not (Test-Path -LiteralPath $OllamaExe)) {
    Write-Error "Ollama executable was not found at $OllamaExe"
    exit 1
}

New-Item -ItemType Directory -Force -Path $ModelDir | Out-Null
$env:OLLAMA_MODELS = $ModelDir

& (Join-Path $PSScriptRoot "start_ollama_project.ps1")
& $OllamaExe pull llama3.2:1b
& $OllamaExe list
