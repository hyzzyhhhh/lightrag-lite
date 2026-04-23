@echo off
chcp 65001 >nul
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"
set "BACKEND_PORT=8000"
set "FRONTEND_PORT=5173"
set "BACKEND_HEALTH_URL=http://127.0.0.1:%BACKEND_PORT%/api/health"
set "FRONTEND_URL=http://127.0.0.1:%FRONTEND_PORT%/"

call :stop_backend
set "BACKEND_RESULT=%errorlevel%"

call :stop_frontend
set "FRONTEND_RESULT=%errorlevel%"

if "%BACKEND_RESULT%"=="0" echo [BACKEND] Stopped.
if "%BACKEND_RESULT%"=="2" echo [BACKEND] Not running, skip stop.
if "%BACKEND_RESULT%"=="3" echo [BACKEND] Port %BACKEND_PORT% is occupied by a non-LightRAG service, skip stop.
if "%BACKEND_RESULT%"=="1" echo [BACKEND] Failed to stop.

if "%FRONTEND_RESULT%"=="0" echo [FRONTEND] Stopped.
if "%FRONTEND_RESULT%"=="2" echo [FRONTEND] Not running, skip stop.
if "%FRONTEND_RESULT%"=="3" echo [FRONTEND] Port %FRONTEND_PORT% is occupied by a non-Vite service, skip stop.
if "%FRONTEND_RESULT%"=="1" echo [FRONTEND] Failed to stop.

if "%BACKEND_RESULT%"=="1" exit /b 1
if "%FRONTEND_RESULT%"=="1" exit /b 1
exit /b 0

:stop_backend
call :is_port_listening %BACKEND_PORT%
if errorlevel 1 exit /b 2

call :check_backend_health
if errorlevel 1 exit /b 3

call :kill_process_on_port %BACKEND_PORT% python
exit /b %errorlevel%

:stop_frontend
call :is_port_listening %FRONTEND_PORT%
if errorlevel 1 exit /b 2

call :check_frontend_ready
if errorlevel 1 exit /b 3

call :kill_process_on_port %FRONTEND_PORT% node
exit /b %errorlevel%

:is_port_listening
powershell -NoProfile -ExecutionPolicy Bypass -Command "if (Get-NetTCPConnection -LocalPort %~1 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1) { exit 0 } else { exit 1 }"
exit /b %errorlevel%

:check_backend_health
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $r = Invoke-WebRequest -Uri '%BACKEND_HEALTH_URL%' -UseBasicParsing -TimeoutSec 3; if ($r.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }"
exit /b %errorlevel%

:check_frontend_ready
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $r = Invoke-WebRequest -Uri '%FRONTEND_URL%' -UseBasicParsing -TimeoutSec 3; if ($r.StatusCode -ge 200 -and $r.StatusCode -lt 400) { exit 0 } else { exit 1 } } catch { exit 1 }"
exit /b %errorlevel%

:kill_process_on_port
powershell -NoProfile -ExecutionPolicy Bypass -Command "$conn = Get-NetTCPConnection -LocalPort %~1 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1; if (-not $conn) { exit 2 }; $proc = Get-Process -Id $conn.OwningProcess -ErrorAction SilentlyContinue; if (-not $proc) { exit 1 }; if ($proc.ProcessName -ne '%~2') { exit 3 }; Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue; Start-Sleep -Seconds 1; if (Get-NetTCPConnection -LocalPort %~1 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1) { exit 1 } else { exit 0 }"
exit /b %errorlevel%
