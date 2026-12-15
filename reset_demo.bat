@echo off
REM Restaura los datos de demostración de SIGPA (semilla 2026). Ejecutar desde la carpeta del proyecto.
cd /d "%~dp0backend"
if not exist ".venv\Scripts\python.exe" (
  echo No se encontro el entorno virtual. Siga el paso "Backend" del README.
  exit /b 1
)
".venv\Scripts\python.exe" -m scripts.generar_datos --reset --csv ..\datos
echo.
echo Listo. Contrasena de todas las cuentas: Sigpa2026!
pause
