@echo off
cd /d "%~dp0"
echo Launching Stardew Valley Animation Inspector & Simulator...
py -3.14 AnimationInspector.py
if %ERRORLEVEL% NEQ 0 (
    echo Python launcher failed, trying default python...
    python AnimationInspector.py
)
pause
