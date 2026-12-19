@echo off
cd /d "%~dp0"
echo Building VANI.exe — this may take 2 minutes…
pyinstaller ^
  --name VANI ^
  --onefile ^
  --windowed ^
  --icon assets\icon-512.svg ^
  --add-data "static;static" ^
  --add-data "assets;assets" ^
  --hidden-import fastapi ^
  --hidden-import uvicorn ^
  console_script.py
echo Done. Check dist\VANI.exe
pause