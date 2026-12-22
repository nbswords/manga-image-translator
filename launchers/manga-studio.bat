@echo off
REM =================================================================
REM ==                                                             ==
REM ==              MANGA TRANSLATION STUDIO - LAUNCHER              ==
REM ==                                                             ==
REM =================================================================

setlocal
call "%~dp0find-python.bat" || exit /b 1
pushd "%PROJECT_ROOT%"

REM Normal mode has no window to show an import error in, so check here first.
"%PYTHON%" -c "import PySide6.QtWidgets" 2>nul || call :INSTALL_PYSIDE6 || exit /b 1

:MENU
cls
echo.
echo  =========================================
echo       MANGA TRANSLATION STUDIO LAUNCHER
echo  =========================================
echo.
echo  Please choose a launch mode:
echo.
echo    [1] Normal Mode (No Console Window)
echo.
echo    [2] Debug Mode  (With Console Window)
echo.
echo    [Q] Quit
echo.
echo  =========================================
echo.

CHOICE /C 12Q /M "Enter your choice: "

IF ERRORLEVEL 3 GOTO END
IF ERRORLEVEL 2 GOTO DEBUG_MODE
IF ERRORLEVEL 1 GOTO NORMAL_MODE

:NORMAL_MODE
echo [INFO] Launching in Normal (Silent) Mode...
start "" "%PYTHONW%" MangaStudio_Data\MangaStudioMain.py
GOTO END

:DEBUG_MODE
echo [INFO] Launching in Debug (Console) Mode...
echo -----------------------------------------------------------------
"%PYTHON%" MangaStudio_Data\MangaStudioMain.py
echo -----------------------------------------------------------------
echo [DEBUG] Script has finished or was stopped.
pause
GOTO END

:END
exit

:INSTALL_PYSIDE6
echo Manga Studio needs PySide6. This command in "%PROJECT_ROOT%" installs it:
echo.
echo   uv pip install -r requirements\manga-studio.txt
echo.
call "%~dp0confirm-install.bat" uv || exit /b 1
uv pip install --python "%PYTHON%" -r requirements\manga-studio.txt && exit /b 0
echo The installation failed. The messages above say why.
pause
exit /b 1
