@echo off
rem us-all-scanner board launcher
rem The dashboard loads data with fetch(), which browsers block on file:// URLs.
rem Double-clicking index.html shows an empty page; run this instead.
cd /d "%~dp0"
set PORT=8765
echo Starting us-all-scanner board at http://127.0.0.1:%PORT%/
echo Keep this window open while you browse. Close it (or Ctrl+C) to stop.
start "" /b cmd /c "timeout /t 2 /nobreak >nul && start "" http://127.0.0.1:%PORT%/ && exit"
where python >nul 2>nul
if %errorlevel%==0 (
  python -m http.server %PORT%
) else (
  py -3 -m http.server %PORT%
)
