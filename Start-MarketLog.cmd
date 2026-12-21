@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "RT=.localtools\m17"
set "UV=%RT%\uv.exe"
set "UV_PYTHON_INSTALL_DIR=%CD%\%RT%\python"
set "UV_CACHE_DIR=%CD%\%RT%\cache"
if not exist "%RT%" mkdir "%RT%"
echo Persona Studio - MarketLog 17 / Windows x64
echo First setup downloads local tools. No AI calls during installation.
if not exist "%RT%\uv.zip" curl.exe -fLsS --retry 3 -o "%RT%\uv.part" "https://github.com/astral-sh/uv/releases/download/0.13.6/uv-x86_64-pc-windows-msvc.zip" || goto fail
if not exist "%RT%\uv.zip" ren "%RT%\uv.part" uv.zip
powershell.exe -NoProfile -Command "if ((Get-FileHash -LiteralPath '.localtools\m17\uv.zip').Hash -ne 'A2A8820D5EEA32F08EF467EF3B7F66883A9B076D5737A2FC2FBB5F458D1BB50F') {exit 1}" || goto fail
tar.exe -xf "%RT%\uv.zip" -C "%RT%" uv.exe || goto fail
"%UV%" python install 3.11.18 --no-bin || goto fail
"%UV%" run --no-project --offline --python 3.11.18 --managed-python scripts/marketlog17/install.py || goto fail
"%RT%\studio\Scripts\python.exe" -X utf8 scripts\marketlog17\start.py %* || goto fail
exit /b 0
:fail
echo Startup stopped. See message above.
pause
exit /b 1
