"""
Config und Utilities - Hilfsklassen und Konfiguration
"""

import json
import os
from typing import Dict
import logging
import platform
import socket


logger = logging.getLogger(__name__)


class Config:
    """Zentrale Konfigurationsklasse"""
    
    # Verzeichnisse
    REPORTS_DIR = "diagnose_reports"
    CACHE_DIR = os.path.join(REPORTS_DIR, "cache")
    SETTINGS_FILE = "diagnose_settings.json"
    HISTORY_FILE = os.path.join(REPORTS_DIR, "history.json")
    
    # Anwendung
    APP_NAME = "Diagnose Tool PRO"
    APP_VERSION = "2.1.0"
    APP_DESCRIPTION = "Professionelle Systemdiagnose für Administratoren"
    
    # UI
    WINDOW_WIDTH = 1400
    WINDOW_HEIGHT = 850
    FONT_PRIMARY = ('Segoe UI', 11)
    FONT_TITLE = ('Segoe UI', 18, 'bold')
    FONT_MONO = ('Consolas', 10)
    
    # Diagnose
    MAX_HISTORY_ENTRIES = 100
    DIAGNOSIS_TIMEOUT = 300  # 5 Minuten
    
    # Remote
    DEFAULT_SSH_PORT = 22
    SSH_TIMEOUT = 10
    
    @staticmethod
    def ensure_directories():
        """Erstellt notwendige Verzeichnisse"""
        os.makedirs(Config.REPORTS_DIR, exist_ok=True)
        os.makedirs(Config.CACHE_DIR, exist_ok=True)


