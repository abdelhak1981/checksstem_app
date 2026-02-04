#!/bin/bash

echo "========================================"
echo " Diagnose-Tool Installation"
echo "========================================"
echo

echo "1. Prüfe Python..."
python3 --version > /dev/null 2>&1
if [ $? -ne 0 ]; then
    echo "❌ Python ist nicht installiert!"
    echo "Bitte installieren Sie Python 3.8 oder höher"
    exit 1
fi

echo "✅ Python gefunden"
echo

echo "2. Installiere Abhängigkeiten..."
pip3 install psutil

if [ $? -ne 0 ]; then
    echo "❌ Fehler bei der Installation von psutil!"
    echo "Versuche mit sudo..."
    sudo pip3 install psutil
    
    if [ $? -ne 0 ]; then
        echo "❌ Fehler bei der Installation!"
        echo "Bitte manuell installieren: pip3 install psutil"
        exit 1
    fi
fi

echo "✅ psutil installiert"
echo

echo "3. Erstelle Verzeichnisse..."
mkdir -p "diagnose_reports"
mkdir -p "diagnose_logs"

echo "✅ Verzeichnisse erstellt"
echo

echo "4. Erstelle Konfigurationsdatei..."
if [ ! -f "diagnostic_settings.json" ]; then
    echo '{"auto_save_reports": true}' > diagnostic_settings.json
    echo "✅ diagnostic_settings.json erstellt"
fi

echo
echo "========================================"
echo " Installation abgeschlossen!"
echo "========================================"
echo
echo "Starten Sie das Tool mit:"
echo "  python3 diagnostic_tool.py"
echo
echo "Tastenkurzbefehle:"
echo "  F1: Hilfe"
echo "  F5: Diagnose starten"
echo "  Strg+R: UI zurücksetzen"
echo "  Strg+N: Neue Diagnose"
echo "  Strg+S: Ergebnisse speichern"
echo