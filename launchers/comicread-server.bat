@echo off
rem Starts the translation server for ComicRead. Your own options come last, so they win over these.
setlocal
call "%~dp0find-python.bat" || exit /b 1
pushd "%PROJECT_ROOT%"

"%PYTHON%" launchers\check_local_model.py
echo Starting the translation server at http://127.0.0.1:5003 (Ctrl+C to stop)
"%PYTHON%" server\main.py --use-gpu --host 127.0.0.1 --port 5003 --context-size 1 %* || pause
