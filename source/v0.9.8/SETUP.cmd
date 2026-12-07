@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1 || (echo Install Python 3.11 x64 first. & goto fail)
where node >nul 2>&1 || (echo Install Node.js 22 LTS x64 first: https://nodejs.org/ & goto fail)
where npm >nul 2>&1 || (echo npm not found. & goto fail)
if not exist ".venv\Scripts\python.exe" py -3.11 -m venv .venv
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail
pushd ui
call npm install --no-audit --no-fund
if errorlevel 1 (popd & goto fail)
call npm run lint
if errorlevel 1 (popd & goto fail)
call npm run build
if errorlevel 1 (popd & goto fail)
popd
.venv\Scripts\python.exe test_trainer.py
if errorlevel 1 goto fail
.venv\Scripts\python.exe test_desktop.py
if errorlevel 1 goto fail
.venv\Scripts\python.exe test_career_auto.py
if errorlevel 1 goto fail
.venv\Scripts\python.exe test_career_name.py
if errorlevel 1 goto fail
.venv\Scripts\python.exe test_team.py
if errorlevel 1 goto fail
.venv\Scripts\python.exe test_settings_ttt.py
if errorlevel 1 (echo TTT settings tests failed. & pause & exit /b 1)
.venv\Scripts\python.exe test_compact.py
if errorlevel 1 (echo Compact window tests failed. & pause & exit /b 1)
.venv\Scripts\python.exe test_windowfit.py
if errorlevel 1 (echo Window sizing tests failed. & pause & exit /b 1)
.venv\Scripts\python.exe test_savefinder.py
if errorlevel 1 (echo Save discovery tests failed. & pause & exit /b 1)
.venv\Scripts\python.exe test_cdb_preview.py
if errorlevel 1 (echo CDB preview tests failed. & pause & exit /b 1)
.venv\Scripts\python.exe test_cdb_expansion.py
if errorlevel 1 (echo CDB expansion tests failed. & pause & exit /b 1)
echo Setup complete. Open START_TRAINER.vbs.
pause
exit /b 0
:fail
echo Setup failed. See the error above.
pause
exit /b 1
