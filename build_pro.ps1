Write-Host "═══════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "  N.E.O.N. v3.5 SENTIENT FORGE ACTIVATED" -ForegroundColor Cyan
Write-Host "═══════════════════════════════════════════════" -ForegroundColor Cyan

# Phase 0: System Purge (Prevent Access Denied)
Write-Host "[Purge] Clearing sentient locks..." -ForegroundColor Yellow
taskkill /F /IM NeonAI.exe /T 2>$null
# Ignore errors if not running

# 1. Clean previous builds
Write-Host "[Clean] Preparing workspace..." -ForegroundColor Gray
if (Test-Path "dist") { Remove-Item -Recurse -Force "dist" }
if (Test-Path "build") { Remove-Item -Recurse -Force "build" }

# 2. Repair Dependencies
Write-Host "Verifying Neural dependencies..." -ForegroundColor Gray
python -m pip install pyinstaller pyautogui mss opencv-python pytesseract customtkinter pyperclip vosk --quiet

# 3. Compile Master Binary
Write-Host "BUILDING MASTER BINARY (NeonAI.exe)... This may take 3-5 minutes." -ForegroundColor Yellow
python -m PyInstaller --noconfirm neon.spec

# 4. Final Verification
if (Test-Path "dist/NeonAI.exe") {
    Write-Host "MASTER BINARY CREATED SUCCESSFULLY: dist/NeonAI.exe" -ForegroundColor Green
    
    # Bundle with README
    Write-Host "Packaging for distribution..." -ForegroundColor Gray
    if (Test-Path "README_FOR_FRIENDS.txt") {
        Copy-Item "README_FOR_FRIENDS.txt" "dist/"
    }
    
    Write-Host "N.E.O.N. v3.5 IS READY FOR YOUR FRIEND!" -ForegroundColor Cyan
} else {
    Write-Host "BUILD FAILED. Check logs above." -ForegroundColor Red
    exit 1
}
