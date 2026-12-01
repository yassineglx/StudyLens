$ErrorActionPreference = "Stop"

$RootDir = if ($PSScriptRoot) { $PSScriptRoot } else { (Get-Location).Path }
Set-Location $RootDir

if (Test-Path ".env") {
    Get-Content ".env" | ForEach-Object {
        $line = $_.Trim()
        if ($line -and -not $line.StartsWith("#") -and $line.Contains("=")) {
            $parts = $line -split "=", 2
            $key = $parts[0].Trim()
            $val = $parts[1].Trim().Trim('"').Trim("'")
            [System.Environment]::SetEnvironmentVariable($key, $val, "Process")
        }
    }
}

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Error "[StudyLens] Error: 'uv' is required but was not found on PATH."
    Write-Host 'Install uv: powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"'
    exit 1
}

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "[StudyLens] Provisioning Python 3.12 virtual environment via uv..."
    uv sync --python 3.12
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

if (-not (Test-Path "frontend\dist\index.html")) {
    if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
        Write-Error "[StudyLens] Error: 'npm' (Node.js) is required to build frontend/dist."
        exit 1
    }
    Write-Host "[StudyLens] Building React frontend bundle..."
    Push-Location frontend
    try {
        if (-not (Test-Path "node_modules")) {
            npm ci
            if ($LASTEXITCODE -ne 0) { npm install }
        }
        npm run build
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    } finally {
        Pop-Location
    }
}

if (-not (Get-Command tesseract -ErrorAction SilentlyContinue)) {
    Write-Warning "[StudyLens] Warning: 'tesseract' binary not found on PATH. Scanned-PDF OCR fallback will be skipped."
}

Write-Host "[StudyLens] Ensuring sample PDFs and YOLOv8m-DocLayNet weights are ready..."
uv run python -m ml.download_weights
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

uv run python -m ml.build_sample_pdfs
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$ServerHost = if ($env:HOST) { $env:HOST } else { "127.0.0.1" }
$ServerPort = if ($env:PORT) { $env:PORT } else { "8000" }

Write-Host "[StudyLens] Starting server at http://${ServerHost}:${ServerPort}"
uv run uvicorn backend.app.main:app --host $ServerHost --port $ServerPort