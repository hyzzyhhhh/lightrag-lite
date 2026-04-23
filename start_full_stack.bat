@echo off
chcp 65001 >nul
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"
set "ROOT_DIR=%~dp0"
if "%ROOT_DIR:~-1%"=="\" set "ROOT_DIR=%ROOT_DIR:~0,-1%"
set "BACKEND_HOST=127.0.0.1"
set "BACKEND_PORT=8000"
set "FRONTEND_PORT=5173"
set "BACKEND_HEALTH_URL=http://%BACKEND_HOST%:%BACKEND_PORT%/api/health"
set "FRONTEND_URL=http://127.0.0.1:%FRONTEND_PORT%/"
set "NODEJS_DIR=C:\Program Files\nodejs"
set "NODE_EXE=%NODEJS_DIR%\node.exe"
set "COREPACK_CMD=%NODEJS_DIR%\corepack.cmd"
set "WEB_CONSOLE_DIR=%ROOT_DIR%\web_console"

if not exist "%NODE_EXE%" (
  echo [ERROR] Node.js not found: %NODE_EXE%
  exit /b 1
)

if not exist "%COREPACK_CMD%" (
  echo [ERROR] corepack not found: %COREPACK_CMD%
  exit /b 1
)

where python >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python not found. Please activate the correct Python environment first.
  exit /b 1
)

set "PATH=%NODEJS_DIR%;%PATH%"

call :ensure_backend
if errorlevel 1 exit /b 1

call :ensure_frontend
if errorlevel 1 exit /b 1

echo [DONE] Frontend and backend check finished.
echo [BACKEND] %BACKEND_HEALTH_URL%
echo [FRONTEND] %FRONTEND_URL%
exit /b 0

:ensure_backend
call :is_port_listening %BACKEND_PORT%
if not errorlevel 1 (
  call :check_backend_health
  if not errorlevel 1 (
    echo [BACKEND] Already running, skip start.
    exit /b 0
  )
  echo [ERROR] Port %BACKEND_PORT% is in use, but %BACKEND_HEALTH_URL% failed health check.
  echo [ERROR] Please free port %BACKEND_PORT% and try again.
  exit /b 1
)

echo [BACKEND] Not running, starting now...
start "LightRAG Backend" powershell -NoExit -Command "Set-Location '%ROOT_DIR%'; python -m lightrag_web"
call :wait_backend_ready
if errorlevel 1 (
  echo [ERROR] Backend failed to start or did not pass health check.
  exit /b 1
)
echo [BACKEND] Started successfully.
exit /b 0

:ensure_frontend
if not exist "%WEB_CONSOLE_DIR%\package.json" (
  echo [ERROR] Frontend directory not found: %WEB_CONSOLE_DIR%
  exit /b 1
)

call :is_port_listening %FRONTEND_PORT%
if not errorlevel 1 (
  call :check_frontend_ready
  if not errorlevel 1 (
    echo [FRONTEND] Already running, skip start.
    exit /b 0
  )
  echo [ERROR] Port %FRONTEND_PORT% is in use, but %FRONTEND_URL% is not reachable.
  echo [ERROR] Please free port %FRONTEND_PORT% and try again.
  exit /b 1
)

echo [FRONTEND] Not running, installing dependencies...
pushd "%WEB_CONSOLE_DIR%"
call "%COREPACK_CMD%" pnpm install
if errorlevel 1 (
  popd
  echo [ERROR] Frontend dependency installation failed.
  exit /b 1
)
popd

echo [FRONTEND] Starting now...
start "LightRAG Frontend" powershell -NoExit -Command "Set-Location '%WEB_CONSOLE_DIR%'; $env:PATH='%NODEJS_DIR%;' + $env:PATH; & '%COREPACK_CMD%' pnpm dev"
call :wait_frontend_ready
if errorlevel 1 (
  echo [ERROR] Frontend failed to start or the page is unreachable.
  exit /b 1
)
echo [FRONTEND] Started successfully.
exit /b 0

:is_port_listening
powershell -NoProfile -ExecutionPolicy Bypass -Command "if (Get-NetTCPConnection -LocalPort %~1 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1) { exit 0 } else { exit 1 }"
exit /b %errorlevel%

:check_backend_health
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $r = Invoke-WebRequest -Uri '%BACKEND_HEALTH_URL%' -UseBasicParsing -TimeoutSec 3; if ($r.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }"
exit /b %errorlevel%

:check_frontend_ready
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $r = Invoke-WebRequest -Uri '%FRONTEND_URL%' -UseBasicParsing -TimeoutSec 3; if ($r.StatusCode -ge 200 -and $r.StatusCode -lt 400) { exit 0 } else { exit 1 } } catch { exit 1 }"
exit /b %errorlevel%

:wait_backend_ready
for /L %%I in (1,1,20) do (
  timeout /t 1 /nobreak >nul
  call :check_backend_health
  if not errorlevel 1 exit /b 0
)
exit /b 1

:wait_frontend_ready
for /L %%I in (1,1,30) do (
  timeout /t 1 /nobreak >nul
  call :check_frontend_ready
  if not errorlevel 1 exit /b 0
)
exit /b 1
