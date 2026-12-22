@echo off
rem Starts the web UI, and the translation server too if none is running.
rem Set MT_SERVER_URL to use a server at another address instead.
setlocal
call "%~dp0find-python.bat" || exit /b 1
pushd "%PROJECT_ROOT%"

if not exist front\node_modules goto missing_packages
if not defined MT_SERVER_URL call :start_server_unless_running

cd front
call npm run dev
exit /b %errorlevel%

:start_server_unless_running
"%PYTHON%" -c "import socket; socket.create_connection(('127.0.0.1', 5003), timeout=2).close()" 2>nul
if errorlevel 1 start "Translation server" launchers\comicread-server.bat
exit /b

:missing_packages
echo The web UI's packages are not installed. Install them by running this command in "%PROJECT_ROOT%\front":
echo.
echo   npm ci
echo.
pause
exit /b 1
