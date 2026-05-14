$ProjectRoot = Split-Path -Parent $PSScriptRoot
$OllamaDir = Join-Path $ProjectRoot "tools\ollama"
$OllamaZip = Join-Path $OllamaDir "ollama-windows-amd64.zip"
$OllamaBin = Join-Path $OllamaDir "bin"
$OllamaExe = Join-Path $OllamaBin "ollama.exe"
$DownloadUrl = "https://github.com/ollama/ollama/releases/latest/download/ollama-windows-amd64.zip"

New-Item -ItemType Directory -Force -Path $OllamaDir, $OllamaBin | Out-Null

if (-not (Test-Path -LiteralPath $OllamaZip)) {
    Write-Host "Downloading Ollama standalone Windows package..."
    Invoke-WebRequest -Uri $DownloadUrl -OutFile $OllamaZip
} else {
    Write-Host "Ollama zip already exists at $OllamaZip"
}

if (-not (Test-Path -LiteralPath $OllamaExe)) {
    Write-Host "Extracting Ollama..."
    Expand-Archive -LiteralPath $OllamaZip -DestinationPath $OllamaBin -Force
} else {
    Write-Host "Ollama executable already exists at $OllamaExe"
}

& $OllamaExe --version
& (Join-Path $PSScriptRoot "pull_lightweight_model.ps1")
