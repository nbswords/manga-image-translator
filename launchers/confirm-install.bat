@echo off
rem Called by the other launchers after they show what is missing. The argument is the program that installs it.
rem Returns 0 only when that program exists and the user agrees.
where %1 >nul 2>nul || goto missing_installer
choice /C YN /M "Install it now"
if errorlevel 2 exit /b 1
exit /b 0

:missing_installer
if /i "%~1"=="uv" echo This needs uv first. Get it with: winget install astral-sh.uv
if /i "%~1"=="npm" echo This needs Node.js first. Get it with: winget install OpenJS.NodeJS.LTS
pause
exit /b 1
