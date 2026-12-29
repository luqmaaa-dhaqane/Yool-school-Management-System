@echo off
title SIS Server
cd /d "%~dp0"

docker info >nul 2>&1
if not errorlevel 1 goto up
echo Starting Docker Desktop...
start "" "%ProgramFiles%\Docker\Docker\Docker Desktop.exe"
set /a tries=0
:waitdocker
timeout /t 5 /nobreak >nul
docker info >nul 2>&1
if not errorlevel 1 goto up
set /a tries+=1
if %tries% lss 36 goto waitdocker
echo Docker did not start. Open Docker Desktop, then run this again.
goto end

:up
echo Starting the SIS...
docker compose -f docker-compose.postgres.yml up -d
if errorlevel 1 goto failed
set /a tries=0
:waitweb
curl -s -o nul http://localhost:8000/admin/login/
if not errorlevel 1 goto ready
set /a tries+=1
if %tries% geq 30 goto failed
timeout /t 2 /nobreak >nul
goto waitweb

:ready
start "" http://localhost:8000/admin/
echo.
echo SIS is running.
echo On this computer:  http://localhost:8000/admin/
echo On your phone:     http://192.168.1.223:8000/admin/
echo You can close this window. The SIS keeps running.
goto end

:failed
echo.
echo The SIS did not start. Take a screenshot of this window.

:end
pause
