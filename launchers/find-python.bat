@echo off
rem Called by the other launchers. Sets PROJECT_ROOT, PYTHON and PYTHONW, or returns 1.

for %%I in ("%~dp0..") do set "PROJECT_ROOT=%%~fI"

set "ENVIRONMENT="
for %%E in (.venv venv) do if not defined ENVIRONMENT if exist "%PROJECT_ROOT%\%%E\Scripts\python.exe" set "ENVIRONMENT=%PROJECT_ROOT%\%%E"
if not defined ENVIRONMENT goto missing

set "PYTHON=%ENVIRONMENT%\Scripts\python.exe"
set "PYTHONW=%ENVIRONMENT%\Scripts\pythonw.exe"
exit /b 0

:missing
rem unsafe-best-match: the extra index in requirements.txt has only an old rusty-manga-image-translator.
echo No Python environment (.venv or venv) in "%PROJECT_ROOT%".
echo Create one by running these commands in that folder:
echo.
echo   uv venv --python 3.12
echo   uv pip install --torch-backend=auto --index-strategy unsafe-best-match -r requirements.txt -r requirements-dev.txt
echo.
pause
exit /b 1
