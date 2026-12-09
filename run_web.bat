@echo off
REM ============================================================
REM  MediScan AI — Aurora Pro 10 (Streamlit web app)
REM  Double-click this file to open MediScan AI in your browser.
REM
REM  Why this file exists: double-clicking app.py does nothing on
REM  Windows — a .py file is not an app you can open. This launcher
REM  checks Python, installs the packages once, and starts the app.
REM
REM  Pro 10 accepts Python 3.12, 3.13, 3.14 or 3.15. Python 3.11 no
REM  longer works: numpy 2.5.5 needs Python 3.12 or newer.
REM ============================================================
cd /d "%~dp0"
setlocal

echo.
echo  ================= MediScan AI — Aurora Pro 10 =================
echo.

set "PY="
python --version 2>nul | findstr /R /C:"Python 3\.12" /C:"Python 3\.13" /C:"Python 3\.14" /C:"Python 3\.15" >nul
if not errorlevel 1 set "PY=python"
if "%PY%"=="" (
  py -3.15 --version 2>nul | findstr /R "Python 3\.15" >nul
  if not errorlevel 1 set "PY=py -3.15"
)
if "%PY%"=="" (
  py -3.14 --version 2>nul | findstr /R "Python 3\.14" >nul
  if not errorlevel 1 set "PY=py -3.14"
)
if "%PY%"=="" (
  py -3.13 --version 2>nul | findstr /R "Python 3\.13" >nul
  if not errorlevel 1 set "PY=py -3.13"
)
if "%PY%"=="" (
  py -3.12 --version 2>nul | findstr /R "Python 3\.12" >nul
  if not errorlevel 1 set "PY=py -3.12"
)
if "%PY%"=="" (
  echo  ERROR: Python 3.12, 3.13, 3.14 or 3.15 was not found.
  echo.
  echo  Install Python 3.15 from https://www.python.org/downloads/
  echo  IMPORTANT: tick "Add python.exe to PATH" during setup.
  echo  Python 3.11 and older will NOT work with this build.
  echo.
  pause
  exit /b 1
)
%PY% --version
echo.

if not exist .venv\Scripts\python.exe (
  echo  First run: creating the app environment (one time only)...
  %PY% -m venv .venv
  if errorlevel 1 (
    echo  ERROR: Could not create the virtual environment.
    echo  Try running this file as Administrator, or reinstall Python 3.15.
    pause
    exit /b 1
  )
)

if not exist .venv\installed.ok (
  echo  First run: installing packages - this takes a few minutes.
  echo  (Needs internet. Progress is saved in install.log)
  call .venv\Scripts\activate
  python -m pip install --upgrade pip > install.log 2>&1
  pip install -r requirements.txt >> install.log 2>&1
  if errorlevel 1 (
    echo.
    echo  ERROR: Package install failed. See install.log for details.
    echo  Common causes: no internet, or an old Python version.
    echo  Delete the .venv folder and try again.
    pause
    exit /b 1
  )
  echo ok > .venv\installed.ok
  echo  Install finished.
  echo.
)

call .venv\Scripts\activate
echo.
echo  Opening MediScan AI in your browser at http://localhost:8501
echo  Keep this window open while you use the app. Close it to stop.
echo.
python -m streamlit run app.py
echo.
echo  MediScan AI stopped.
pause
