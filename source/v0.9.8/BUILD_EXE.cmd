@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1 || (echo Install Python 3.11 x64 on the BUILD PC. & goto fail)
where node >nul 2>&1 || (echo Install Node.js 22 x64 on the BUILD PC. & goto fail)
if not exist .venv\Scripts\python.exe py -3.11 -m venv .venv
if errorlevel 1 goto fail
.venv\Scripts\python.exe -c "import sys; assert sys.platform=='win32' and sys.maxsize>2**32"
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip install -r requirements.txt pyinstaller==6.14.2
if errorlevel 1 goto fail
pushd ui
call npm install --no-audit --no-fund
if errorlevel 1 (popd & goto fail)
call npm run lint
if errorlevel 1 (popd & goto fail)
call npm run build
if errorlevel 1 (popd & goto fail)
popd
.venv\Scripts\python.exe test_compact.py
if errorlevel 1 goto fail
.venv\Scripts\python.exe test_cdb_batch.py
if errorlevel 1 goto fail
node test_cdb_draft.cjs
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onefile --windowed --name SST_NITOKIN_PCM26_Trainer --icon assets\trainer.ico --version-file version_info.txt --add-data "ui\dist;ui\dist" --add-data "assets;assets" --collect-all webview --hidden-import pystray._win32 --collect-all pythonnet --collect-all clr_loader desktop.py
if errorlevel 1 goto fail
if not exist dist\SST_NITOKIN_PCM26_Trainer.exe goto fail
echo Built: dist\SST_NITOKIN_PCM26_Trainer.exe
if not "%CI%"=="true" pause
exit /b 0
:fail
echo Build failed. See above.
if not "%CI%"=="true" pause
exit /b 1
