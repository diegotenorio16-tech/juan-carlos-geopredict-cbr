@echo off
rem Abre GeoPredict CBR (interfaz PyQt5). Requiere Python 3.11 y haber entrenado los modelos de demostracion (README.md, paso 1).
cd /d "%~dp0"
py -3.11 code\geopredict_cbr\pyqt5\main.py
if errorlevel 1 pause
