# Admin Diagnose Tool v2.0

Ein umfassendes Diagnose-Tool für Administratoren zur Fehleranalyse von Software-Anwendungen.

## 🚀 Funktionen

### Diagnose-Funktionen
- **Prozess-Überwachung**: Prüft ob Anwendungen laufen
- **System-Ressourcen**: CPU, RAM, Festplatten, Netzwerk
- **Log-Analyse**: Automatische Fehlersuche in Log-Dateien
- **Netzwerk-Check**: Verbindungen, Ports, Internet
- **Abhängigkeiten**: Prüft benötigte Software
- **Performance**: System-Last und Prozess-Metriken
- **Auto-Reparatur**: Versucht einfache Probleme zu beheben

### Weitere Features
- **History**: Alle Diagnosen werden gespeichert
- **Export**: CSV, JSON, HTML, Text
- **Schnellzugriff**: Prozessliste, System-Info, Explorer
- **Echtzeit-Überwachung**: Ressourcen-Monitor
- **Automatisches Speichern**: Berichte werden gesichert
- **Backup-System**: Automatische Backups der Berichte

## 📦 Installation

### Windows
1. Python 3.8+ installieren (von python.org)
2. `install.bat` ausführen (als Administrator wenn nötig)
3. `diagnostic_tool.py` starten

### Linux/Mac
```bash
chmod +x install.sh
sudo ./install.sh  # oder ohne sudo wenn im User-Space
python3 diagnostic_tool.py