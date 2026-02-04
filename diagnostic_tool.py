"""
Diagnose Tool PRO - Refactored mit Clean Code und OOP
Version: 2.1.0
Author: System Administrator
Description: Professionelle Systemdiagnose-Anwendung mit modernem UI
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import os
import json
import threading
import subprocess
from datetime import datetime
import platform
import psutil
import socket
import logging
import sys
import traceback
import time
import getpass
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, List, Optional, Callable
from enum import Enum


# ============================================================================
# LOGGING SETUP
# ============================================================================
class LoggerManager:
    """Verwaltet das Logging-System"""
    
    @staticmethod
    def setup_logger(name: str) -> logging.Logger:
        """Erstellt einen konfigurierten Logger"""
        logger = logging.getLogger(name)
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger


logger = LoggerManager.setup_logger(__name__)


# ============================================================================
# DATENCLASSES UND ENUMS
# ============================================================================
@dataclass
class DiagnosisResult:
    """Datenklasse fÃ¼r Diagnoseergebnisse"""
    timestamp: str
    target: str
    status: str
    data: Dict
    error: Optional[str] = None


@dataclass
class RemoteProfile:
    """Datenklasse fÃ¼r Remote-Profile"""
    host: str
    port: int
    username: str
    timestamp: str


class DiagnosisStatus(Enum):
    """Diagnose-Statuswerte"""
    IDLE = "ðŸŸ¢ Bereit"
    RUNNING = "ðŸ” LÃ¤uft"
    COMPLETED = "âœ… Fertig"
    ERROR = "âŒ Fehler"
    STOPPED = "â¸ï¸ Gestoppt"


# ============================================================================
# CANVAS UTILITIES
# ============================================================================
def create_rounded_rect(self, x1, y1, x2, y2, radius=25, **kwargs):
    """Erstellt ein abgerundetes Rechteck auf Canvas"""
    points = [
        x1 + radius, y1,
        x2 - radius, y1,
        x2, y1,
        x2, y1 + radius,
        x2, y2 - radius,
        x2, y2,
        x2 - radius, y2,
        x1 + radius, y2,
        x1, y2,
        x1, y2 - radius,
        x1, y1 + radius,
        x1, y1
    ]
    return self.create_polygon(points, smooth=True, **kwargs)


tk.Canvas.create_rounded_rect = create_rounded_rect


# ============================================================================
# UI COMPONENTS
# ============================================================================
class ToggleSwitch(tk.Frame):
    """Modernes Toggle Switch Widget"""
    
    def __init__(self, parent, text="", command=None, initial_state=False,
                 on_color="#8a5cd4", off_color="#313033", width=60, height=25, **kwargs):
        super().__init__(parent, **kwargs)
        
        self.text = text
        self.command = command
        self.state = tk.BooleanVar(value=initial_state)
        self.on_color = on_color
        self.off_color = off_color
        self.width = width
        self.height = height
        
        self._setup_ui()
    
    def _setup_ui(self):
        """Richtet die UI des Toggle-Switches ein"""
        self.configure(bg='white')
        
        self.canvas = tk.Canvas(
            self,
            width=self.width,
            height=self.height,
            bg='white',
            highlightthickness=0,
            bd=0
        )
        self.canvas.pack()
        
        self._draw_switch()
        
        if self.text:
            tk.Label(
                self,
                text=self.text,
                font=('Segoe UI', 9),
                bg='white',
                fg=self.off_color,
                padx=(5, 0)
            ).pack(side=tk.LEFT)
        
        self.canvas.bind("<Button-1>", self.toggle)
    
    def _draw_switch(self):
        """Zeichnet den Switch"""
        padding = 3
        radius = self.height // 2 - padding
        ball_size = self.height - padding * 2 - 4
        
        self.canvas.delete("all")
        
        if self.state.get():
            bg_color = self.on_color
            ball_x = self.width - padding - ball_size - 2
        else:
            bg_color = self.off_color
            ball_x = padding + 2
        
        self.canvas.create_rounded_rect(
            padding, padding,
            self.width - padding, self.height - padding,
            radius=radius,
            fill=bg_color,
            outline=bg_color
        )
        
        self.canvas.create_oval(
            ball_x, padding + 2,
            ball_x + ball_size, self.height - padding - 2,
            fill='white',
            outline='white'
        )
    
    def toggle(self, event=None):
        """Schaltet den Toggle um"""
        self.state.set(not self.state.get())
        self._draw_switch()
        
        if self.command:
            self.command(self.state.get())
    
    def get(self):
        """Gibt den aktuellen Zustand zurÃ¼ck"""
        return self.state.get()
    
    def set(self, value):
        """Setzt den Toggle auf einen bestimmten Wert"""
        self.state.set(value)
        self._draw_switch()


# ============================================================================
# SETTINGS & DATA MANAGEMENT
# ============================================================================
class SettingsManager:
    """Verwaltet Anwendungseinstellungen"""
    
    def __init__(self, settings_file: str = "diagnose_settings.json"):
        self.settings_file = settings_file
        self.settings = self._load_settings()
    
    def _load_settings(self) -> Dict:
        """LÃ¤dt die Einstellungen aus JSON"""
        default_settings = {
            "theme": "light",
            "default_log_path": "",
            "recent_targets": [],
            "remote_profiles": [],
            "auto_save": True,
            "notifications": True
        }
        
        try:
            if os.path.exists(self.settings_file):
                with open(self.settings_file, 'r', encoding='utf-8') as f:
                    loaded = json.load(f)
                    for key, value in default_settings.items():
                        if key not in loaded:
                            loaded[key] = value
                    return loaded
        except Exception as e:
            logger.error(f"Fehler beim Laden der Einstellungen: {e}")
        
        return default_settings
    
    def save(self):
        """Speichert die Einstellungen"""
        try:
            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, indent=4, ensure_ascii=False)
            logger.info("Einstellungen gespeichert")
        except Exception as e:
            logger.error(f"Fehler beim Speichern der Einstellungen: {e}")
    
    def get(self, key: str, default=None):
        """Holt einen Einstellungswert"""
        return self.settings.get(key, default)
    
    def set(self, key: str, value):
        """Setzt einen Einstellungswert"""
        self.settings[key] = value


class HistoryManager:
    """Verwaltet Diagnoseverlauf"""
    
    def __init__(self, history_dir: str = "diagnose_reports"):
        self.history_dir = history_dir
        self.history_file = os.path.join(history_dir, "history.json")
        self.history = self._load_history()
    
    def _load_history(self) -> List:
        """LÃ¤dt den Verlauf aus JSON"""
        try:
            if os.path.exists(self.history_file):
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"Fehler beim Laden des Verlaufs: {e}")
        
        return []
    
    def add_entry(self, entry: Dict):
        """FÃ¼gt einen Eintrag hinzu"""
        self.history.append(entry)
        if len(self.history) > 100:  # Max 100 EintrÃ¤ge
            self.history = self.history[-100:]
        self.save()
    
    def save(self):
        """Speichert den Verlauf"""
        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(self.history, f, indent=4, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Fehler beim Speichern des Verlaufs: {e}")
    
    def get_recent(self, count: int = 20) -> List:
        """Gibt letzte EintrÃ¤ge zurÃ¼ck"""
        return self.history[-count:]


# ============================================================================
# SYSTEM CHECKERS (ABSTRACT & CONCRETE)
# ============================================================================
class BaseSystemChecker(ABC):
    """Abstrakte Basisklasse fÃ¼r System-Checks"""
    
    @abstractmethod
    def check(self) -> str:
        """FÃ¼hrt den Check durch und gibt Ergebnis zurÃ¼ck"""
        pass
    
    def format_section(self, title: str, content: str) -> str:
        """Formatiert einen Abschnitt"""
        line = "-" * 60
        return f"[{title}]\n{line}\n{content}\n"


class SystemInfoChecker(BaseSystemChecker):
    """ÃœberprÃ¼ft Systeminformationen"""
    
    def check(self) -> str:
        """Sammelt Systeminformationen"""
        try:
            info = []
            info.append(f"System: {platform.system()} {platform.release()}")
            info.append(f"Version: {platform.version()}")
            info.append(f"Prozessor: {platform.processor()}")
            info.append(f"Architektur: {platform.architecture()[0]}")
            info.append(f"Python Version: {platform.python_version()}")
            info.append(f"Hostname: {socket.gethostname()}")
            
            try:
                info.append(f"IP-Adresse: {socket.gethostbyname(socket.gethostname())}")
            except:
                info.append(f"IP-Adresse: Nicht verfÃ¼gbar")
            
            return self.format_section("SYSTEM-INFORMATIONEN", "\n".join(info))
        except Exception as e:
            logger.error(f"Fehler in SystemInfoChecker: {e}")
            return self.format_section("SYSTEM-INFORMATIONEN", f"Fehler: {str(e)}")


class ProcessChecker(BaseSystemChecker):
    """ÃœberprÃ¼ft Prozesse"""
    
    def check(self) -> str:
        """Zeigt Top-Prozesse"""
        try:
            processes = []
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                try:
                    processes.append(proc.info)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            
            processes.sort(key=lambda x: x['cpu_percent'], reverse=True)
            
            info = []
            info.append("Top 5 Prozesse nach CPU-Auslastung:")
            info.append(f"{'PID':<8} {'Name':<25} {'CPU %':<8} {'Memory %':<10}")
            info.append("-" * 55)
            
            for proc in processes[:5]:
                info.append(
                    f"{proc['pid']:<8} {proc['name'][:24]:<25} "
                    f"{proc['cpu_percent']:<8.1f} {proc['memory_percent']:<10.1f}"
                )
            
            return self.format_section("PROZESS-STATUS", "\n".join(info))
        except Exception as e:
            logger.error(f"Fehler in ProcessChecker: {e}")
            return self.format_section("PROZESS-STATUS", f"Fehler: {str(e)}")


class ResourceChecker(BaseSystemChecker):
    """ÃœberprÃ¼ft Systemressourcen"""
    
    def check(self) -> str:
        """Sammelt Ressourcen-Informationen"""
        try:
            info = []
            
            # CPU
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_count = psutil.cpu_count()
            info.append(f"CPU-Auslastung: {cpu_percent}%")
            info.append(f"CPU-Kerne: {cpu_count}")
            
            # Memory
            memory = psutil.virtual_memory()
            info.append(f"\nArbeitsspeicher:")
            info.append(f"  Gesamt: {memory.total / (1024**3):.2f} GB")
            info.append(f"  VerfÃ¼gbar: {memory.available / (1024**3):.2f} GB")
            info.append(f"  Belegt: {memory.percent}%")
            
            # Disk
            partitions = psutil.disk_partitions()
            for partition in partitions[:3]:
                try:
                    usage = psutil.disk_usage(partition.mountpoint)
                    info.append(f"\nPartition {partition.device}:")
                    info.append(f"  Gesamt: {usage.total / (1024**3):.2f} GB")
                    info.append(f"  Frei: {usage.free / (1024**3):.2f} GB")
                    info.append(f"  Belegt: {usage.percent}%")
                except:
                    pass
            
            return self.format_section("SYSTEM-RESSOURCEN", "\n".join(info))
        except Exception as e:
            logger.error(f"Fehler in ResourceChecker: {e}")
            return self.format_section("SYSTEM-RESSOURCEN", f"Fehler: {str(e)}")


class NetworkChecker(BaseSystemChecker):
    """ÃœberprÃ¼ft Netzwerkverbindungen"""
    
    def check(self) -> str:
        """Sammelt Netzwerk-Informationen"""
        try:
            addrs = psutil.net_if_addrs()
            stats = psutil.net_if_stats()
            
            info = []
            info.append("Netzwerk-Interfaces:")
            
            for interface, addresses in addrs.items():
                if interface in stats and stats[interface].isup:
                    info.append(f"\n  {interface}:")
                    for addr in addresses:
                        if addr.family == socket.AF_INET:
                            info.append(f"    IPv4: {addr.address}")
            
            return self.format_section("NETZWERK", "\n".join(info))
        except Exception as e:
            logger.error(f"Fehler in NetworkChecker: {e}")
            return self.format_section("NETZWERK", f"Fehler: {str(e)}")


class PerformanceChecker(BaseSystemChecker):
    """ÃœberprÃ¼ft Performance-Metriken"""
    
    def check(self) -> str:
        """Sammelt Performance-Informationen"""
        try:
            info = []
            
            boot_time = datetime.fromtimestamp(psutil.boot_time())
            info.append(f"System-Bootzeit: {boot_time.strftime('%Y-%m-%d %H:%M:%S')}")
            
            users = psutil.users()
            info.append(f"Eingeloggte Benutzer: {len(users)}")
            
            for user in users[:2]:
                info.append(f"  - {user.name} von {user.host}")
            
            return self.format_section("PERFORMANCE", "\n".join(info))
        except Exception as e:
            logger.error(f"Fehler in PerformanceChecker: {e}")
            return self.format_section("PERFORMANCE", f"Fehler: {str(e)}")


# ============================================================================
# DIAGNOSIS MANAGER
# ============================================================================
class DiagnosisManager:
    """Verwaltet die Diagnose-DurchfÃ¼hrung"""
    
    def __init__(self):
        self.running = False
        self._stop_requested = False
        self.results = ""
        
        # Checker initialisieren
        self.checkers: Dict[str, BaseSystemChecker] = {
            'system_info': SystemInfoChecker(),
            'processes': ProcessChecker(),
            'resources': ResourceChecker(),
            'network': NetworkChecker(),
            'performance': PerformanceChecker(),
        }
    
    def can_stop(self):
        """Setzt Flag zum Stoppen"""
        self._stop_requested = True
    
    def run_diagnosis(self, options: Dict) -> str:
        """FÃ¼hrt die Diagnose durch"""
        try:
            self.running = True
            self._stop_requested = False
            results = []
            
            results.append("=" * 80)
            results.append("SYSTEMDIAGNOSE GESTARTET")
            results.append(f"Zeitstempel: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            results.append("=" * 80)
            results.append("")
            
            if self._stop_requested:
                return "Diagnose unterbrochen"
            
            # System-Informationen
            if options.get('system_info', True):
                results.append(self.checkers['system_info'].check())
            
            if self._stop_requested:
                return "\n".join(results) + "\nDiagnose unterbrochen"
            
            # Prozesse
            if options.get('processes', True):
                results.append(self.checkers['processes'].check())
            
            if self._stop_requested:
                return "\n".join(results) + "\nDiagnose unterbrochen"
            
            # Ressourcen
            if options.get('resources', True):
                results.append(self.checkers['resources'].check())
            
            if self._stop_requested:
                return "\n".join(results) + "\nDiagnose unterbrochen"
            
            # Netzwerk
            if options.get('network', True):
                results.append(self.checkers['network'].check())
            
            # Performance
            if options.get('performance', True):
                results.append(self.checkers['performance'].check())
            
            results.append("=" * 80)
            results.append("DIAGNOSE ABGESCHLOSSEN")
            results.append("=" * 80)
            
            self.results = "\n".join(results)
            return self.results
            
        except Exception as e:
            logger.error(f"Fehler in DiagnosisManager: {e}")
            return f"Fehler bei der Diagnose: {str(e)}\n\n{traceback.format_exc()}"
        finally:
            self.running = False


# ============================================================================
# COLOR SCHEME
# ============================================================================
class ColorScheme:
    """Verwaltet Farbschema der Anwendung"""
    
    PRIMARY = '#8a5cd4'
    SECONDARY = '#6c757d'
    SUCCESS = '#28a745'
    WARNING = '#ffc107'
    DANGER = '#dc3545'
    INFO = '#17a2b8'
    LIGHT = '#f8f9fa'
    DARK = '#343a40'
    WHITE = '#ffffff'
    GRAY = '#6c757d'
    TEXT = '#212529'
    CARD_HEADER = '#e9ecef'


# ============================================================================
# MAIN APPLICATION
# ============================================================================
class DiagnoseTool:
    """Hauptanwendungsklasse fÃ¼r das Diagnose Tool"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("ðŸ”§ Diagnose Tool PRO - Komplette Systemdiagnose")
        self.root.geometry("1400x850")
        self.root.configure(bg='#f0f0f0')
        
        # Manager-Instanzen
        self.settings_manager = SettingsManager()
        self.history_manager = HistoryManager()
        self.diagnosis_manager = DiagnosisManager()
        
        # Variablen
        self.diagnosis_thread: Optional[threading.Thread] = None
        self.remote_connected = False
        
        # UI-Setup
        self._center_window()
        self._set_window_icon()
        self._setup_styles()
        self._create_directories()
        self._setup_gui()
        
        # Event-Handler
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
        
        logger.info("DiagnoseTool initialisiert")
    
    def _center_window(self):
        """Zentriert das Fenster auf dem Bildschirm"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def _set_window_icon(self):
        """Setzt das Fenster-Icon"""
        try:
            if platform.system() == "Windows" and os.path.exists("icon.ico"):
                self.root.iconbitmap("icon.ico")
        except Exception as e:
            logger.warning(f"Icon konnte nicht gesetzt werden: {e}")
    
    def _setup_styles(self):
        """Konfiguriert ttk-Stile"""
        style = ttk.Style()
        style.theme_use('clam')
    
    def _create_directories(self):
        """Erstellt notwendige Verzeichnisse"""
        try:
            os.makedirs("diagnose_reports", exist_ok=True)
            os.makedirs("diagnose_reports/cache", exist_ok=True)
        except Exception as e:
            logger.error(f"Fehler beim Erstellen von Verzeichnissen: {e}")
    
    def _setup_gui(self):
        """Richtet die gesamte GUI ein"""
        self._setup_header()
        self._setup_main_content()
        self._setup_statusbar()
    
    def _setup_header(self):
        """Richtet den Header-Bereich ein"""
        header = tk.Frame(self.root, bg=ColorScheme.DARK, height=60)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        
        # Titel
        title_frame = tk.Frame(header, bg=ColorScheme.DARK)
        title_frame.pack(side=tk.LEFT, padx=20)
        
        tk.Label(
            title_frame,
            text="ðŸ”§",
            font=('Segoe UI', 24),
            bg=ColorScheme.DARK,
            fg='white'
        ).pack(side=tk.LEFT, padx=(0, 10))
        
        tk.Label(
            title_frame,
            text="Diagnose Tool PRO",
            font=('Segoe UI', 18, 'bold'),
            bg=ColorScheme.DARK,
            fg='white'
        ).pack(side=tk.LEFT)
        
        tk.Label(
            title_frame,
            text="v2.1.0",
            font=('Segoe UI', 9),
            bg=ColorScheme.DARK,
            fg=ColorScheme.GRAY
        ).pack(side=tk.LEFT, padx=(10, 0))
        
        # Status
        self.header_status = tk.Label(
            header,
            text="ðŸŸ¢ Bereit",
            font=('Segoe UI', 10),
            bg=ColorScheme.DARK,
            fg=ColorScheme.SUCCESS
        )
        self.header_status.pack(side=tk.RIGHT, padx=20)
    
    def _setup_main_content(self):
        """Richtet den Hauptinhalt ein"""
        main_container = tk.Frame(self.root, bg='#f0f0f0')
        main_container.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
        
        # Linker Panel (35%)
        left_frame = tk.Frame(main_container, bg='white', relief=tk.RAISED, bd=2)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        # Rechter Panel (65%)
        right_frame = tk.Frame(main_container, bg='white', relief=tk.RAISED, bd=2)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        self._setup_left_panel(left_frame)
        self._setup_right_panel(right_frame)
    
    def _setup_left_panel(self, parent):
        """Richtet den linken Panel ein"""
        # Scrollbar Container
        canvas = tk.Canvas(parent, bg='white', highlightthickness=0)
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg='white')
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        content = tk.Frame(scrollable_frame, bg='white', padx=15, pady=15)
        content.pack(fill=tk.BOTH, expand=True)
        
        # Willkommen
        self._create_welcome_section(content)
        ttk.Separator(content, orient='horizontal').pack(fill=tk.X, pady=(0, 15))
        
        # Optionen
        self._create_options_section(content)
        
        # Aktionen
        self._create_actions_section(content)
    
    def _create_welcome_section(self, parent):
        """Erstellt den Willkommensbereich"""
        welcome = tk.Frame(parent, bg='white')
        welcome.pack(fill=tk.X, pady=(0, 15))
        
        tk.Label(
            welcome,
            text="ðŸ”§ Diagnose Tool PRO",
            font=('Segoe UI', 16, 'bold'),
            bg='white',
            fg=ColorScheme.PRIMARY
        ).pack(anchor=tk.W)
        
        tk.Label(
            welcome,
            text="Professionelle Systemdiagnose",
            font=('Segoe UI', 9),
            bg='white',
            fg=ColorScheme.GRAY
        ).pack(anchor=tk.W, pady=(2, 0))
    
    def _create_options_section(self, parent):
        """Erstellt die Optionen-Section"""
        options_card = tk.Frame(parent, bg='white', relief=tk.RAISED, bd=1)
        options_card.pack(fill=tk.X, pady=(0, 15))
        
        # Header
        header = tk.Frame(options_card, bg=ColorScheme.CARD_HEADER, height=35)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        
        tk.Label(
            header,
            text="âš™ï¸ Diagnose-Optionen",
            font=('Segoe UI', 10, 'bold'),
            bg=ColorScheme.CARD_HEADER,
            fg=ColorScheme.DARK,
            padx=10
        ).pack(side=tk.LEFT)
        
        # Content
        content = tk.Frame(options_card, bg='white', padx=15, pady=15)
        content.pack(fill=tk.X)
        
        # Optionen-Variablen
        self.options = {
            'system_info': tk.BooleanVar(value=True),
            'processes': tk.BooleanVar(value=True),
            'resources': tk.BooleanVar(value=True),
            'network': tk.BooleanVar(value=True),
            'performance': tk.BooleanVar(value=True),
        }
        
        # Checkboxen
        for label, var in self.options.items():
            tk.Checkbutton(
                content,
                text=f"ðŸ“Š {label.replace('_', ' ').title()}",
                variable=var,
                font=('Segoe UI', 9),
                bg='white',
                fg=ColorScheme.DARK
            ).pack(fill=tk.X, pady=2)
    
    def _create_actions_section(self, parent):
        """Erstellt die Aktionen-Section"""
        actions_card = tk.Frame(parent, bg='white', relief=tk.RAISED, bd=1)
        actions_card.pack(fill=tk.X, pady=(0, 10))
        
        # Header
        header = tk.Frame(actions_card, bg=ColorScheme.CARD_HEADER, height=35)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        
        tk.Label(
            header,
            text="ðŸš€ Aktionen",
            font=('Segoe UI', 10, 'bold'),
            bg=ColorScheme.CARD_HEADER,
            fg=ColorScheme.DARK,
            padx=10
        ).pack(side=tk.LEFT)
        
        # Content
        content = tk.Frame(actions_card, bg='white', padx=15, pady=15)
        content.pack(fill=tk.X)
        
        # Haupt-Buttons
        self.start_btn = tk.Button(
            content,
            text="ðŸ” Diagnose starten",
            font=('Segoe UI', 10, 'bold'),
            bg=ColorScheme.SUCCESS,
            fg='white',
            padx=20,
            pady=8,
            command=self._start_diagnosis
        )
        self.start_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.stop_btn = tk.Button(
            content,
            text="â¸ï¸ Stoppen",
            font=('Segoe UI', 10),
            bg=ColorScheme.WARNING,
            fg='white',
            padx=20,
            pady=8,
            command=self._stop_diagnosis,
            state=tk.DISABLED
        )
        self.stop_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        reset_btn = tk.Button(
            content,
            text="ðŸ”„ ZurÃ¼cksetzen",
            font=('Segoe UI', 10),
            bg=ColorScheme.INFO,
            fg='white',
            padx=20,
            pady=8,
            command=self._reset_ui
        )
        reset_btn.pack(side=tk.LEFT)
        
        # SekundÃ¤re Buttons
        secondary = tk.Frame(actions_card, bg='white', padx=15, pady=10)
        secondary.pack(fill=tk.X)
        
        buttons = [
            ("ðŸ“¤ Exportieren", self._export_results, ColorScheme.PRIMARY),
            ("ðŸ’¾ Speichern", self._save_results, ColorScheme.INFO),
            ("ðŸ“‹ Kopieren", self._copy_results, ColorScheme.SUCCESS),
        ]
        
        for text, command, color in buttons:
            tk.Button(
                secondary,
                text=text,
                font=('Segoe UI', 9),
                bg=color,
                fg='white',
                padx=12,
                pady=4,
                command=command
            ).pack(side=tk.LEFT, padx=(0, 8))
    
    def _setup_right_panel(self, parent):
        """Richtet den rechten Panel (Ergebnisse) ein"""
        notebook = ttk.Notebook(parent)
        notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Ergebnisse-Tab
        results_tab = tk.Frame(notebook, bg='white')
        notebook.add(results_tab, text="ðŸ“Š Ergebnisse")
        
        text_frame = tk.Frame(results_tab, bg='white')
        text_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        scrollbar = tk.Scrollbar(text_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.results_text = tk.Text(
            text_frame,
            wrap=tk.WORD,
            font=('Consolas', 10),
            bg='white',
            fg=ColorScheme.TEXT,
            yscrollcommand=scrollbar.set,
            padx=10,
            pady=10
        )
        self.results_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.results_text.yview)
        
        # Verlauf-Tab
        history_tab = tk.Frame(notebook, bg='white')
        notebook.add(history_tab, text="ðŸ“œ Verlauf")
        
        history_text = scrolledtext.ScrolledText(
            history_tab,
            wrap=tk.WORD,
            font=('Consolas', 9),
            bg='white',
            fg=ColorScheme.TEXT,
            padx=10,
            pady=10
        )
        history_text.pack(fill=tk.BOTH, expand=True)
        
        for entry in self.history_manager.get_recent(20):
            history_text.insert(
                tk.END,
                f"{entry.get('timestamp', '')}: {entry.get('target', 'lokal')}\n"
            )
    
    def _setup_statusbar(self):
        """Richtet die Statusleiste ein"""
        self.status_bar = tk.Frame(self.root, bg=ColorScheme.DARK, height=30)
        self.status_bar.pack(fill=tk.X, side=tk.BOTTOM)
        self.status_bar.pack_propagate(False)
        
        self.status_var = tk.StringVar(value="ðŸŸ¢ Bereit")
        
        tk.Label(
            self.status_bar,
            textvariable=self.status_var,
            font=('Segoe UI', 9),
            bg=ColorScheme.DARK,
            fg='white'
        ).pack(side=tk.LEFT, padx=10)
        
        system_info = f"{platform.system()} {platform.release()}"
        tk.Label(
            self.status_bar,
            text=system_info,
            font=('Segoe UI', 8),
            bg=ColorScheme.DARK,
            fg=ColorScheme.GRAY
        ).pack(side=tk.RIGHT, padx=10)
    
    def _start_diagnosis(self):
        """Startet die Diagnose"""
        if self.diagnosis_manager.running:
            messagebox.showwarning("Warnung", "Diagnose lÃ¤uft bereits!")
            return
        
        selected = any(var.get() for var in self.options.values())
        if not selected:
            messagebox.showwarning(
                "Warnung",
                "Bitte wÃ¤hlen Sie mindestens eine Option aus!"
            )
            return
        
        self.status_var.set("ðŸ” Diagnose wird durchgefÃ¼hrt...")
        self.header_status.config(text="ðŸ” LÃ¤uft", fg=ColorScheme.WARNING)
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        
        self.results_text.delete(1.0, tk.END)
        self.results_text.insert(tk.END, "Diagnose wird gestartet...\n")
        
        self.diagnosis_thread = threading.Thread(
            target=self._perform_diagnosis,
            daemon=True
        )
        self.diagnosis_thread.start()
    
    def _perform_diagnosis(self):
        """FÃ¼hrt die Diagnose durch"""
        try:
            options = {key: var.get() for key, var in self.options.items()}
            results = self.diagnosis_manager.run_diagnosis(options)
            self.root.after(0, self._update_results, results)
        except Exception as e:
            error = f"Fehler: {str(e)}\n\n{traceback.format_exc()}"
            self.root.after(0, self._update_results, error)
    
    def _update_results(self, results: str):
        """Aktualisiert die Ergebnisanzeige"""
        self.results_text.delete(1.0, tk.END)
        self.results_text.insert(tk.END, results)
        
        self.status_var.set("âœ… Diagnose abgeschlossen")
        self.header_status.config(text="âœ… Fertig", fg=ColorScheme.SUCCESS)
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        
        # Verlauf aktualisieren
        entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "target": "lokal",
            "status": "success"
        }
        self.history_manager.add_entry(entry)
        
        messagebox.showinfo("Erfolg", "Diagnose abgeschlossen!")
    
    def _stop_diagnosis(self):
        """Stoppt die Diagnose"""
        self.diagnosis_manager.can_stop()
        self.status_var.set("â¸ï¸ Gestoppt")
        self.header_status.config(text="â¸ï¸ Gestoppt", fg=ColorScheme.DANGER)
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
    
    def _reset_ui(self):
        """Setzt die UI zurÃ¼ck"""
        self.results_text.delete(1.0, tk.END)
        self.status_var.set("ðŸŸ¢ Bereit")
        self.header_status.config(text="ðŸŸ¢ Bereit", fg=ColorScheme.SUCCESS)
        
        for var in self.options.values():
            var.set(True)
        
        messagebox.showinfo("Info", "UI wurde zurÃ¼ckgesetzt.")
    
    def _export_results(self):
        """Exportiert die Ergebnisse"""
        try:
            filename = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[
                    ("Text Datei", "*.txt"),
                    ("Log Datei", "*.log"),
                ]
            )
            
            if filename:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(self.results_text.get(1.0, tk.END))
                
                messagebox.showinfo("Erfolg", f"Exportiert nach:\n{filename}")
        except Exception as e:
            messagebox.showerror("Fehler", f"Export fehlgeschlagen: {str(e)}")
    
    def _save_results(self):
        """Speichert die Ergebnisse"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"diagnose_reports/diagnose_{timestamp}.txt"
            
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(self.results_text.get(1.0, tk.END))
            
            messagebox.showinfo("Erfolg", f"Gespeichert unter:\n{filename}")
        except Exception as e:
            messagebox.showerror("Fehler", f"Speichern fehlgeschlagen: {str(e)}")
    
    def _copy_results(self):
        """Kopiert Ergebnisse in Zwischenablage"""
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(self.results_text.get(1.0, tk.END))
            messagebox.showinfo("Erfolg", "In Zwischenablage kopiert!")
        except Exception as e:
            messagebox.showerror("Fehler", f"Kopieren fehlgeschlagen: {str(e)}")
    
    def _on_closing(self):
        """Wird aufgerufen beim SchlieÃŸen"""
        if messagebox.askyesno("Beenden", "Wirklich beenden?"):
            self.settings_manager.save()
            self.root.destroy()
    
    def run(self):
        """Startet die Hauptloop"""
        self.root.mainloop()


# ============================================================================
# ENTRY POINT
# ============================================================================
if __name__ == "__main__":
    app = DiagnoseTool()
    app.run()
