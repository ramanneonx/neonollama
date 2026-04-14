@echo off
echo ═══════════════════════════════════════════════════════════
echo   N.E.O.N — Build Script
echo   Packaging into Neon.exe...
echo ═══════════════════════════════════════════════════════════
echo.

cd /d "%~dp0"

echo [1/3] Installing all requirements (including pywebview)...
pip install -r requirements.txt
echo [1.2/3] Checking PyInstaller...
pip show pyinstaller >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo Installing PyInstaller...
    pip install pyinstaller
)

echo [1.5/3] Killing any running Neon.exe (to avoid Access Denied error)...
taskkill /F /IM Neon.exe /T >nul 2>&1
timeout /t 2 /nobreak >nul
echo [1.5/3] Removing old dist\Neon.exe if it exists...
if exist "dist\Neon.exe" (
    del /F /Q "dist\Neon.exe" >nul 2>&1
    if exist "dist\Neon.exe" (
        echo   WARNING: Could not delete dist\Neon.exe — close it and retry.
        pause
        exit /b 1
    )
)

echo [2/3] Building Neon.exe...
pyinstaller neon.spec --clean --noconfirm

    echo [3/3] Checking for NSIS to build installer...
    
    set "MAKENSIS=%ProgramFiles(x86)%\NSIS\makensis.exe"
    if not exist "%MAKENSIS%" set "MAKENSIS=%ProgramFiles%\NSIS\makensis.exe"
    
    if exist "%MAKENSIS%" (
        echo   Compiling Installer...
        "%MAKENSIS%" neon_installer.nsi
        if %ERRORLEVEL% equ 0 (
            echo.
            echo ═══════════════════════════════════════════════════════════
            echo   ✅ FULL BUILD SUCCESSFUL
            echo   Executable: dist\Neon.exe
            echo   Installer:  NeonSetup_v2.exe
            echo.
            echo   Copy NeonSetup_v2.exe to your friend's PC!
            echo ═══════════════════════════════════════════════════════════
        ) else (
            echo   ❌ NSIS Compilation Failed. Check neon_installer.nsi for errors.
        )
    ) else (
        echo.
        echo ═══════════════════════════════════════════════════════════
        echo   ✅ EXE BUILD SUCCESSFUL (dist\Neon.exe)
        echo   ⚠️  NSIS NOT FOUND. To create a Setup file:
        echo   1. Install NSIS from https://nsis.sourceforge.io/
        echo   2. Rerun this script.
        echo ═══════════════════════════════════════════════════════════
    )
) else (
    echo.
    echo   ❌ EXE BUILD FAILED — Check errors above
)

echo.
