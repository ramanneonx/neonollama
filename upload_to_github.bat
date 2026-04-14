@echo off
setlocal
set REPO_NAME=neonollama
set GITHUB_USER=ramanneon

:: Get current directory name as fallback
for %%I in (.) do set CURRENT_DIR=%%~nxI

echo ========================================================
echo   NeonOllama GitHub Upload Script
echo ========================================================

:: Check for Git
where git >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Git is not installed or not in PATH.
    echo Please install Git from https://git-scm.com/
    pause
    exit /b
)

:: Ensure we are in a Git repo
if not exist .git (
    echo [INFO] Initializing new Git repository...
    git init
    git branch -M main
)

echo [1/3] Staging files...
:: This uses the updated .gitignore we just configured
git add .

echo [2/3] Committing changes...
git commit -m "Complete upload of %REPO_NAME% project"

echo [3/3] Configuring remote...
:: We check if origin already exists
git remote get-url origin >nul 2>nul
if %ERRORLEVEL% equ 0 (
    echo [INFO] Updating existing origin to https://github.com/%GITHUB_USER%/%REPO_NAME%.git
    git remote set-url origin https://github.com/%GITHUB_USER%/%REPO_NAME%.git
) else (
    echo [INFO] Adding new origin: https://github.com/%GITHUB_USER%/%REPO_NAME%.git
    git remote add origin https://github.com/%GITHUB_USER%/%REPO_NAME%.git
)

echo.
echo --------------------------------------------------------
echo ACTION REQUIRED:
echo 1. Go to https://github.com/new
echo 2. Create a public repository named: %REPO_NAME%
echo 3. Make sure you are logged in to Git on this machine.
echo --------------------------------------------------------
echo.

set /p choice="Push to GitHub now? (y/n): "
if /i "%choice%"=="y" (
    echo [INFO] Attempting push to main branch...
    git push -u origin main
    if %ERRORLEVEL% neq 0 (
        echo.
        echo [ERROR] Push failed. 
        echo Possible reasons:
        echo - Repository '%REPO_NAME%' does not exist on GitHub yet.
        echo - You are not authenticated (run 'git config --global user.name' etc).
        echo - The main branch is protected.
    ) else (
        echo [SUCCESS] Project uploaded to https://github.com/%GITHUB_USER%/%REPO_NAME%
    )
) else (
    echo [INFO] Push skipped. You can run this script again anytime.
)

echo.
echo Script finished.
pause
endlocal
