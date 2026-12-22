@echo off
rem Called by the other launchers. Sets PROJECT_ROOT, PYTHON and PYTHONW, or returns 1.
rem Offers to create the environment when there is none.

for %%I in ("%~dp0..") do set "PROJECT_ROOT=%%~fI"

call :find_environment
if defined ENVIRONMENT goto found

rem unsafe-best-match: the extra index in requirements.txt has only an old rusty-manga-image-translator.
echo No complete Python environment (.venv or venv) in "%PROJECT_ROOT%".
echo Creating one downloads several GB. These commands do it:
echo.
echo   uv venv --python 3.12
echo   uv pip install --python .venv --torch-backend=auto --index-strategy unsafe-best-match -r requirements.txt -r requirements-dev.txt
echo.
call "%~dp0confirm-install.bat" uv || exit /b 1
pushd "%PROJECT_ROOT%"
if not exist .venv\Scripts\python.exe uv venv --python 3.12 || goto install_failed
uv pip install --python .venv --torch-backend=auto --index-strategy unsafe-best-match -r requirements.txt -r requirements-dev.txt || goto install_failed
popd
call :find_environment
if not defined ENVIRONMENT exit /b 1

:found
set "PYTHON=%ENVIRONMENT%\Scripts\python.exe"
set "PYTHONW=%ENVIRONMENT%\Scripts\pythonw.exe"
exit /b 0

:install_failed
popd
echo The installation failed. The messages above say why.
echo Start this launcher again to continue the installation.
pause
exit /b 1

:find_environment
rem An environment without torch comes from an interrupted installation.
set "ENVIRONMENT="
for %%E in (.venv venv) do if not defined ENVIRONMENT if exist "%PROJECT_ROOT%\%%E\Scripts\python.exe" if exist "%PROJECT_ROOT%\%%E\Lib\site-packages\torch" set "ENVIRONMENT=%PROJECT_ROOT%\%%E"
exit /b
