@echo off
cd /d "%~dp0"
if not exist venv\Scripts\python.exe (
  echo Creating virtual environment (first run, please wait)...
  python -m venv venv
)
call venv\Scripts\activate
pip install --disable-pip-version-check -q -r requirements.txt
python console_script.py
pause