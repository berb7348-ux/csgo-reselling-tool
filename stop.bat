@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if exist ".skinlab-port" (
    del ".skinlab-port"
    echo Shutdown requested.
) else (
    echo SKINLAB is not running from this folder.
)
