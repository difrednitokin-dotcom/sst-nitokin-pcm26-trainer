@echo off
setlocal
cd /d "%~dp0"
if not exist "ui\node_modules\.bin\vite.cmd" (
  echo Dependencies not found. Running SETUP.cmd...
  call SETUP.cmd
  exit /b %errorlevel%
)
if not exist .venv\Scripts\python.exe (
  call SETUP.cmd
  exit /b %errorlevel%
)
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (echo Dependencies failed. & pause & exit /b 1)
pushd ui
call npm run lint
if errorlevel 1 goto fail
call npm run build
if errorlevel 1 goto fail
popd
.venv\Scripts\python.exe test_trainer.py
if errorlevel 1 (echo Core tests failed. & pause & exit /b 1)
.venv\Scripts\python.exe test_desktop.py
if errorlevel 1 (echo Desktop tests failed. & pause & exit /b 1)
.venv\Scripts\python.exe test_career_auto.py
if errorlevel 1 (echo Career tests failed. & pause & exit /b 1)
.venv\Scripts\python.exe test_career_name.py
if errorlevel 1 (echo Career name tests failed. & pause & exit /b 1)
.venv\Scripts\python.exe test_team.py
if errorlevel 1 (echo Team tests failed. & pause & exit /b 1)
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
echo UI updated. Open START_TRAINER.vbs.
pause
exit /b 0
:fail
popd
echo UI update failed. See the error above.
pause
exit /b 1
