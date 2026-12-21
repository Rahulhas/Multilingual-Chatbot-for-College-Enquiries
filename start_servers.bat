@echo off
setlocal
title CampusAI Control Center
cd /d "%~dp0"

where node >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js is not installed or not in PATH.
    pause
    exit /b 1
)

node "%~dp0.campusai\start_servers.js" start
set START_CODE=%errorlevel%

if "%START_CODE%"=="1" (
    echo.
    echo [ERROR] Failed to start CampusAI services.
    pause
    exit /b 1
)

:menu
echo.
echo Choose an action:
echo   [S] Stop all CampusAI services
echo   [R] Restart all CampusAI services
echo   [O] Open Browser UI (http://127.0.0.1:5173)
echo   [X] Exit this window (keep services running in background)
echo.
choice /c SROX /n /m "Select [S/R/O/X]: "

if errorlevel 4 exit /b 0
if errorlevel 3 (
    node "%~dp0.campusai\start_servers.js" open
    goto menu
)
if errorlevel 2 (
    node "%~dp0.campusai\start_servers.js" restart
    goto menu
)
if errorlevel 1 (
    node "%~dp0.campusai\start_servers.js" stop
    echo.
    pause
    exit /b 0
)
