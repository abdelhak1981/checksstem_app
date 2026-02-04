# 🔧 Diagnose Tool PRO - Schnellstart Guide

## Installation & Ausführung

### 1. Python Dependencies installieren
```bash
pip install -r requirement.txt
```

### 2. Anwendung starten
```bash
python diagnostic_tool.py
```

---

## 📖 Verwendung der Refaktorierten Struktur

### Neue Module verwenden

#### A) Validators verwenden
```python
from validators import InputValidator, SecurityValidator

# IP validieren
if InputValidator.validate_ip_address("192.168.1.1"):
    print("IP ist gültig")

# Passwort-Stärke prüfen
is_strong, message = SecurityValidator.validate_password_strength("MyPassword123!")
```

#### B) Utils verwenden
```python
from utils import FileManager, StringFormatter, SystemUtils

# Dateien speichern
FileManager.write_json("data.json", {"key": "value"})

# Bytes formatieren
size = StringFormatter.format_bytes(1024*1024)  # "1.00 MB"

# System-Info
info = SystemUtils.get_system_info_dict()
```

#### C) Neue Checker hinzufügen
```python
from diagnostic_tool import BaseSystemChecker, DiagnosisManager

class DiskChecker(BaseSystemChecker):
    def check(self) -> str:
        # Implementierung
        return self.format_section("DISK", "Festplatte OK")

# In DiagnosisManager hinzufügen:
# self.checkers['disk'] = DiskChecker()
```

---

## 🧪 Tests ausführen

```bash
# Alle Tests
python test_app.py

# Spezifischen Test ausführen
python test_app.py TestInputValidator
```

---

## 📂 Projektdateien

| Datei | Beschreibung |
|-------|-------------|
| `diagnostic_tool.py` | Hauptanwendung (refaktoriert) |
| `validators.py` | Validierungs-Logik |
| `utils.py` | Utility-Funktionen |
| `test_app.py` | Unit Tests |
| `diagnose_settings.json` | Einstellungen |
| `DOCUMENTATION.md` | Vollständige Dokumentation |
| `REFACTORING_SUMMARY.md` | Details zu Refactoring |
| `README.md` | Original-Dokumentation |

---

## 💡 Code-Beispiele

### Beispiel 1: Validierung
```python
from validators import InputValidator

# Verschiedene Validierungen
InputValidator.validate_ip_address("192.168.1.1")      # True/False
InputValidator.validate_hostname("example.com")         # True/False
InputValidator.validate_port("8080")                    # True/False
InputValidator.validate_path("/home/user/documents")   # True/False
```

### Beispiel 2: Diagnose durchführen
```python
from diagnostic_tool import DiagnosisManager

manager = DiagnosisManager()

# Diagnose starten
options = {
    'system_info': True,
    'processes': True,
    'resources': True,
    'network': True,
    'performance': True,
}

results = manager.run_diagnosis(options)
print(results)
```

### Beispiel 3: Einstellungen verwalten
```python
from diagnostic_tool import SettingsManager

settings = SettingsManager()

# Wert holen
auto_save = settings.get('auto_save', True)

# Wert setzen
settings.set('theme', 'dark')

# Speichern
settings.save()
```

### Beispiel 4: Cache verwenden
```python
from utils import CacheManager

# In Cache speichern
CacheManager.save_cache('system_info', {'cpu': '2.4GHz'})

# Aus Cache laden
info = CacheManager.load_cache('system_info')

# Cache löschen
CacheManager.clear_cache()
```

---

## 🎯 Best Practices

### 1. Immer Error Handling verwenden
```python
try:
    results = manager.run_diagnosis(options)
except Exception as e:
    logger.error(f"Fehler: {e}")
    messagebox.showerror("Fehler", f"Diagnose fehlgeschlagen: {e}")
```

### 2. Type Hints nutzen
```python
from typing import Dict, List, Optional

def process_results(results: str) -> Dict:
    """Prozessiert Diagnose-Ergebnisse"""
    return {}
```

### 3. Logging verwenden
```python
import logging

logger = logging.getLogger(__name__)
logger.info("Operation gestartet")
logger.error("Fehler aufgetreten")
```

### 4. Neue Komponenten testen
```python
import unittest

class TestMyComponent(unittest.TestCase):
    def test_something(self):
        self.assertTrue(condition)
```

---

## 🐛 Häufige Probleme

### Problem: "ModuleNotFoundError: No module named 'psutil'"
**Lösung:**
```bash
pip install psutil
```

### Problem: Admin-Rechte erforderlich
**Lösung:**
```bash
# Windows: Als Administrator ausführen
# Linux/Mac: Mit sudo ausführen
sudo python diagnostic_tool.py
```

### Problem: UI wird nicht angezeigt
**Lösung:**
```bash
# Tkinter installieren
# Windows: Meist bereits enthalten
# Linux: sudo apt-get install python3-tk
# Mac: Meist bereits enthalten
```

---

## 📞 Support

Für Probleme oder Fragen:
1. Überprüfen Sie die Logs in der Konsole
2. Lesen Sie die DOCUMENTATION.md
3. Überprüfen Sie die Unit Tests für Verwendungsbeispiele

---

## 🎉 Zusammenfassung

Das Diagnose Tool PRO wurde komplett modernisiert:

✅ **OOP-Architektur** - Professionelle Struktur
✅ **Clean Code** - Wartbar & erweiterbar
✅ **Type Safety** - Weniger Fehler
✅ **Logging** - Besseres Debugging
✅ **Testing** - 12 Unit Tests
✅ **Dokumentation** - Umfassend dokumentiert

**Viel Spaß mit der neuen Version!** 🚀
