@echo off
setlocal
cd /d "%~dp0"
set "PORT=%~1"
if not defined PORT set "PORT=COM5"
".venv\Scripts\python.exe" -u -m ismviz --port "%PORT%" --mode look --band lte_b1 --patrol-file cellular.json --db data/cellular/history.db --waterfall-dir data/cellular/waterfall --retention-days 30 --waterfall-lossless-days 3 --bind 127.0.0.1 --http 8765 --stop-file data/cellular/stop.flag
if errorlevel 1 pause
