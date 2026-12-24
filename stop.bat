@echo off
cd /d "%~dp0"
powershell -NoProfile -Command "$ErrorActionPreference='Stop'; $id=[int](Get-Content skinlab.pid); $p=Get-CimInstance Win32_Process -Filter ('ProcessId='+$id); if($p -and $p.CommandLine -like '*-m uvicorn main:app --host 127.0.0.1 --port 8765*'){taskkill.exe /PID $id /T /F; if($LASTEXITCODE){throw 'Stop failed'}; Remove-Item skinlab.pid}else{throw 'No matching SKINLAB process'}"
