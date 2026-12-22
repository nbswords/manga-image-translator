@echo off
rem Starts the translation server for ComicRead. Your own options come last, so they win over these.
setlocal
call "%~dp0find-python.bat" || exit /b 1
pushd "%PROJECT_ROOT%"

"%PYTHON%" server\main.py --use-gpu --host 127.0.0.1 --port 5003 --context-size 1 %*
