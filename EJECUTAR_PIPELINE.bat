@echo off
REM Pipeline completo del Caso 7 en vivo: doble clic o desde una consola.
REM Retomar desde un paso:  EJECUTAR_PIPELINE.bat --desde 5
chcp 65001 >nul
cd /d "%~dp0"
call "%USERPROFILE%\anaconda3\Scripts\activate.bat" etl_bi
set PYTHONIOENCODING=utf-8
python ejecutar_pipeline.py --pausa %*
pause
