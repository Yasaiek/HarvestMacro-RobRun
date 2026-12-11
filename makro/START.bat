@echo off
setlocal
title Harvest Macro
cd /d "%~dp0"

set "SCRIPT=%~dp0makro_harvest.pyw"
set "CHECK=import sys,tkinter; sys.exit(0 if sys.version_info>=(3,8) else 1)"

call :find_python
if defined PYW goto run

echo.
echo  ============================================================
echo    HARVEST MACRO
echo  ============================================================
echo.
echo   PL: Do dzialania potrzebny jest Python (darmowy, ok. 30 MB).
echo       Nie ma go na tym komputerze - moge go zainstalowac.
echo.
echo   EN: Harvest Macro needs Python (free, about 30 MB).
echo       It is not on this PC - I can install it for you.
echo.
choice /c TYN /n /m "  Zainstalowac / Install? [T/Y = tak/yes, N = nie/no]: "
if errorlevel 3 goto manual

where winget >nul 2>nul || goto manual

echo.
echo   Instaluje Pythona... / Installing Python...
echo   (minuta lub dwie / a minute or two)
echo.
winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
echo.

call :find_python
if defined PYW (
    echo   Gotowe! / Done!
    timeout /t 2 >nul
    goto run
)
echo   Automatyczna instalacja sie nie udala. / Automatic install failed.
goto manual


:run
start "" %PYW% "%SCRIPT%"
exit /b 0


:manual
echo.
echo   PL: Zainstaluj Pythona recznie - otwieram strone pobierania.
echo       Na pierwszym ekranie zaznacz "Add python.exe to PATH",
echo       kliknij "Install Now", a potem odpal START.bat jeszcze raz.
echo.
echo   EN: Install Python by hand - opening the download page.
echo       On the first screen tick "Add python.exe to PATH",
echo       click "Install Now", then run START.bat again.
echo.
start "" https://www.python.org/downloads/
pause
exit /b 1


:find_python
rem Szuka dzialajacego Pythona 3.8+ z tkinterem. Wynik: PYW = polecenie do uruchomienia makra bez czarnego okna.
set "PYW="
py -3 -c "%CHECK%" >nul 2>nul && (set "PYW=pyw -3" & exit /b)
if exist "%LOCALAPPDATA%\Programs\Python\Launcher\py.exe" "%LOCALAPPDATA%\Programs\Python\Launcher\py.exe" -3 -c "%CHECK%" >nul 2>nul && (set PYW="%LOCALAPPDATA%\Programs\Python\Launcher\pyw.exe" -3& exit /b)
if exist "%WINDIR%\py.exe" "%WINDIR%\py.exe" -3 -c "%CHECK%" >nul 2>nul && (set PYW="%WINDIR%\pyw.exe" -3& exit /b)
python -c "%CHECK%" >nul 2>nul && (set "PYW=pythonw" & exit /b)
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%~D\pythonw.exe" "%%~D\python.exe" -c "%CHECK%" >nul 2>nul && set PYW="%%~D\pythonw.exe"
exit /b