class FileManager:
    """Verwaltet Datei-Operationen"""
    
    @staticmethod
    def read_json(filepath: str) -> Dict:
        """Liest eine JSON-Datei"""
        try:
            if os.path.exists(filepath):
                with open(filepath, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except (IOError, json.JSONDecodeError) as err:
            logger.error("Fehler beim Lesen von %s: %s", filepath, err)
        
        return {}
    
    @staticmethod
    def write_json(filepath: str, data: Dict) -> bool:
        """Schreibt eine JSON-Datei"""
        try:
            dirname = os.path.dirname(filepath)
            if dirname:
                os.makedirs(dirname, exist_ok=True)
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            return True
        except (IOError, TypeError) as err:
            logger.error("Fehler beim Schreiben von %s: %s", filepath, err)
            return False
    
    @staticmethod
    def write_text(filepath: str, content: str) -> bool:
        """Schreibt eine Text-Datei"""
        try:
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            return True
        except IOError as err:
            logger.error("Fehler beim Schreiben von %s: %s", filepath, err)
            return False
    
    @staticmethod
    def read_text(filepath: str) -> str:
        """Liest eine Text-Datei"""
        try:
            if os.path.exists(filepath):
                with open(filepath, 'r', encoding='utf-8') as f:
                    return f.read()
        except IOError as err:
            logger.error("Fehler beim Lesen von %s: %s", filepath, err)
        
        return ""


class ReportGenerator:
    """Generiert formatierte Diagnose-Reports"""
    
    @staticmethod
    def generate_summary(results: str) -> str:
        """Generiert eine Zusammenfassung"""
        lines = results.split('\n')
        
        summary = []
        summary.append("=" * 80)
        summary.append("DIAGNOSE-ZUSAMMENFASSUNG")
        summary.append("=" * 80)
        summary.append("")
        
        # Zähle Sektionen
        sections = [line for line in lines if line.startswith('[')]
        summary.append(f"Durchgeführte Checks: {len(sections)}")
        
        for section in sections:
            summary.append(f"  • {section[1:-1]}")
        
        summary.append("")
        summary.append("=" * 80)
        
        return "\n".join(summary)
    
    @staticmethod
    def generate_html_report(results: str, filename: str) -> bool:
        """Generiert einen HTML-Report"""
        try:
            html_content = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="utf-8">
                <title>Diagnose Report</title>
                <style>
                    body {{ font-family: Segoe UI, Arial, sans-serif; margin: 20px; }}
                    h1 {{ color: #333; }}
                    pre {{ background: #f5f5f5; padding: 10px; border-radius: 5px; overflow-x: auto; }}
                    .section {{ margin-top: 20px; padding: 10px; border-left: 4px solid #8a5cd4; }}
                </style>
            </head>
            <body>
                <h1>📊 Diagnose Report</h1>
                <pre>{results}</pre>
            </body>
            </html>
            """
            
            FileManager.write_text(filename, html_content)
            return True
        except (IOError, TypeError) as err:
            logger.error("Fehler beim Generieren des HTML-Reports: %s", err)
            return False


class StringFormatter:
    """Formatiert Strings für die Anzeige"""
    
    @staticmethod
    def format_bytes(bytes_value: float) -> str:
        """Formatiert Bytes zu lesbar"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_value < 1024.0:
                return f"{bytes_value:.2f} {unit}"
            bytes_value /= 1024.0
        
        return f"{bytes_value:.2f} PB"
    
    @staticmethod
    def format_duration(seconds: float) -> str:
        """Formatiert Sekunden zu Dauer"""
        if seconds < 60:
            return f"{seconds:.0f}s"
        elif seconds < 3600:
            minutes = seconds / 60
            return f"{minutes:.0f}m"
        else:
            hours = seconds / 3600
            return f"{hours:.0f}h"
    
    @staticmethod
    def format_percentage(value: float) -> str:
        """Formatiert Prozentangaben"""
        if value < 0:
            return "0%"
        elif value > 100:
            return "100%"
        else:
            return f"{value:.1f}%"
    
    @staticmethod
    def create_progress_bar(percentage: float, width: int = 20) -> str:
        """Erstellt einen Progress-Bar-String"""
        filled = int(width * percentage / 100)
        bar = "█" * filled + "░" * (width - filled)
        return f"{bar} {percentage:.0f}%"


class SystemUtils:
    """System-Utilities"""
    
    @staticmethod
    def get_system_info_dict() -> Dict[str, str]:
        """Gibt Systeminformationen als Dict zurück"""
        info = {
            'system': platform.system(),
            'release': platform.release(),
            'version': platform.version(),
            'processor': platform.processor(),
            'architecture': platform.architecture()[0],
            'hostname': socket.gethostname(),
        }
        
        try:
            info['ip_address'] = socket.gethostbyname(socket.gethostname())
        except (OSError, socket.gaierror):
            info['ip_address'] = "Nicht verfügbar"
        
        return info
    
    @staticmethod
    def is_admin() -> bool:
        """Prüft ob Benutzer Admin ist"""
        if platform.system() == "Windows":
            import ctypes
            try:
                return ctypes.windll.shell32.IsUserAnAdmin() != 0
            except (AttributeError, OSError):
                return False
        else:
            try:
                return hasattr(os, 'geteuid') and os.geteuid() == 0
            except (AttributeError, OSError):
                return False


class CacheManager:
    """Verwaltet Cache-Dateien"""
    
    @staticmethod
    def save_cache(key: str, data: Dict) -> bool:
        """Speichert Daten im Cache"""
        try:
            filepath = os.path.join(Config.CACHE_DIR, f"{key}.json")
            return FileManager.write_json(filepath, data)
        except (IOError, TypeError) as err:
            logger.error("Cache-Fehler: %s", err)
            return False
    
    @staticmethod
    def load_cache(key: str) -> Dict:
        """Lädt Daten aus Cache"""
        try:
            filepath = os.path.join(Config.CACHE_DIR, f"{key}.json")
            return FileManager.read_json(filepath)
        except (IOError, json.JSONDecodeError) as err:
            logger.error("Cache-Fehler: %s", err)
            return {}
    
    @staticmethod
    def clear_cache() -> bool:
        """Löscht den gesamten Cache"""
        try:
            import shutil
            if os.path.exists(Config.CACHE_DIR):
                shutil.rmtree(Config.CACHE_DIR)
            os.makedirs(Config.CACHE_DIR, exist_ok=True)
            return True
        except (IOError, OSError) as err:
            logger.error("Cache-Fehler beim Löschen: %s", err)
            return False
