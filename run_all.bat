@echo off
rem hk-all-scanner (HK) one-click full run:
rem   stage1 liquidity pre-screen -> 5 pattern engines -> site/ (+ single-file board)
rem Needs Python on PATH. K-lines are cached under data\cache\klines, re-runs stay offline.
cd /d "%~dp0"
echo [1/2] scanning HK pool (this takes a few minutes)...
where python >nul 2>nul
if %errorlevel%==0 (
  python run_local.py --shards 10 --workers 5 --fetch-workers 4 --standalone on
) else (
  py -3 run_local.py --shards 10 --workers 5 --fetch-workers 4 --standalone on
)
echo.
echo [2/2] integrity check of the board output...
where node >nul 2>nul
if %errorlevel%==0 (
  node tools\check_board.js site
) else (
  echo (node not installed - skipped; open site\board-standalone.html to eyeball it)
)
echo.
echo Done. Dashboard: site\board-standalone.html (double-click), or site\start_board.bat
pause
