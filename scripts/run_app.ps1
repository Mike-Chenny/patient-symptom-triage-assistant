$ProjectRoot = Split-Path -Parent $PSScriptRoot
$StreamlitExe = Join-Path $ProjectRoot ".venv\Scripts\streamlit.exe"

if (-not (Test-Path -LiteralPath $StreamlitExe)) {
    Write-Error "Streamlit was not found in .venv. Run: python -m venv .venv; .\.venv\Scripts\Activate.ps1; pip install -r requirements.txt"
    exit 1
}

& (Join-Path $PSScriptRoot "start_ollama_project.ps1")
& $StreamlitExe run (Join-Path $ProjectRoot "app.py")
