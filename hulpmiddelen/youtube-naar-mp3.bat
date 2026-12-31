@echo off
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  echo.
  echo De app is niet geinstalleerd in deze map:
  echo   %CD%
  echo Staat dit bestand in de verkeerde map? Het hoort in de map hulpmiddelen, binnen de map van de app.
  echo Of voer eerst installeren.bat uit in de map van de app.
  echo.
  pause
  exit /b 1
)
title YouTube naar MP3
rem yt-dlp actueel houden (YouTube verandert vaak)
.venv\Scripts\python -m pip install -U -q "yt-dlp[default]" >nul 2>nul
.venv\Scripts\python -m meelezen.youtube_mp3 %*
pause
