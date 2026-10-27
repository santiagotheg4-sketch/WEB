@echo off
rem Copia las plantillas de Aevo FX a la carpeta de plantillas de DaVinci Resolve.
rem Cierra DaVinci Resolve antes de ejecutarlo.

set "SRC=%~dp0..\plantillas\Edit"
set "DST=%APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Templates\Edit"

if not exist "%SRC%" (
  echo No encuentro la carpeta de plantillas: %SRC%
  pause
  exit /b 1
)

for %%T in (Effects Transitions Titles Generators) do (
  if not exist "%DST%\%%T\Aevo FX" mkdir "%DST%\%%T\Aevo FX"
  copy /Y "%SRC%\%%T\*.setting" "%DST%\%%T\Aevo FX\" >nul
)

echo.
echo Listo. Aevo FX quedo instalado en:
echo %DST%
echo.
echo Abre DaVinci Resolve y busca "Aevo" en la Effects Library.
pause
