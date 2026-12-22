@echo off
setlocal
call "%~dp0find-python.bat" || exit /b 1
pushd "%PROJECT_ROOT%"

git pull --quiet
"%PYTHON%" -m manga_translator %*
if errorlevel 1 (pause & exit /b 1)
