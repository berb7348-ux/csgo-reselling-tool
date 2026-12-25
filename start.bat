@echo off
setlocal
cd /d "%~dp0" || goto :folder
if not exist "launch.py" goto :folder
set "APP_PYTHON=.venv\Scripts\python.exe"
if exist "runtime\python.exe" (
    set "APP_PYTHON=runtime\python.exe"
    goto :run
)
if not exist ".venv\Scripts\python.exe" goto :install
if not exist "dist\index.html" goto :install
goto :run

:install
call setup.bat auto
if errorlevel 1 exit /b 1

:run
echo Starting SKINLAB. Keep this window open while using the dashboard.
"%APP_PYTHON%" -u launch.py
if not errorlevel 1 exit /b 0
echo SKINLAB could not start. See the error above. Check that the ZIP is fully extracted into a writable folder.
goto :stop

:folder
echo Extract the entire ZIP first, then double-click start.bat in the folder containing launch.py.
:stop
if not defined SKINLAB_NO_PAUSE pause
exit /b 1
