@echo off
echo ========================================
echo  Diagnose-Tool Installation
echo ========================================
echo.

echo 1. Prüfe Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python ist nicht installiert!
    echo Bitte installieren Sie Python 3.8 oder höher von python.org
    pause
    exit /b 1
)

echo ✅ Python gefunden
echo.

echo 2. Installiere Abhängigkeiten...
pip install psutil

if errorlevel 1 (
    echo ❌ Fehler bei der Installation von psutil!
    echo Versuche mit admin Rechten...
    pip install psutil
    
    if errorlevel 1 (
        echo ❌ Fehler bei der Installation!
        echo Bitte manuell installieren: pip install psutil
        pause
        exit /b 1
    )
)

echo ✅ psutil installiert
echo.

echo 3. Erstelle Verzeichnisse...
if not exist "diagnose_reports" mkdir "diagnose_reports"
if not exist "diagnose_logs" mkdir "diagnose_logs"

echo ✅ Verzeichnisse erstellt
echo.

echo 4. Erstelle Konfigurationsdatei...
if not exist diagnostic_settings.json (
    echo {"auto_save_reports": true} > diagnostic_settings.json
    echo ✅ diagnostic_settings.json erstellt
)

echo.
echo ========================================
echo  Installation abgeschlossen!
echo ========================================
echo.
echo Starten Sie das Tool mit:
echo   python diagnostic_tool.py
echo.
echo Tastenkurzbefehle:
echo   F1: Hilfe
echo   F5: Diagnose starten
echo   Strg+R: UI zuruecksetzen
echo   Strg+N: Neue Diagnose
echo   Strg+S: Ergebnisse speichern
echo.
pause