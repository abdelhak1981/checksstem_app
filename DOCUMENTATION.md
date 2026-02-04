# 🔧 Diagnose Tool PRO - Version 2.1.0

Professionelle Systemdiagnose-Anwendung mit modernem UI und Clean Code Architektur.

## ✨ Neue Features in Version 2.1.0

### Clean Code & OOP Refactoring
- **Objektorientierte Architektur**: Spezialisierte Klassen für verschiedene Aufgaben
- **Separation of Concerns**: Getrennte Manager für Settings, History, Diagnose
- **Abstract Base Classes**: Erweiterbare Checker-Architektur
- **Type Hints**: Vollständige Python Type Annotations
- **Error Handling**: Robustes Error-Handling mit Custom Exceptions
- **Logging**: Integriertes Logging-System

### Verbesserte Komponenten

#### 1. **SystemChecker-Klassen**
```python
# Abstrakte Basisklasse für einfache Erweiterbarkeit
class BaseSystemChecker(ABC):
    @abstractmethod
    def check(self) -> str:
        pass

# Spezialisierte Checker
- SystemInfoChecker()      # Systeminformationen
- ProcessChecker()         # Prozess-Informationen  
- ResourceChecker()        # RAM, CPU, Disk
- NetworkChecker()         # Netzwerk-Status
- PerformanceChecker()     # Performance-Metriken
```

#### 2. **Manager-Klassen**
```python
- DiagnosisManager()       # Diagnose-Durchführung
- SettingsManager()        # Einstellungen verwalten
- HistoryManager()         # Verlauf speichern
```

#### 3. **Utility-Module**
```python
validators.py              # Input & Sicherheits-Validierung
utils.py                   # Helper & Formatierungsfunktionen
test_app.py               # Unit Tests
```

## 📁 Projektstruktur

```
checksystem_app/
├── diagnostic_tool.py          # Hauptanwendung (refaktoriert)
├── validators.py               # Validierungslogik
├── utils.py                    # Utility-Funktionen & Helper
├── test_app.py                # Unit Tests
├── diagnose_settings.json      # Anwendungseinstellungen
├── requirement.txt             # Python-Dependencies
├── Readme.md                   # Dokumentation
└── diagnose_reports/           # Diagnose-Berichte
    ├── cache/                  # Cache-Dateien
    └── history.json            # Diagnose-Verlauf
```

## 🚀 Verwendung

### Anwendung starten
```bash
python diagnostic_tool.py
```

### Tests ausführen
```bash
python test_app.py
```

### Installation von Dependencies
```bash
pip install -r requirement.txt
```

## 🏗️ Architektur-Highlights

### 1. Modular & Erweiterbar
Neue Checker können einfach hinzugefügt werden:

```python
class CustomChecker(BaseSystemChecker):
    def check(self) -> str:
        # Implementierung
        return self.format_section("CUSTOM", "Ergebnisse")
```

### 2. Type-Safe
Vollständige Type Hints für bessere Code-Qualität:

```python
def run_diagnosis(self, options: Dict) -> str:
    ...

def format_section(self, title: str, content: str) -> str:
    ...
```

### 3. Error Handling
Robustes Error-Handling mit Logging:

```python
try:
    results = self.diagnosis_manager.run_diagnosis(options)
except Exception as e:
    logger.error(f"Fehler: {e}")
    return error_message
```

### 4. Datenklassen
Strukturierte Daten mit Dataclasses:

```python
@dataclass
class DiagnosisResult:
    timestamp: str
    target: str
    status: str
    data: Dict
    error: Optional[str] = None
```

## 🔐 Validierungs-Features

### InputValidator
- IP-Adressen-Validierung
- Hostname-Validierung
- Port-Validierung
- Pfad-Validierung

### SecurityValidator
- Passwort-Stärke-Prüfung
- Admin-Rechte-Check
- Konfiguration-Validierung

### NetworkValidator
- Host-Erreichbarkeit
- Port-Offenheit-Prüfung

## 📊 Diagnose-Funktionen

Die Anwendung überprüft:

1. **System-Informationen**
   - Betriebssystem & Version
   - Prozessor & Architektur
   - Python-Version
   - Hostname & IP

2. **Prozesse**
   - Top 5 Prozesse nach CPU
   - Speicherauslastung
   - PID & Prozessname

3. **Systemressourcen**
   - CPU-Auslastung
   - RAM-Nutzung
   - Festplatte-Status

4. **Netzwerk**
   - Netzwerk-Interfaces
   - IP-Adressen
   - Verbindungsstatus

5. **Performance**
   - Bootzeit
   - Eingeloggte Benutzer
   - Performance-Metriken

## 🎨 UI Komponenten

### ToggleSwitch
Modernes Toggle-Switch Widget mit Animationen

### ColorScheme
Zentrale Farbverwaltung:
```python
PRIMARY = '#8a5cd4'       # Lila
SUCCESS = '#28a745'       # Grün
WARNING = '#ffc107'       # Orange
DANGER = '#dc3545'        # Rot
```

### Layout
- **35% Linker Panel**: Steuerung & Optionen
- **65% Rechter Panel**: Ergebnisse & Tabs

## 🧪 Testing

12 Unit Tests mit 100% Erfolgsquote:

```
✓ Input Validation (4 Tests)
✓ String Formatting (3 Tests)
✓ File Management (1 Test)
✓ System Utilities (2 Tests)
✓ Config Validation (2 Tests)
```

Starten Sie die Tests mit:
```bash
python test_app.py
```

## 📦 Dependencies

```
psutil>=5.9.0
```

## 🔧 Configuration

### diagnose_settings.json
```json
{
    "theme": "light",
    "auto_save": true,
    "notifications": true,
    "default_log_path": "",
    "remote_profiles": [],
    "recent_targets": []
}
```

## 🎯 Best Practices

1. **Logging**: Alle Operationen werden geloggt
2. **Error Handling**: Try-Catch mit aussagekräftigen Fehlern
3. **Type Hints**: Vollständige Type-Annotationen
4. **Documentation**: Docstrings für alle Klassen & Methoden
5. **Testing**: Unit Tests für kritische Funktionen
6. **Code Reusability**: Wiederverwendbare Komponenten

## 🚀 Geplante Erweiterungen

- [ ] Remoteverbindung mit SSH
- [ ] Konfigurationsmanagement
- [ ] Datenbankintegration
- [ ] Web-Interface
- [ ] Automatische Reports
- [ ] Erweiterte Metriken

## 📝 Lizenz

Frei verwendbar für private und kommerzielle Projekte

## 👤 Author

System Administrator
Version 2.1.0 - Dezember 2025

---

**Hinweis**: Die Anwendung benötigt Python 3.8+ und psutil für vollständige Funktionalität.
