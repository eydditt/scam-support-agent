@echo off
setlocal
cd /d "%~dp0"
set "SSLKEYLOGFILE="
set "PYTHONDONTWRITEBYTECODE=1"
python src\agent.py
if errorlevel 1 pause
