@echo off
cd /d "%~dp0"
if not exist app.py (
  echo app.py not found. Unzip first and put this file next to app.py.
  pause
  exit /b
)
py -m pip install -r requirements.txt
py -m streamlit run app.py
pause
