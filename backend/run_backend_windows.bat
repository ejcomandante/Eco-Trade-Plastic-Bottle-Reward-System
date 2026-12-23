@echo off
setlocal
if not exist ".venv\\Scripts\\python.exe" (
  echo Create the virtual environment and install requirements first.
  echo py -3 -m venv .venv
  echo .venv\\Scripts\\activate
  echo pip install -r requirements.txt
  exit /b 1
)
.venv\\Scripts\\python.exe manage.py migrate
.venv\\Scripts\\python.exe manage.py runserver 127.0.0.1:8000
