@echo off
cd /d "%~dp0"
start cmd /k "python bot.py"
start cmd /k "python backend.py"
start cmd /k "python -m http.server 8080"
start cmd /k "python start_ngrok.py" 