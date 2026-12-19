@echo off
setlocal EnableExtensions DisableDelayedExpansion
title EduPath AI - Safe Launcher V6
chcp 65001 >nul

set "ROOT=%~dp0"
set "PY=%ROOT%.venv\Scripts\python.exe"
set "PROXY=%ROOT%06_Backend\edupath_launcher_v2.py"
set "PYTHONPATH=%ROOT%06_Backend;%ROOT%;%PYTHONPATH%"
set "PYTHONIOENCODING=utf-8"
set "PYTHONDONTWRITEBYTECODE=1"

set "BACKEND=http://127.0.0.1:8000"
set "FRONTEND=http://127.0.0.1:5501"
set "JUPYTER=http://127.0.0.1:8888"

cd /d "%ROOT%"

echo.
echo ==================================================
echo          EDUPATH AI - EAUT EDITION
echo          SAFE LAUNCHER V6
echo          RECOVERY STABLE
echo ==================================================
echo.

echo [1/6] Checking project files...

if not exist "%PY%" goto PYTHON_ERROR
if not exist "%PROXY%" goto FILE_ERROR
if not exist "%ROOT%06_Backend\main.py" goto FILE_ERROR
if not exist "%ROOT%07_Frontend\eaut.html" goto FILE_ERROR

where curl.exe >nul 2>&1
if errorlevel 1 goto FILE_ERROR

echo PASS - Project files

echo.
echo [2/6] Checking Python environment...

"%PY%" --version
if errorlevel 1 goto PYTHON_ERROR

"%PY%" -c "import fastapi, uvicorn, pydantic, numpy, pandas, sklearn, scipy, joblib, httpx, sqlite3, jupyterlab"
if errorlevel 1 goto PACKAGE_ERROR

echo PASS - Python and required packages

echo.
echo [3/6] Starting Backend...

call :CHECK_BACKEND
if not errorlevel 1 goto BACKEND_READY

call :PORT_FREE 8000
if errorlevel 1 goto PORT_ERROR

start "EduPath Backend" /D "%ROOT%" cmd /k ""%PY%" -u -m uvicorn 06_Backend.main:app --app-dir "%ROOT%" --host 127.0.0.1 --port 8000"

for /L %%N in (1,1,60) do (
    call :CHECK_BACKEND
    if not errorlevel 1 goto BACKEND_READY
    timeout /t 1 /nobreak >nul
)

goto SERVICE_ERROR

:BACKEND_READY
echo PASS - Backend ready

echo.
echo [4/6] Starting Frontend Proxy...

call :CHECK_FRONTEND
if not errorlevel 1 goto FRONTEND_READY

call :PORT_FREE 5501
if errorlevel 1 goto PORT_ERROR

start "EduPath Frontend Proxy" /D "%ROOT%" cmd /k ""%PY%" -u "%PROXY%" --proxy"

for /L %%N in (1,1,40) do (
    call :CHECK_FRONTEND
    if not errorlevel 1 goto FRONTEND_READY
    timeout /t 1 /nobreak >nul
)

goto SERVICE_ERROR

:FRONTEND_READY
echo PASS - Frontend Proxy ready

echo.
echo [5/6] Starting JupyterLab...

call :CHECK_JUPYTER
if not errorlevel 1 goto JUPYTER_READY

call :PORT_FREE 8888
if errorlevel 1 goto PORT_ERROR

start "EduPath JupyterLab" /D "%ROOT%" cmd /k ""%PY%" -m jupyterlab --no-browser --ip 127.0.0.1 --port 8888 --port-retries 0"

for /L %%N in (1,1,60) do (
    call :CHECK_JUPYTER
    if not errorlevel 1 goto JUPYTER_READY
    timeout /t 1 /nobreak >nul
)

goto SERVICE_ERROR

:JUPYTER_READY
echo PASS - JupyterLab ready

echo.
echo [6/6] Final service verification...

call :CHECK_BACKEND
if errorlevel 1 goto SERVICE_ERROR

call :CHECK_FRONTEND
if errorlevel 1 goto SERVICE_ERROR

call :CHECK_JUPYTER
if errorlevel 1 goto SERVICE_ERROR

echo.
echo ==================================================
echo              EDUPATH AI READY
echo ==================================================
echo Backend  : %BACKEND%
echo Frontend : %FRONTEND%/eaut.html
echo Jupyter  : %JUPYTER%/lab
echo.
echo PASS - Python
echo PASS - Required packages
echo PASS - Backend
echo PASS - Frontend Proxy
echo PASS - JupyterLab
echo PASS - Final verification
echo.
echo RESULT: PASS 6/6
echo ==================================================

start "" "%FRONTEND%/eaut.html"

echo.
echo Keep the service windows open.
timeout /t 5 /nobreak >nul
exit /b 0

:CHECK_BACKEND
curl.exe -fsS --max-time 3 "%BACKEND%/api/eaut/programs" >nul 2>&1
if errorlevel 1 exit /b 1
curl.exe -fsS --max-time 3 "%BACKEND%/api/eaut/v25/status" >nul 2>&1
exit /b %errorlevel%

:CHECK_FRONTEND
curl.exe -fsS --max-time 3 "%FRONTEND%/eaut.html" >nul 2>&1
if errorlevel 1 exit /b 1
curl.exe -fsS --max-time 3 "%FRONTEND%/api/eaut/programs" >nul 2>&1
if errorlevel 1 exit /b 1
curl.exe -fsS --max-time 3 "%FRONTEND%/api/eaut/v25/status" >nul 2>&1
exit /b %errorlevel%

:CHECK_JUPYTER
curl.exe -fsS --max-time 3 "%JUPYTER%/lab" >nul 2>&1
if errorlevel 1 exit /b 1
"%PY%" -c "from jupyter_server.serverapp import list_running_servers; import os,sys; norm=lambda p:os.path.normcase(os.path.normpath(p)); sys.exit(0 if any(s.get('port')==8888 and norm(s.get('root_dir',''))==norm(os.environ['ROOT']) for s in list_running_servers()) else 1)" >nul 2>&1
exit /b %errorlevel%

:PORT_FREE
set "CHECK_PORT=%~1"
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; try { $p=Get-NetTCPConnection -State Listen -ErrorAction Stop | Where-Object LocalPort -eq ([int]$env:CHECK_PORT); if($p){exit 1}else{exit 0} } catch {exit 2}"
exit /b %errorlevel%

:PYTHON_ERROR
echo.
echo FAIL - Python environment is unavailable.
echo Check .venv and its original Python installation.
echo No automatic reinstall was performed.
goto FAILED

:PACKAGE_ERROR
echo.
echo FAIL - Required Python packages could not be imported.
goto FAILED

:FILE_ERROR
echo.
echo FAIL - Required project file or utility is missing.
goto FAILED

:PORT_ERROR
echo.
echo FAIL - Port %CHECK_PORT% is occupied or could not be checked.
echo No existing process was terminated.
goto FAILED

:SERVICE_ERROR
echo.
echo FAIL - One or more services are not ready.
echo Check the Backend, Frontend and JupyterLab windows.
goto FAILED

:FAILED
echo.
echo Project files and database were not modified by the launcher.
pause
exit /b 1