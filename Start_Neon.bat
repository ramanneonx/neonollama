@echo off
echo.
echo  ███╗   ██╗███████╗ ██████╗ ███╗   ██╗
echo  ████╗  ██║██╔════╝██╔═══██╗████╗  ██║
echo  ██╔██╗ ██║█████╗  ██║   ██║██╔██╗ ██║
echo  ██║╚██╗██║██╔══╝  ██║   ██║██║╚██╗██║
echo  ██║ ╚████║███████╗╚██████╔╝██║ ╚████║
echo  ╚═╝  ╚═══╝╚══════╝ ╚═════╝ ╚═╝  ╚═══╝
echo  Neural Electronic Organic Network v3.0
echo  ----------------------------------------
echo.

:: ── Set project directory ─────────────────────────────────────────────────────
cd /d "%~dp0"

:: ── Find Python ───────────────────────────────────────────────────────────────
set PYTHON=
if exist ".venv\Scripts\python.exe" (
    set PYTHON=".venv\Scripts\python.exe"
    echo [+] Using virtual environment
) else if exist "venv\Scripts\python.exe" (
    set PYTHON="venv\Scripts\python.exe"
    echo [+] Using venv
) else (
    for /f "delims=" %%i in ('where python 2^>nul') do (
        if not defined PYTHON set PYTHON="%%i"
    )
    echo [+] Using system Python: %PYTHON%
)

if not defined PYTHON (
    echo [!] Python not found. Install Python 3.10+ first.
    pause
    exit /b 1
)

:: ── Parse arguments ───────────────────────────────────────────────────────────
set MODE_ARG=
if "%1"=="--web"    set MODE_ARG=--mode web
if "%1"=="--cli"    set MODE_ARG=--mode cli
if "%1"=="--native" set MODE_ARG=--mode native

:: ── Launch ────────────────────────────────────────────────────────────────────
echo [*] Starting N.E.O.N...
%PYTHON% main.py %MODE_ARG% %2 %3 %4

if errorlevel 1 (
    echo.
    echo [!] N.E.O.N exited with an error.
    pause
)
