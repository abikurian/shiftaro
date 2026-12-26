# Starts Shiftaro in isolated local DEMO mode:
#   - PostgreSQL database: shiftaro_demo (never modifies shiftaro)
#   - Firebase Auth Emulator: 127.0.0.1:9099 (project: demo-shiftaro)
#   - FastAPI backend: http://127.0.0.1:8000
#   - Vite web dev server: http://localhost:5173
#
# Run from the project root:
#   .\scripts\start-demo.ps1

$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$EmulatorData = Join-Path $RepoRoot ".firebase-emulator-data"

New-Item -ItemType Directory -Force -Path $EmulatorData | Out-Null

Write-Host "Checking port 5173..."
$existingVite = Get-NetTCPConnection -State Listen -LocalPort 5173 -ErrorAction SilentlyContinue
if ($existingVite) {
    Write-Error "Port 5173 is already in use (PID $($existingVite.OwningProcess -join ', ')). Stop the existing Vite server before launching demo mode so it cannot silently serve real Firebase config."
    exit 1
}

Write-Host "Ensuring PostgreSQL container is running..."
Push-Location $RepoRoot
docker compose up -d
Pop-Location

Write-Host "Starting Firebase Auth Emulator (demo-shiftaro)..."
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "Set-Location '$RepoRoot'; firebase emulators:start --only auth --project demo-shiftaro --import=.firebase-emulator-data --export-on-exit=.firebase-emulator-data"
)

Write-Host "Starting FastAPI backend (shiftaro_demo + emulator)..."
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "Set-Location '$RepoRoot\backend'; `$env:POSTGRES_DB='shiftaro_demo'; `$env:FIREBASE_PROJECT_ID='demo-shiftaro'; `$env:FIREBASE_AUTH_EMULATOR_HOST='127.0.0.1:9099'; `$env:GOOGLE_APPLICATION_CREDENTIALS=''; .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000"
)

Write-Host "Starting Vite web dev server (emulator mode)..."
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "Set-Location '$RepoRoot\web'; `$env:VITE_USE_FIREBASE_EMULATOR='true'; `$env:VITE_FIREBASE_AUTH_EMULATOR_URL='http://127.0.0.1:9099'; `$env:VITE_FIREBASE_API_KEY='demo-api-key'; `$env:VITE_FIREBASE_AUTH_DOMAIN='demo-shiftaro.firebaseapp.com'; `$env:VITE_FIREBASE_PROJECT_ID='demo-shiftaro'; `$env:VITE_FIREBASE_APP_ID='demo-app-id'; npm run dev"
)

Write-Host ""
Write-Host "Demo services launched."
Write-Host "  Web app:      http://localhost:5173"
Write-Host "  FastAPI API:  http://127.0.0.1:8000"
Write-Host "  Emulator UI:  http://127.0.0.1:4000"
Write-Host "After the emulator is ready, run seeding once (safe to repeat):"
Write-Host "  Set-Location backend; `$env:POSTGRES_DB='shiftaro_demo'; `$env:FIREBASE_PROJECT_ID='demo-shiftaro'; `$env:FIREBASE_AUTH_EMULATOR_HOST='127.0.0.1:9099'; `$env:GOOGLE_APPLICATION_CREDENTIALS=''; .\.venv\Scripts\python.exe -m scripts.seed_demo_accounts"
