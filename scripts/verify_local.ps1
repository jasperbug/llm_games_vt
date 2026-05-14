$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$pythonExe = Join-Path $projectRoot ".venv\Scripts\python.exe"
$entrypoint = Join-Path $projectRoot "scripts\verify_stack.py"

if (-not (Test-Path $pythonExe)) {
    throw "Virtual environment not found at $pythonExe"
}

& $pythonExe $entrypoint --json-attempts 3
