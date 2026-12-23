@echo off
cd /d "%~dp0"
python -I -B liveview.py --open
if errorlevel 1 pause
