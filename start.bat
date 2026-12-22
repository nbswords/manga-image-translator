@echo off
rem The one file to double-click: a menu for everything in launchers\.
setlocal
pushd "%~dp0launchers"

:menu
cls
echo.
echo   Manga Image Translator
echo.
echo     [1] Translation server for ComicRead
echo     [2] Manga Studio (desktop app)
echo     [3] Web UI (in the browser)
echo.
echo     [Q] Quit
echo.
choice /C 123Q /N /M "  Choose: "
if errorlevel 4 exit /b 0
if errorlevel 3 (start "Web UI" cmd /c web-ui.bat & goto menu)
if errorlevel 2 (start "Manga Studio" cmd /c manga-studio.bat & goto menu)
if errorlevel 1 (start "Translation server" cmd /c comicread-server.bat & goto menu)
exit /b 0
