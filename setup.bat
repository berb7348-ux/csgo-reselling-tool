@echo off
setlocal
cd /d "%~dp0" || goto :folder
if not exist "requirements.txt" goto :folder
if not exist "package-lock.json" goto :folder
echo SKINLAB setup. The first run may take a few minutes.
echo Writing installation details to setup.log in this folder.
echo SKINLAB setup >setup.log
if errorlevel 1 goto :folder

echo [1/4] Checking Python and Node.js...
set "PY="
for %%V in (3.12 3.13 3.11) do (
    if not defined PY (
        py -%%V -c "import venv, ensurepip" >nul 2>&1
        if not errorlevel 1 set "PY=py -%%V"
    )
)
if defined PY goto :node
python -c "import sys, venv, ensurepip; sys.exit(not ((3,11) <= sys.version_info[:2] <= (3,13)))" >nul 2>&1
if errorlevel 1 goto :python
set "PY=python"

:node
%PY% --version >>setup.log 2>&1
node -e "process.exit(Number(process.versions.node.split('.')[0]) < 22 ? 1 : 0)" >>setup.log 2>&1
if errorlevel 1 goto :missingnode
call npm.cmd --version >>setup.log 2>&1
if errorlevel 1 goto :missingnode

echo [2/4] Creating the local Python environment...
%PY% -m venv .venv >>setup.log 2>&1
if errorlevel 1 goto :failed
echo [3/4] Installing Python dependencies...
".venv\Scripts\python.exe" -m pip install -r requirements.txt >>setup.log 2>&1
if errorlevel 1 goto :failed
echo [4/4] Installing and building the dashboard...
call npm.cmd ci --no-fund --no-audit >>setup.log 2>&1
if errorlevel 1 goto :failed
call npm.cmd run build >>setup.log 2>&1
if errorlevel 1 goto :failed
echo Setup complete. >>setup.log
if /i "%~1"=="auto" exit /b 0
echo Setup complete. Double-click start.bat to launch SKINLAB.
pause
exit /b 0

:python
echo Python 3.11, 3.12 or 3.13 is required. Install Python 3.12 and select Add Python to PATH. >>setup.log
goto :failed
:missingnode
echo Install Node.js 24 LTS with npm from https://nodejs.org/ and reopen start.bat. >>setup.log
goto :failed
:folder
echo Extract the entire ZIP to a writable folder first. Open the folder containing package-lock.json and start.bat.
goto :stop
:failed
type setup.log
echo.
echo Setup failed. Check the last lines of setup.log in the SKINLAB folder.
:stop
if not defined SKINLAB_NO_PAUSE pause
exit /b 1
