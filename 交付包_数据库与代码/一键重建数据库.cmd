@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================================
echo   Mianyu real sleep database - one-click rebuild
echo   No download / no internet / no torch needed.
echo   Requires only Python 3 (any version).
echo ============================================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Python not found. Install Python 3 from python.org first.
  goto end
)
python --version

echo.
echo [1/2] Building SQLite database from the real DREAMT artifacts...
python build_database.py
if errorlevel 1 goto failed

echo.
echo [2/2] Exporting paper-ready F1 / recall tables...
python export_tables.py
if errorlevel 1 goto failed

echo.
echo ============================================================
echo   SUCCESS. Files produced:
echo     artifacts\mianyu_sleep.db        - the real database
echo     artifacts\tables\*.csv / *.md     - F1 and recall tables
echo.
echo   Open the Excel file to view the database without any software.
echo ============================================================
goto end

:failed
echo.
echo [FAILED] See the error above and send it back.
:end
echo.
pause
