$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $repoRoot

if (-not (Test-Path ".venv")) {
  py -m venv .venv
}

$python = Join-Path $repoRoot ".venv\Scripts\python.exe"
& $python -m pip install --upgrade pip | Out-Null
& $python -m pip install -r requirements.txt | Out-Null

if (-not (Test-Path ".env") -and (Test-Path ".env.example")) {
  Copy-Item ".env.example" ".env"
}

& $python scripts/check_config.py
& $python scripts/demo_trigger.py
