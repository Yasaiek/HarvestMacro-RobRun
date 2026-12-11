@echo off
setlocal
title Harvest Makro
cd /d "%~dp0"

set "SCRIPT=%~dp0makro_harvest.pyw"
set "CHECK=import sys,tkinter; sys.exit(0 if sys.version_info>=(3,8) else 1)"

call :find_python
if defined PYW goto run

echo.
echo  ============================================================
echo    HARVEST MAKRO
echo  ============================================================
echo.
echo   Do dzialania potrzebny jest Python (darmowy, ok. 30 MB).
echo   Nie znalazlem go na tym komputerze.
echo.
echo   Moge go teraz zainstalowac automatycznie.
echo.
choice /c TN /n /m "  Zainstalowac Pythona? [T = tak, N = nie]: "
if errorlevel 2 goto manual

where winget >nul 2>nul || goto manual

echo.
echo   Instaluje Pythona... to potrwa minute lub dwie, nie zamykaj okna.
echo.
winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
echo.

call :find_python
if defined PYW (
    echo   Gotowe! Uruchamiam makro...
    timeout /t 2 >nul
    goto run
)
echo   Automatyczna instalacja sie nie udala.
goto manual


:run
start "" %PYW% "%SCRIPT%"
exit /b 0


:manual
echo.
echo   Zainstaluj Pythona recznie - otwieram strone pobierania.
echo.
echo   1. Pobierz i odpal instalator.
echo   2. WAZNE: na pierwszym ekranie zaznacz "Add python.exe to PATH".
echo   3. Kliknij "Install Now".
echo   4. Potem odpal URUCHOM.bat jeszcze raz.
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
