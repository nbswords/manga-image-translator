@echo off
rem Starts the web UI and opens it in the browser, with the translation server too if none is running.
rem Set MT_SERVER_URL to use a server at another address instead.
setlocal
call "%~dp0find-python.bat" || exit /b 1
pushd "%PROJECT_ROOT%"

rem npm writes this file last, so it is missing after an interrupted installation.
if not exist front\node_modules\.package-lock.json call :install_packages || exit /b 1
if not defined MT_SERVER_URL call :start_server_unless_running

cd front
call npm run dev -- --open || pause
exit /b

:start_server_unless_running
"%PYTHON%" -c "import socket; socket.create_connection(('127.0.0.1', 5003), timeout=2).close()" 2>nul
if errorlevel 1 start "Translation server" launchers\comicread-server.bat
exit /b 0

:install_packages
echo The web UI's packages are not installed. This command in "%PROJECT_ROOT%\front" installs them:
echo.
echo   npm ci
echo.
call "%~dp0confirm-install.bat" npm || exit /b 1
pushd front
call npm ci
if errorlevel 1 goto install_failed
popd
exit /b 0

:install_failed
popd
echo The installation failed. The messages above say why.
pause
exit /b 1
