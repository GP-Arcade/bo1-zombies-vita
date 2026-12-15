@echo off
rem Runs the whole syntax test: double-click it, or run it with the Black Ops folder as its first argument.
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto nopy
py -3 -c "import numpy, PIL" >nul 2>nul
if errorlevel 1 (
  echo Installing numpy and Pillow for Python, once...
  py -3 -m pip install --user numpy pillow
)
if "%~1"=="" (
  py -3 run_syntax_test.py
) else (
  py -3 run_syntax_test.py --game "%~1"
)
pause
goto :eof
:nopy
echo Python 3 isn't installed, or the "py" launcher is missing.
echo Install Python 3 from python.org (tick "Add python.exe to PATH"), then run this again.
pause
