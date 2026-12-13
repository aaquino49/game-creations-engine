@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "entry=launcher.py"
if "%~1"=="" set "entry=desktop.py"
py -3 -c "import sys; sys.exit(sys.version_info[:2] < (3,11))" >nul 2>&1
if not errorlevel 1 (
  py -3 %entry% %*
  goto done
)
python -c "import sys; sys.exit(sys.version_info[:2] < (3,11))" >nul 2>&1
if not errorlevel 1 (
  python %entry% %*
  goto done
)
echo Install Python 3.11 or newer from https://www.python.org/downloads/windows/
echo Enable the Python launcher or add Python to PATH, then reopen Start Here.bat.
popd
pause
exit /b 1
:done
set "rc=%errorlevel%"
popd
if not "%rc%"=="0" pause
exit /b %rc%
