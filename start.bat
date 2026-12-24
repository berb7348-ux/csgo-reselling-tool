@echo off
cd /d "%~dp0"
if not exist dist\index.html (echo Run setup.bat first & exit /b 1)
powershell -NoProfile -Command "$ErrorActionPreference='Stop'; if(Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue){throw 'Port busy'}; $p=Start-Process '.venv\Scripts\python.exe' -ArgumentList '-m uvicorn main:app --host 127.0.0.1 --port 8765' -PassThru; Set-Content skinlab.pid $p.Id; for($i=0;$i -lt 30;$i++){Start-Sleep -Seconds 1; if($p.HasExited){throw 'Server exited'}; try{$d=Invoke-RestMethod http://127.0.0.1:8765/api/data; if($d.rows.Count){Start-Process http://127.0.0.1:8765; exit 0}}catch{}}; throw 'Startup timeout'"
