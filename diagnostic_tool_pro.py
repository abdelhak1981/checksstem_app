"""
Diagnose Tool PRO - Professional Enterprise Edition
Version: 3.0.0
Features: Remote Diagnostics, Event Log Analysis, Service Monitoring, Modern UI
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import os
import json
import threading
import logging
from datetime import datetime
from typing import Dict, List, Optional
import psutil

# Import neue Module
from remote_diagnostics import RemoteConnectionManager, RemoteSystemChecker, RemoteCredentials, ConnectionType
from event_log_analyzer import EventLogAnalyzer, EventLogType, EventLevel
from service_monitor import ServiceMonitor
from network_analyzer import NetworkAnalyzer
from security_analyzer import SecurityAnalyzer
from infrastructure_monitor import InfrastructureMonitor, BatchScanner
from utils import Config, FileManager, ReportGenerator, StringFormatter, SystemUtils
from validators import InputValidator, NetworkValidator, SecurityValidator

# Logging Setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ModernColors:
    """Moderne Farbpalette für Enterprise UI"""
    # Hauptfarben
    PRIMARY = "#2563eb"  # Blau
    PRIMARY_DARK = "#1e40af"
    PRIMARY_LIGHT = "#3b82f6"
    
    # Akzentfarben
    SUCCESS = "#10b981"  # Grün
    WARNING = "#f59e0b"  # Orange
    ERROR = "#ef4444"    # Rot
    INFO = "#3b82f6"     # Blau
    
    # Neutrale Farben
    BG_DARK = "#1e293b"
    BG_MEDIUM = "#334155"
    BG_LIGHT = "#f1f5f9"
    TEXT_DARK = "#0f172a"
    TEXT_LIGHT = "#f8fafc"
    TEXT_MUTED = "#64748b"
    
    # UI Elemente
    BORDER = "#e2e8f0"
    HOVER = "#f8fafc"
    SELECTED = "#dbeafe"


class ProfessionalToolbar(tk.Frame):
    """Professionelle Toolbar mit Icons und Aktionen"""
    
    def __init__(self, parent, app_ref):
        super().__init__(parent, bg=ModernColors.BG_DARK, height=60)
        self.app = app_ref
        self.pack_propagate(False)
        self._create_toolbar()
    
    def _create_toolbar(self):
        """Erstellt die Toolbar"""
        # Logo und Titel
        title_frame = tk.Frame(self, bg=ModernColors.BG_DARK)
        title_frame.pack(side=tk.LEFT, padx=20, pady=10)
        
        tk.Label(
            title_frame,
            text="⚡ Diagnose Tool PRO",
            font=("Segoe UI", 16, "bold"),
            bg=ModernColors.BG_DARK,
            fg=ModernColors.TEXT_LIGHT
        ).pack(side=tk.LEFT)
        
        tk.Label(
            title_frame,
            text="Enterprise Edition v3.0",
            font=("Segoe UI", 9),
            bg=ModernColors.BG_DARK,
            fg=ModernColors.TEXT_MUTED
        ).pack(side=tk.LEFT, padx=(10, 0))
        
        # Aktions-Buttons
        actions_frame = tk.Frame(self, bg=ModernColors.BG_DARK)
        actions_frame.pack(side=tk.RIGHT, padx=20, pady=10)
        
        buttons = [
            ("🔄 Refresh", self._refresh_data, ModernColors.INFO),
            ("📊 Export", self._export_report, ModernColors.SUCCESS),
            ("⚙️ Settings", self._open_settings, ModernColors.TEXT_MUTED),
            ("❓ Help", self._show_help, ModernColors.TEXT_MUTED)
        ]
        
        for text, command, color in buttons:
            btn = tk.Button(
                actions_frame,
                text=text,
                command=command,
                font=("Segoe UI", 9),
                bg=color,
                fg="white",
                relief=tk.FLAT,
                padx=15,
                pady=8,
                cursor="hand2"
            )
            btn.pack(side=tk.LEFT, padx=5)
            self._add_hover_effect(btn, color)
    
    def _add_hover_effect(self, button, original_color):
        """Fügt Hover-Effekt hinzu"""
        def on_enter(e):
            button['bg'] = self._darken_color(original_color)
        
        def on_leave(e):
            button['bg'] = original_color
        
        button.bind("<Enter>", on_enter)
        button.bind("<Leave>", on_leave)
    
    def _darken_color(self, color):
        """Macht eine Farbe dunkler"""
        # Einfache Implementierung
        return color  # Könnte verbessert werden
    
    def _refresh_data(self):
        """Aktualisiert alle Daten"""
        self.app.refresh_all_data()
    
    def _export_report(self):
        """Exportiert Report"""
        self.app.export_full_report()
    
    def _open_settings(self):
        """Öffnet Einstellungen"""
        messagebox.showinfo("Settings", "Settings-Dialog wird geöffnet...")
    
    def _show_help(self):
        """Zeigt Hilfe"""
        messagebox.showinfo("Help", "Hilfe-Dokumentation wird geöffnet...")


class DashboardTab(tk.Frame):
    """Dashboard-Übersicht mit wichtigsten Metriken"""
    
    def __init__(self, parent):
        super().__init__(parent, bg=ModernColors.BG_LIGHT)
        self._create_dashboard()
    
    def _create_dashboard(self):
        """Erstellt das Dashboard"""
        # Header
        header = tk.Frame(self, bg=ModernColors.BG_LIGHT)
        header.pack(fill=tk.X, padx=20, pady=(20, 10))
        
        tk.Label(
            header,
            text="📊 System Dashboard",
            font=("Segoe UI", 18, "bold"),
            bg=ModernColors.BG_LIGHT,
            fg=ModernColors.TEXT_DARK
        ).pack(anchor=tk.W)
        
        tk.Label(
            header,
            text="Echtzeitübersicht Ihres Systems",
            font=("Segoe UI", 10),
            bg=ModernColors.BG_LIGHT,
            fg=ModernColors.TEXT_MUTED
        ).pack(anchor=tk.W)
        
        # Metriken Container
        metrics_frame = tk.Frame(self, bg=ModernColors.BG_LIGHT)
        metrics_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Grid Layout für Metriken
        self._create_metric_cards(metrics_frame)
        
        # System Info Bereich
        info_frame = tk.Frame(self, bg=ModernColors.BG_LIGHT)
        info_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        self._create_system_info(info_frame)
    
    def _create_metric_cards(self, parent):
        """Erstellt Metrik-Karten"""
        # CPU Card
        cpu_card = self._create_card(parent, "💻 CPU Auslastung", f"{psutil.cpu_percent()}%", ModernColors.INFO)
        cpu_card.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        
        # Memory Card
        mem = psutil.virtual_memory()
        mem_card = self._create_card(parent, "🧠 Arbeitsspeicher", f"{mem.percent}%", ModernColors.SUCCESS)
        mem_card.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")
        
        # Disk Card
        disk = psutil.disk_usage('/')
        disk_card = self._create_card(parent, "💾 Festplatte", f"{disk.percent}%", ModernColors.WARNING)
        disk_card.grid(row=0, column=2, padx=10, pady=10, sticky="nsew")
        
        # Network Card
        net_card = self._create_card(parent, "🌐 Netzwerk", "Aktiv", ModernColors.PRIMARY)
        net_card.grid(row=0, column=3, padx=10, pady=10, sticky="nsew")
        
        # Grid Konfiguration
        for i in range(4):
            parent.columnconfigure(i, weight=1)
    
    def _create_card(self, parent, title, value, color):
        """Erstellt eine Metrik-Karte"""
        card = tk.Frame(parent, bg="white", relief=tk.RAISED, bd=1)
        
        # Titel
        tk.Label(
            card,
            text=title,
            font=("Segoe UI", 11),
            bg="white",
            fg=ModernColors.TEXT_MUTED
        ).pack(pady=(15, 5))
        
        # Wert
        tk.Label(
            card,
            text=value,
            font=("Segoe UI", 24, "bold"),
            bg="white",
            fg=color
        ).pack(pady=(5, 15))
        
        return card
    
    def _create_system_info(self, parent):
        """Erstellt System-Info-Bereich"""
        info_card = tk.Frame(parent, bg="white", relief=tk.RAISED, bd=1)
        info_card.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        tk.Label(
            info_card,
            text="💡 System-Informationen",
            font=("Segoe UI", 14, "bold"),
            bg="white",
            fg=ModernColors.TEXT_DARK
        ).pack(anchor=tk.W, padx=20, pady=(15, 10))
        
        # Text-Widget für Details
        self.info_text = scrolledtext.ScrolledText(
            info_card,
            font=("Consolas", 10),
            bg=ModernColors.BG_LIGHT,
            fg=ModernColors.TEXT_DARK,
            height=15,
            relief=tk.FLAT
        )
        self.info_text.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 15))
        
        self._update_system_info()
    
    def _update_system_info(self):
        """Aktualisiert System-Informationen"""
        self.info_text.delete("1.0", tk.END)
        
        info = SystemUtils.get_system_info_dict()
        
        info_text = f"""
🖥️  System: {info.get('system', 'Unknown')}
📦  Version: {info.get('release', 'Unknown')}
🏗️  Architektur: {info.get('architecture', 'Unknown')}
💻  Prozessor: {info.get('processor', 'Unknown')}
🌐  Hostname: {info.get('hostname', 'Unknown')}
🔗  IP-Adresse: {info.get('ip_address', 'Unknown')}

💾  RAM Gesamt: {StringFormatter.format_bytes(psutil.virtual_memory().total)}
📊  RAM Verfügbar: {StringFormatter.format_bytes(psutil.virtual_memory().available)}
💿  Festplatte Gesamt: {StringFormatter.format_bytes(psutil.disk_usage('/').total)}
📁  Festplatte Frei: {StringFormatter.format_bytes(psutil.disk_usage('/').free)}
        """
        
        self.info_text.insert("1.0", info_text.strip())
        self.info_text.config(state=tk.DISABLED)


class RemoteTab(tk.Frame):
    """Remote-Diagnose Tab"""
    
    def __init__(self, parent):
        super().__init__(parent, bg=ModernColors.BG_LIGHT)
        self.conn_manager = RemoteConnectionManager()
        self.remote_checker = RemoteSystemChecker(self.conn_manager)
        self._create_remote_tab()
    
    def _create_remote_tab(self):
        """Erstellt Remote-Tab"""
        # Header
        header = tk.Frame(self, bg=ModernColors.BG_LIGHT)
        header.pack(fill=tk.X, padx=20, pady=(20, 10))
        
        tk.Label(
            header,
            text="🌐 Remote-Diagnose",
            font=("Segoe UI", 18, "bold"),
            bg=ModernColors.BG_LIGHT,
            fg=ModernColors.TEXT_DARK
        ).pack(anchor=tk.W)
        
        tk.Label(
            header,
            text="Verbinden Sie sich mit Remote-Systemen für Ferndiagnose",
            font=("Segoe UI", 10),
            bg=ModernColors.BG_LIGHT,
            fg=ModernColors.TEXT_MUTED
        ).pack(anchor=tk.W)
        
        # Verbindungs-Formular
        form_frame = tk.LabelFrame(
            self,
            text="  Neue Verbindung  ",
            font=("Segoe UI", 11, "bold"),
            bg="white",
            fg=ModernColors.TEXT_DARK,
            padx=20,
            pady=20
        )
        form_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Formular-Felder
        self._create_connection_form(form_frame)
        
        # Aktive Verbindungen
        connections_frame = tk.LabelFrame(
            self,
            text="  Aktive Verbindungen  ",
            font=("Segoe UI", 11, "bold"),
            bg="white",
            fg=ModernColors.TEXT_DARK,
            padx=20,
            pady=20
        )
        connections_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        self._create_connections_list(connections_frame)
    
    def _create_connection_form(self, parent):
        """Erstellt Verbindungsformular"""
        # Hostname
        row1 = tk.Frame(parent, bg="white")
        row1.pack(fill=tk.X, pady=5)
        
        tk.Label(
            row1,
            text="Hostname/IP:",
            font=("Segoe UI", 10),
            bg="white",
            width=15,
            anchor=tk.W
        ).pack(side=tk.LEFT)
        
        self.hostname_entry = tk.Entry(row1, font=("Segoe UI", 10), width=30)
        self.hostname_entry.pack(side=tk.LEFT, padx=5)
        
        # Username
        row2 = tk.Frame(parent, bg="white")
        row2.pack(fill=tk.X, pady=5)
        
        tk.Label(
            row2,
            text="Benutzername:",
            font=("Segoe UI", 10),
            bg="white",
            width=15,
            anchor=tk.W
        ).pack(side=tk.LEFT)
        
        self.username_entry = tk.Entry(row2, font=("Segoe UI", 10), width=30)
        self.username_entry.pack(side=tk.LEFT, padx=5)
        
        # Password
        row3 = tk.Frame(parent, bg="white")
        row3.pack(fill=tk.X, pady=5)
        
        tk.Label(
            row3,
            text="Passwort:",
            font=("Segoe UI", 10),
            bg="white",
            width=15,
            anchor=tk.W
        ).pack(side=tk.LEFT)
        
        self.password_entry = tk.Entry(row3, font=("Segoe UI", 10), width=30, show="*")
        self.password_entry.pack(side=tk.LEFT, padx=5)
        
        # Connection Type
        row4 = tk.Frame(parent, bg="white")
        row4.pack(fill=tk.X, pady=5)
        
        tk.Label(
            row4,
            text="Verbindungstyp:",
            font=("Segoe UI", 10),
            bg="white",
            width=15,
            anchor=tk.W
        ).pack(side=tk.LEFT)
        
        self.conn_type_var = tk.StringVar(value="PowerShell Remoting")
        conn_types = ["PowerShell Remoting", "WMI", "SSH", "RDP"]
        
        conn_menu = ttk.Combobox(
            row4,
            textvariable=self.conn_type_var,
            values=conn_types,
            state="readonly",
            font=("Segoe UI", 10),
            width=28
        )
        conn_menu.pack(side=tk.LEFT, padx=5)
        
        # Buttons
        btn_frame = tk.Frame(parent, bg="white")
        btn_frame.pack(fill=tk.X, pady=(15, 0))
        
        tk.Button(
            btn_frame,
            text="🔗 Verbinden",
            command=self._connect_remote,
            font=("Segoe UI", 10, "bold"),
            bg=ModernColors.SUCCESS,
            fg="white",
            relief=tk.FLAT,
            padx=20,
            pady=8,
            cursor="hand2"
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            btn_frame,
            text="🧪 Test",
            command=self._test_connection,
            font=("Segoe UI", 10),
            bg=ModernColors.INFO,
            fg="white",
            relief=tk.FLAT,
            padx=20,
            pady=8,
            cursor="hand2"
        ).pack(side=tk.LEFT, padx=5)
    
    def _create_connections_list(self, parent):
        """Erstellt Liste aktiver Verbindungen"""
        # Treeview für Verbindungen
        columns = ("Hostname", "Typ", "Benutzer", "Status")
        
        self.connections_tree = ttk.Treeview(
            parent,
            columns=columns,
            show="headings",
            height=10
        )
        
        for col in columns:
            self.connections_tree.heading(col, text=col)
            self.connections_tree.column(col, width=150)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(parent, orient=tk.VERTICAL, command=self.connections_tree.yview)
        self.connections_tree.configure(yscrollcommand=scrollbar.set)
        
        self.connections_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Aktions-Buttons
        btn_frame = tk.Frame(parent, bg="white")
        btn_frame.pack(fill=tk.X, pady=(10, 0))
        
        tk.Button(
            btn_frame,
            text="📊 Diagnose",
            command=self._diagnose_remote,
            font=("Segoe UI", 9),
            bg=ModernColors.PRIMARY,
            fg="white",
            relief=tk.FLAT,
            padx=15,
            pady=6
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            btn_frame,
            text="🔌 Trennen",
            command=self._disconnect_remote,
            font=("Segoe UI", 9),
            bg=ModernColors.ERROR,
            fg="white",
            relief=tk.FLAT,
            padx=15,
            pady=6
        ).pack(side=tk.LEFT, padx=5)
    
    def _connect_remote(self):
        """Stellt Remote-Verbindung her"""
        hostname = self.hostname_entry.get().strip()
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        conn_type_str = self.conn_type_var.get()
        
        if not all([hostname, username, password]):
            messagebox.showerror("Fehler", "Bitte alle Felder ausfüllen!")
            return
        
        # Validation
        if not InputValidator.validate_hostname(hostname):
            messagebox.showerror("Fehler", "Ungültiger Hostname/IP!")
            return
        
        # Connection Type mapping
        conn_type_map = {
            "PowerShell Remoting": ConnectionType.POWERSHELL_REMOTING,
            "WMI": ConnectionType.WMI,
            "SSH": ConnectionType.SSH,
            "RDP": ConnectionType.RDP
        }
        
        conn_type = conn_type_map[conn_type_str]
        
        credentials = RemoteCredentials(
            hostname=hostname,
            username=username,
            password=password
        )
        
        # Threading für Verbindungsaufbau
        def connect_thread():
            success, message = self.conn_manager.connect(credentials, conn_type)
            
            if success:
                messagebox.showinfo("Erfolg", message)
                self._refresh_connections_list()
                # Felder leeren
                self.hostname_entry.delete(0, tk.END)
                self.username_entry.delete(0, tk.END)
                self.password_entry.delete(0, tk.END)
            else:
                messagebox.showerror("Fehler", message)
        
        threading.Thread(target=connect_thread, daemon=True).start()
    
    def _test_connection(self):
        """Testet Verbindung"""
        hostname = self.hostname_entry.get().strip()
        username = self.hostname_entry.get().strip()
        password = self.password_entry.get()
        conn_type_str = self.conn_type_var.get()
        
        if not hostname:
            messagebox.showerror("Fehler", "Bitte Hostname eingeben!")
            return
        
        conn_type_map = {
            "PowerShell Remoting": ConnectionType.POWERSHELL_REMOTING,
            "WMI": ConnectionType.WMI,
            "SSH": ConnectionType.SSH,
            "RDP": ConnectionType.RDP
        }
        
        conn_type = conn_type_map[conn_type_str]
        
        credentials = RemoteCredentials(
            hostname=hostname,
            username=username or "test",
            password=password or "test"
        )
        
        def test_thread():
            success, message = self.conn_manager.test_connection(credentials, conn_type)
            
            if success:
                messagebox.showinfo("Test erfolgreich", message)
            else:
                messagebox.showwarning("Test fehlgeschlagen", message)
        
        threading.Thread(target=test_thread, daemon=True).start()
    
    def _refresh_connections_list(self):
        """Aktualisiert Verbindungsliste"""
        # Alle Einträge löschen
        for item in self.connections_tree.get_children():
            self.connections_tree.delete(item)
        
        # Neue Einträge hinzufügen
        connections = self.conn_manager.get_active_connections()
        
        for conn in connections:
            self.connections_tree.insert(
                "",
                tk.END,
                values=(
                    conn['hostname'],
                    conn['type'],
                    conn['username'],
                    conn['status']
                )
            )
    
    def _diagnose_remote(self):
        """Führt Remote-Diagnose durch"""
        selection = self.connections_tree.selection()
        if not selection:
            messagebox.showwarning("Warnung", "Bitte wählen Sie eine Verbindung aus!")
            return
        
        messagebox.showinfo("Remote-Diagnose", "Remote-Diagnose wird gestartet...")
    
    def _disconnect_remote(self):
        """Trennt Remote-Verbindung"""
        selection = self.connections_tree.selection()
        if not selection:
            messagebox.showwarning("Warnung", "Bitte wählen Sie eine Verbindung aus!")
            return
        
        item = self.connections_tree.item(selection[0])
        hostname = item['values'][0]
        
        self.conn_manager.disconnect(hostname)
        self._refresh_connections_list()
        
        messagebox.showinfo("Erfolg", f"Verbindung zu {hostname} getrennt")


class EventLogTab(tk.Frame):
    """Event Log Analyse Tab"""
    
    def __init__(self, parent):
        super().__init__(parent, bg=ModernColors.BG_LIGHT)
        self.event_analyzer = EventLogAnalyzer()
        self._create_eventlog_tab()
    
    def _create_eventlog_tab(self):
        """Erstellt Event Log Tab"""
        # Header
        header = tk.Frame(self, bg=ModernColors.BG_LIGHT)
        header.pack(fill=tk.X, padx=20, pady=(20, 10))
        
        tk.Label(
            header,
            text="📋 Event Log Analyse",
            font=("Segoe UI", 18, "bold"),
            bg=ModernColors.BG_LIGHT,
            fg=ModernColors.TEXT_DARK
        ).pack(anchor=tk.W)
        
        tk.Label(
            header,
            text="Analysieren Sie Windows Event Logs und finden Sie Probleme",
            font=("Segoe UI", 10),
            bg=ModernColors.BG_LIGHT,
            fg=ModernColors.TEXT_MUTED
        ).pack(anchor=tk.W)
        
        # Gesundheitsbericht
        health_frame = tk.LabelFrame(
            self,
            text="  System-Gesundheit  ",
            font=("Segoe UI", 11, "bold"),
            bg="white",
            padx=20,
            pady=20
        )
        health_frame.pack(fill=tk.X, padx=20, pady=10)
        
        self._create_health_display(health_frame)
        
        # Event Liste
        events_frame = tk.LabelFrame(
            self,
            text="  Kritische Events  ",
            font=("Segoe UI", 11, "bold"),
            bg="white",
            padx=20,
            pady=20
        )
        events_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        self._create_events_list(events_frame)
        
        # Analyse starten
        self._analyze_events()
    
    def _create_health_display(self, parent):
        """Erstellt Gesundheits-Anzeige"""
        self.health_score_label = tk.Label(
            parent,
            text="Analysiere...",
            font=("Segoe UI", 32, "bold"),
            bg="white"
        )
        self.health_score_label.pack(pady=10)
        
        self.health_status_label = tk.Label(
            parent,
            text="",
            font=("Segoe UI", 12),
            bg="white"
        )
        self.health_status_label.pack()
        
        # Zusammenfassung
        summary_frame = tk.Frame(parent, bg="white")
        summary_frame.pack(pady=15)
        
        self.summary_labels = {}
        summary_items = [
            ("critical", "🔴 Kritisch"),
            ("errors", "⚠️ Fehler"),
            ("services", "🔧 Services"),
            ("crashes", "💥 Crashes")
        ]
        
        for key, label in summary_items:
            frame = tk.Frame(summary_frame, bg="white")
            frame.pack(side=tk.LEFT, padx=15)
            
            tk.Label(
                frame,
                text=label,
                font=("Segoe UI", 9),
                bg="white",
                fg=ModernColors.TEXT_MUTED
            ).pack()
            
            value_label = tk.Label(
                frame,
                text="0",
                font=("Segoe UI", 16, "bold"),
                bg="white"
            )
            value_label.pack()
            
            self.summary_labels[key] = value_label
    
    def _create_events_list(self, parent):
        """Erstellt Event-Liste"""
        # Treeview
        columns = ("Zeit", "Level", "ID", "Quelle", "Lösung")
        
        self.events_tree = ttk.Treeview(
            parent,
            columns=columns,
            show="headings",
            height=15
        )
        
        widths = [150, 80, 60, 120, 300]
        for col, width in zip(columns, widths):
            self.events_tree.heading(col, text=col)
            self.events_tree.column(col, width=width)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(parent, orient=tk.VERTICAL, command=self.events_tree.yview)
        self.events_tree.configure(yscrollcommand=scrollbar.set)
        
        self.events_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def _analyze_events(self):
        """Analysiert Events"""
        def analyze_thread():
            report = self.event_analyzer.generate_health_report(hours=24)
            
            # Update GUI
            self.after(0, self._update_health_display, report)
        
        threading.Thread(target=analyze_thread, daemon=True).start()
    
    def _update_health_display(self, report):
        """Aktualisiert Gesundheits-Anzeige"""
        score = report['health_score']
        status = report['health_status']
        
        # Score-Farbe
        if score >= 80:
            color = ModernColors.SUCCESS
        elif score >= 60:
            color = ModernColors.INFO
        elif score >= 40:
            color = ModernColors.WARNING
        else:
            color = ModernColors.ERROR
        
        self.health_score_label.config(
            text=f"{score}/100",
            fg=color
        )
        
        self.health_status_label.config(
            text=report['status_text'],
            fg=color
        )
        
        # Zusammenfassung
        summary = report['summary']
        self.summary_labels['critical'].config(text=str(summary['critical_events']))
        self.summary_labels['errors'].config(text=str(summary['total_errors']))
        self.summary_labels['services'].config(text=str(summary['service_failures']))
        self.summary_labels['crashes'].config(text=str(summary['application_crashes']))
        
        # Events in Liste
        for item in self.events_tree.get_children():
            self.events_tree.delete(item)
        
        for event in report.get('critical_details', []):
            self.events_tree.insert(
                "",
                tk.END,
                values=(
                    event.get('time', '')[:19],
                    event.get('level', ''),
                    event.get('event_id', ''),
                    event.get('source', '')[:20],
                    event.get('solution', '')[:50]
                )
            )


class ServiceTab(tk.Frame):
    """Service-Monitor Tab"""
    
    def __init__(self, parent):
        super().__init__(parent, bg=ModernColors.BG_LIGHT)
        self.service_monitor = ServiceMonitor()
        self._create_service_tab()
    
    def _create_service_tab(self):
        """Erstellt Service Tab"""
        # Header
        header = tk.Frame(self, bg=ModernColors.BG_LIGHT)
        header.pack(fill=tk.X, padx=20, pady=(20, 10))
        
        tk.Label(
            header,
            text="⚙️ Service-Überwachung",
            font=("Segoe UI", 18, "bold"),
            bg=ModernColors.BG_LIGHT,
            fg=ModernColors.TEXT_DARK
        ).pack(anchor=tk.W)
        
        tk.Label(
            header,
            text="Verwalten und überwachen Sie Windows-Dienste",
            font=("Segoe UI", 10),
            bg=ModernColors.BG_LIGHT,
            fg=ModernColors.TEXT_MUTED
        ).pack(anchor=tk.W)
        
        # Filter und Aktionen
        control_frame = tk.Frame(self, bg=ModernColors.BG_LIGHT)
        control_frame.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Label(
            control_frame,
            text="Filter:",
            font=("Segoe UI", 10),
            bg=ModernColors.BG_LIGHT
        ).pack(side=tk.LEFT, padx=5)
        
        self.filter_var = tk.StringVar(value="Alle")
        filters = ["Alle", "Laufend", "Gestoppt", "Automatisch"]
        
        filter_menu = ttk.Combobox(
            control_frame,
            textvariable=self.filter_var,
            values=filters,
            state="readonly",
            width=15
        )
        filter_menu.pack(side=tk.LEFT, padx=5)
        filter_menu.bind("<<ComboboxSelected>>", lambda e: self._filter_services())
        
        tk.Button(
            control_frame,
            text="🔄 Aktualisieren",
            command=self._refresh_services,
            font=("Segoe UI", 9),
            bg=ModernColors.INFO,
            fg="white",
            relief=tk.FLAT,
            padx=15,
            pady=6
        ).pack(side=tk.LEFT, padx=5)
        
        # Service-Liste
        list_frame = tk.Frame(self, bg="white")
        list_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        self._create_services_list(list_frame)
        
        # Lade Services
        self._refresh_services()
    
    def _create_services_list(self, parent):
        """Erstellt Service-Liste"""
        columns = ("Name", "Anzeigename", "Status", "Starttyp")
        
        self.services_tree = ttk.Treeview(
            parent,
            columns=columns,
            show="headings",
            height=20
        )
        
        widths = [150, 300, 100, 120]
        for col, width in zip(columns, widths):
            self.services_tree.heading(col, text=col)
            self.services_tree.column(col, width=width)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(parent, orient=tk.VERTICAL, command=self.services_tree.yview)
        self.services_tree.configure(yscrollcommand=scrollbar.set)
        
        self.services_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Aktions-Buttons
        btn_frame = tk.Frame(parent, bg="white")
        btn_frame.pack(fill=tk.X, pady=(10, 0))
        
        tk.Button(
            btn_frame,
            text="▶️ Start",
            command=self._start_service,
            font=("Segoe UI", 9),
            bg=ModernColors.SUCCESS,
            fg="white",
            relief=tk.FLAT,
            padx=15,
            pady=6
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            btn_frame,
            text="⏹️ Stop",
            command=self._stop_service,
            font=("Segoe UI", 9),
            bg=ModernColors.ERROR,
            fg="white",
            relief=tk.FLAT,
            padx=15,
            pady=6
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            btn_frame,
            text="🔄 Restart",
            command=self._restart_service,
            font=("Segoe UI", 9),
            bg=ModernColors.WARNING,
            fg="white",
            relief=tk.FLAT,
            padx=15,
            pady=6
        ).pack(side=tk.LEFT, padx=5)
    
    def _refresh_services(self):
        """Lädt Services neu"""
        def load_thread():
            services = self.service_monitor.get_all_services(refresh=True)
            self.after(0, self._update_services_list, services)
        
        threading.Thread(target=load_thread, daemon=True).start()
    
    def _update_services_list(self, services):
        """Aktualisiert Service-Liste"""
        # Liste leeren
        for item in self.services_tree.get_children():
            self.services_tree.delete(item)
        
        # Filtern
        filter_value = self.filter_var.get()
        
        for service in services:
            if filter_value == "Laufend" and service.status != "Running":
                continue
            elif filter_value == "Gestoppt" and service.status != "Stopped":
                continue
            elif filter_value == "Automatisch" and "Automatic" not in service.start_type:
                continue
            
            self.services_tree.insert(
                "",
                tk.END,
                values=(
                    service.name,
                    service.display_name,
                    service.status,
                    service.start_type
                )
            )
    
    def _filter_services(self):
        """Filtert Services"""
        self._refresh_services()
    
    def _start_service(self):
        """Startet Service"""
        selection = self.services_tree.selection()
        if not selection:
            messagebox.showwarning("Warnung", "Bitte Service auswählen!")
            return
        
        item = self.services_tree.item(selection[0])
        service_name = item['values'][0]
        
        def start_thread():
            success, message = self.service_monitor.start_service(service_name)
            self.after(0, lambda: messagebox.showinfo("Start Service", message) if success else messagebox.showerror("Fehler", message))
            self.after(100, self._refresh_services)
        
        threading.Thread(target=start_thread, daemon=True).start()
    
    def _stop_service(self):
        """Stoppt Service"""
        selection = self.services_tree.selection()
        if not selection:
            messagebox.showwarning("Warnung", "Bitte Service auswählen!")
            return
        
        item = self.services_tree.item(selection[0])
        service_name = item['values'][0]
        
        def stop_thread():
            success, message = self.service_monitor.stop_service(service_name)
            self.after(0, lambda: messagebox.showinfo("Stop Service", message) if success else messagebox.showerror("Fehler", message))
            self.after(100, self._refresh_services)
        
        threading.Thread(target=stop_thread, daemon=True).start()
    
    def _restart_service(self):
        """Startet Service neu"""
        selection = self.services_tree.selection()
        if not selection:
            messagebox.showwarning("Warnung", "Bitte Service auswählen!")
            return
        
        item = self.services_tree.item(selection[0])
        service_name = item['values'][0]
        
        def restart_thread():
            success, message = self.service_monitor.restart_service(service_name)
            self.after(0, lambda: messagebox.showinfo("Restart Service", message) if success else messagebox.showerror("Fehler", message))
            self.after(100, self._refresh_services)
        
        threading.Thread(target=restart_thread, daemon=True).start()


class NetworkTab(tk.Frame):
    """Netzwerk & Internet Analyse Tab"""
    
    def __init__(self, parent):
        super().__init__(parent, bg=ModernColors.BG_LIGHT)
        self.network_analyzer = NetworkAnalyzer()
        self._create_network_tab()
    
    def _create_network_tab(self):
        """Erstellt Netzwerk-Tab"""
        # Header
        header = tk.Frame(self, bg=ModernColors.BG_LIGHT)
        header.pack(fill=tk.X, padx=20, pady=(20, 10))
        
        tk.Label(
            header,
            text="🌐 Netzwerk & Internet-Analyse",
            font=("Segoe UI", 18, "bold"),
            bg=ModernColors.BG_LIGHT,
            fg=ModernColors.TEXT_DARK
        ).pack(anchor=tk.W)
        
        tk.Label(
            header,
            text="Analysieren Sie Netzwerkverbindungen, Internet-Konnektivität und offene Ports",
            font=("Segoe UI", 10),
            bg=ModernColors.BG_LIGHT,
            fg=ModernColors.TEXT_MUTED
        ).pack(anchor=tk.W)
        
        # Status Cards
        status_frame = tk.Frame(self, bg=ModernColors.BG_LIGHT)
        status_frame.pack(fill=tk.X, padx=20, pady=10)
        
        self.internet_status_label = tk.Label(
            status_frame,
            text="Internet: Prüfe...",
            font=("Segoe UI", 14, "bold"),
            bg="white",
            fg=ModernColors.INFO,
            padx=20,
            pady=10
        )
        self.internet_status_label.pack(fill=tk.X)
        
        # Netzwerkinterfaces
        interfaces_frame = tk.LabelFrame(
            self,
            text="  Netzwerkadapter  ",
            font=("Segoe UI", 11, "bold"),
            bg="white",
            padx=20,
            pady=20
        )
        interfaces_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        self.interfaces_text = scrolledtext.ScrolledText(
            interfaces_frame,
            font=("Consolas", 9),
            height=15,
            bg=ModernColors.BG_LIGHT
        )
        self.interfaces_text.pack(fill=tk.BOTH, expand=True)
        
        # Buttons
        btn_frame = tk.Frame(self, bg=ModernColors.BG_LIGHT)
        btn_frame.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Button(
            btn_frame,
            text="🔄 Aktualisieren",
            command=self._refresh_network,
            font=("Segoe UI", 10),
            bg=ModernColors.INFO,
            fg="white",
            relief=tk.FLAT,
            padx=20,
            pady=8
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            btn_frame,
            text="📊 Vollständiger Bericht",
            command=self._show_full_report,
            font=("Segoe UI", 10),
            bg=ModernColors.SUCCESS,
            fg="white",
            relief=tk.FLAT,
            padx=20,
            pady=8
        ).pack(side=tk.LEFT, padx=5)
        
        # Initial load
        self._refresh_network()
    
    def _refresh_network(self):
        """Aktualisiert Netzwerk-Informationen"""
        def refresh_thread():
            # Internet-Test
            internet = self.network_analyzer.test_internet_connectivity()
            
            status_text = f"Internet: {internet['status']}"
            if internet['status'] == 'ONLINE':
                status_color = ModernColors.SUCCESS
                status_text += f" ✅ ({internet['reachable_hosts']}/{internet['total_hosts']} hosts, ~{internet['avg_response_time_ms']}ms)"
            elif internet['status'] == 'LIMITED':
                status_color = ModernColors.WARNING
                status_text += f" ⚠️ (Eingeschränkt)"
            else:
                status_color = ModernColors.ERROR
                status_text += f" ❌ (Offline)"
            
            self.after(0, lambda: self.internet_status_label.config(text=status_text, fg=status_color))
            
            # Interfaces
            interfaces = self.network_analyzer.get_network_interfaces()
            
            self.interfaces_text.delete("1.0", tk.END)
            
            for iface in interfaces:
                status_icon = "✅" if iface.status == "Up" else "❌"
                text = f"{status_icon} {iface.name}\n"
                text += f"   IP: {iface.ip_address}\n"
                text += f"   Gateway: {iface.default_gateway}\n"
                text += f"   DNS: {', '.join(iface.dns_servers[:2]) if iface.dns_servers else 'N/A'}\n"
                text += f"   Speed: {iface.speed}\n"
                text += f"   MAC: {iface.mac_address}\n\n"
                
                self.interfaces_text.insert(tk.END, text)
        
        threading.Thread(target=refresh_thread, daemon=True).start()
    
    def _show_full_report(self):
        """Zeigt vollständigen Netzwerk-Bericht"""
        def report_thread():
            report = self.network_analyzer.generate_network_report()
            
            report_text = f"""
=== NETZWERK-GESUNDHEITSBERICHT ===

Health Score: {report['network_health_score']}/100
Status: {report['status']}

Internet-Konnektivität: {report['internet_connectivity']['status']}
Durchschnittliche Latenz: {report['internet_connectivity']['avg_response_time_ms']}ms

Offene Ports: {report['open_ports_count']}

EMPFEHLUNGEN:
"""
            for rec in report['recommendations']:
                report_text += f"  {rec}\n"
            
            self.after(0, lambda: messagebox.showinfo("Netzwerk-Bericht", report_text))
        
        threading.Thread(target=report_thread, daemon=True).start()


class SecurityTab(tk.Frame):
    """Sicherheits-Analyse Tab (Firewall, BitLocker)"""
    
    def __init__(self, parent):
        super().__init__(parent, bg=ModernColors.BG_LIGHT)
        self.security_analyzer = SecurityAnalyzer()
        self._create_security_tab()
    
    def _create_security_tab(self):
        """Erstellt Sicherheits-Tab"""
        # Header
        header = tk.Frame(self, bg=ModernColors.BG_LIGHT)
        header.pack(fill=tk.X, padx=20, pady=(20, 10))
        
        tk.Label(
            header,
            text="🔒 Sicherheits-Analyse",
            font=("Segoe UI", 18, "bold"),
            bg=ModernColors.BG_LIGHT,
            fg=ModernColors.TEXT_DARK
        ).pack(anchor=tk.W)
        
        tk.Label(
            header,
            text="Windows Firewall, BitLocker, Defender und UAC-Status",
            font=("Segoe UI", 10),
            bg=ModernColors.BG_LIGHT,
            fg=ModernColors.TEXT_MUTED
        ).pack(anchor=tk.W)
        
        # Sicherheits-Score
        score_frame = tk.Frame(self, bg="white", relief=tk.RAISED, bd=1)
        score_frame.pack(fill=tk.X, padx=20, pady=10)
        
        self.security_score_label = tk.Label(
            score_frame,
            text="Analysiere...",
            font=("Segoe UI", 32, "bold"),
            bg="white",
            pady=15
        )
        self.security_score_label.pack()
        
        # Details in Notebook
        details_notebook = ttk.Notebook(self)
        details_notebook.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Firewall Tab
        firewall_frame = tk.Frame(details_notebook, bg="white")
        self.firewall_text = scrolledtext.ScrolledText(
            firewall_frame,
            font=("Consolas", 10),
            height=12,
            bg=ModernColors.BG_LIGHT
        )
        self.firewall_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        details_notebook.add(firewall_frame, text="🔥 Firewall")
        
        # BitLocker Tab
        bitlocker_frame = tk.Frame(details_notebook, bg="white")
        self.bitlocker_text = scrolledtext.ScrolledText(
            bitlocker_frame,
            font=("Consolas", 10),
            height=12,
            bg=ModernColors.BG_LIGHT
        )
        self.bitlocker_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        details_notebook.add(bitlocker_frame, text="🔐 BitLocker")
        
        # Defender Tab
        defender_frame = tk.Frame(details_notebook, bg="white")
        self.defender_text = scrolledtext.ScrolledText(
            defender_frame,
            font=("Consolas", 10),
            height=12,
            bg=ModernColors.BG_LIGHT
        )
        self.defender_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        details_notebook.add(defender_frame, text="🛡️ Defender")
        
        # Buttons
        btn_frame = tk.Frame(self, bg=ModernColors.BG_LIGHT)
        btn_frame.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Button(
            btn_frame,
            text="🔄 Aktualisieren",
            command=self._refresh_security,
            font=("Segoe UI", 10),
            bg=ModernColors.INFO,
            fg="white",
            relief=tk.FLAT,
            padx=20,
            pady=8
        ).pack(side=tk.LEFT, padx=5)
        
        # Initial load
        self._refresh_security()
    
    def _refresh_security(self):
        """Aktualisiert Sicherheits-Informationen"""
        def refresh_thread():
            report = self.security_analyzer.generate_security_report()
            
            # Score
            score = report['security_score']
            if score >= 80:
                color = ModernColors.SUCCESS
            elif score >= 60:
                color = ModernColors.INFO
            else:
                color = ModernColors.ERROR
            
            self.after(0, lambda: self.security_score_label.config(
                text=f"{score}/100 - {report['status_text']}",
                fg=color
            ))
            
            # Firewall
            fw = report['firewall']
            fw_text = "FIREWALL STATUS:\n\n"
            if fw.get('success'):
                for profile, data in fw['profiles'].items():
                    status_icon = "✅" if data['enabled'] else "❌"
                    fw_text += f"{status_icon} {profile}: {'Aktiviert' if data['enabled'] else 'Deaktiviert'}\n"
                    fw_text += f"   Inbound: {data['inbound_action']}\n"
                    fw_text += f"   Outbound: {data['outbound_action']}\n\n"
            else:
                fw_text += f"Fehler: {fw.get('error')}\n"
            
            self.firewall_text.delete("1.0", tk.END)
            self.firewall_text.insert("1.0", fw_text)
            
            # BitLocker
            bl = report['bitlocker']
            bl_text = "BITLOCKER STATUS:\n\n"
            bl_text += f"Verschlüsselte Laufwerke: {bl['encrypted_volumes']}/{bl['total_volumes']} ({bl['encryption_percentage']}%)\n\n"
            
            for vol in bl['volumes']:
                status_icon = "🔒" if vol['status'] == 'On' else "🔓"
                bl_text += f"{status_icon} {vol['drive']}: {vol['status']}\n"
                bl_text += f"   Verschlüsselung: {vol['encryption_percentage']}%\n"
                bl_text += f"   Methode: {vol['encryption_method']}\n\n"
            
            self.bitlocker_text.delete("1.0", tk.END)
            self.bitlocker_text.insert("1.0", bl_text)
            
            # Defender
            def_data = report['defender']
            def_text = "WINDOWS DEFENDER STATUS:\n\n"
            if def_data.get('success'):
                def_text += f"{'✅' if def_data['antivirus_enabled'] else '❌'} Antivirus: {'Aktiviert' if def_data['antivirus_enabled'] else 'Deaktiviert'}\n"
                def_text += f"{'✅' if def_data['realtime_protection'] else '❌'} Echtzeitschutz: {'Aktiviert' if def_data['realtime_protection'] else 'Deaktiviert'}\n"
                def_text += f"{'✅' if def_data['behavior_monitor'] else '❌'} Verhaltensüberwachung: {'Aktiviert' if def_data['behavior_monitor'] else 'Deaktiviert'}\n"
                def_text += f"\nSignaturen zuletzt aktualisiert: {def_data['signature_last_updated']}\n"
            else:
                def_text += f"Fehler: {def_data.get('error')}\n"
            
            self.defender_text.delete("1.0", tk.END)
            self.defender_text.insert("1.0", def_text)
        
        threading.Thread(target=refresh_thread, daemon=True).start()


class InfrastructureTab(tk.Frame):
    """Infrastruktur-Monitoring Tab (Load Balancer, Multi-System)"""
    
    def __init__(self, parent):
        super().__init__(parent, bg=ModernColors.BG_LIGHT)
        self.infra_monitor = InfrastructureMonitor()
        self.batch_scanner = BatchScanner()
        self._create_infrastructure_tab()
    
    def _create_infrastructure_tab(self):
        """Erstellt Infrastruktur-Tab"""
        # Header
        header = tk.Frame(self, bg=ModernColors.BG_LIGHT)
        header.pack(fill=tk.X, padx=20, pady=(20, 10))
        
        tk.Label(
            header,
            text="🏢 Infrastruktur-Monitoring",
            font=("Segoe UI", 18, "bold"),
            bg=ModernColors.BG_LIGHT,
            fg=ModernColors.TEXT_DARK
        ).pack(anchor=tk.W)
        
        tk.Label(
            header,
            text="Load Balancer, Server-Pools und Multi-System-Überwachung",
            font=("Segoe UI", 10),
            bg=ModernColors.BG_LIGHT,
            fg=ModernColors.TEXT_MUTED
        ).pack(anchor=tk.W)
        
        # Pool-Management
        pool_frame = tk.LabelFrame(
            self,
            text="  Server-Pool hinzufügen  ",
            font=("Segoe UI", 11, "bold"),
            bg="white",
            padx=20,
            pady=20
        )
        pool_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Pool Name
        row1 = tk.Frame(pool_frame, bg="white")
        row1.pack(fill=tk.X, pady=5)
        
        tk.Label(row1, text="Pool-Name:", font=("Segoe UI", 10), bg="white", width=15, anchor=tk.W).pack(side=tk.LEFT)
        self.pool_name_entry = tk.Entry(row1, font=("Segoe UI", 10), width=30)
        self.pool_name_entry.pack(side=tk.LEFT, padx=5)
        
        # Servers (Format: hostname,ip,port;hostname2,ip2,port2)
        row2 = tk.Frame(pool_frame, bg="white")
        row2.pack(fill=tk.X, pady=5)
        
        tk.Label(row2, text="Server (host,ip,port):", font=("Segoe UI", 10), bg="white", width=15, anchor=tk.W).pack(side=tk.LEFT)
        self.servers_entry = tk.Entry(row2, font=("Segoe UI", 10), width=50)
        self.servers_entry.pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            pool_frame,
            text="➕ Pool hinzufügen",
            command=self._add_pool,
            font=("Segoe UI", 10),
            bg=ModernColors.SUCCESS,
            fg="white",
            relief=tk.FLAT,
            padx=20,
            pady=6
        ).pack(pady=10)
        
        # Pool-Status
        status_frame = tk.LabelFrame(
            self,
            text="  Server-Pool Status  ",
            font=("Segoe UI", 11, "bold"),
            bg="white",
            padx=20,
            pady=20
        )
        status_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        self.pool_status_text = scrolledtext.ScrolledText(
            status_frame,
            font=("Consolas", 9),
            height=15,
            bg=ModernColors.BG_LIGHT
        )
        self.pool_status_text.pack(fill=tk.BOTH, expand=True)
        
        # Buttons
        btn_frame = tk.Frame(self, bg=ModernColors.BG_LIGHT)
        btn_frame.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Button(
            btn_frame,
            text="🔄 Alle Pools überwachen",
            command=self._monitor_all_pools,
            font=("Segoe UI", 10),
            bg=ModernColors.INFO,
            fg="white",
            relief=tk.FLAT,
            padx=20,
            pady=8
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            btn_frame,
            text="🔍 Batch-Scan",
            command=self._show_batch_scan_dialog,
            font=("Segoe UI", 10),
            bg=ModernColors.WARNING,
            fg="white",
            relief=tk.FLAT,
            padx=20,
            pady=8
        ).pack(side=tk.LEFT, padx=5)
    
    def _add_pool(self):
        """Fügt Server-Pool hinzu"""
        pool_name = self.pool_name_entry.get().strip()
        servers_str = self.servers_entry.get().strip()
        
        if not pool_name or not servers_str:
            messagebox.showerror("Fehler", "Bitte Pool-Name und Server angeben!")
            return
        
        try:
            # Parse servers (Format: host,ip,port;host2,ip2,port2)
            servers = []
            for server_str in servers_str.split(';'):
                parts = server_str.strip().split(',')
                if len(parts) == 3:
                    hostname, ip, port = parts
                    servers.append((hostname.strip(), ip.strip(), int(port.strip())))
            
            if not servers:
                raise ValueError("Keine gültigen Server gefunden")
            
            self.infra_monitor.add_server_pool(pool_name, servers)
            
            messagebox.showinfo("Erfolg", f"Pool '{pool_name}' mit {len(servers)} Servern hinzugefügt")
            
            # Felder leeren
            self.pool_name_entry.delete(0, tk.END)
            self.servers_entry.delete(0, tk.END)
            
        except Exception as e:
            messagebox.showerror("Fehler", f"Pool konnte nicht hinzugefügt werden:\n{str(e)}")
    
    def _monitor_all_pools(self):
        """Überwacht alle Pools"""
        def monitor_thread():
            result = self.infra_monitor.monitor_all_pools()
            
            output = "=== INFRASTRUKTUR-ÜBERSICHT ===\n\n"
            
            summary = result['summary']
            output += f"Gesamt: {summary['total_pools']} Pools, {summary['total_nodes']} Nodes\n"
            output += f"Status: {summary['status']} ({summary['overall_health_percentage']}% gesund)\n"
            output += f"Gesund: {summary['healthy_nodes']}, Degraded: {summary['degraded_nodes']}, Unhealthy: {summary['unhealthy_nodes']}\n\n"
            
            for pool_name, pool_data in result['pools'].items():
                if 'error' in pool_data:
                    output += f"❌ {pool_name}: {pool_data['error']}\n\n"
                else:
                    status_icon = "✅" if pool_data['pool_status'] == 'EXCELLENT' else "⚠️" if pool_data['pool_status'] == 'GOOD' else "❌"
                    output += f"{status_icon} {pool_name} ({pool_data['pool_status']})\n"
                    output += f"   Nodes: {pool_data['healthy_nodes']}/{pool_data['total_nodes']} gesund\n"
                    output += f"   Durchschn. Response: {pool_data['avg_response_time_ms']}ms\n"
                    output += f"   CPU: {pool_data['avg_cpu_usage']}%, RAM: {pool_data['avg_memory_usage']}%\n"
                    
                    if pool_data.get('recommendations'):
                        output += "   Empfehlungen:\n"
                        for rec in pool_data['recommendations'][:3]:
                            output += f"      {rec}\n"
                    output += "\n"
            
            self.pool_status_text.delete("1.0", tk.END)
            self.pool_status_text.insert("1.0", output)
        
        threading.Thread(target=monitor_thread, daemon=True).start()
    
    def _show_batch_scan_dialog(self):
        """Zeigt Batch-Scan Dialog"""
        messagebox.showinfo(
            "Batch-Scan", 
            "Batch-Scan-Funktionalität:\n\n"
            "Geben Sie mehrere Systeme im Format ein:\n"
            "hostname1,ip1;hostname2,ip2;...\n\n"
            "Diese Funktion wird in der nächsten Version vollständig implementiert."
        )


class DiagnoseToolPRO:
    """Hauptanwendung - Professional Enterprise Edition"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Diagnose Tool PRO - Enterprise Edition v3.0")
        self.root.geometry("1600x900")
        self.root.minsize(1400, 800)
        
        # Styles
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        self._setup_ui()
        
        logger.info("Diagnose Tool PRO v3.0 gestartet")
    
    def _setup_ui(self):
        """Erstellt UI"""
        # Toolbar
        self.toolbar = ProfessionalToolbar(self.root, self)
        self.toolbar.pack(fill=tk.X)
        
        # Main Content mit Tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Tabs erstellen
        self.dashboard_tab = DashboardTab(self.notebook)
        self.remote_tab = RemoteTab(self.notebook)
        self.eventlog_tab = EventLogTab(self.notebook)
        self.service_tab = ServiceTab(self.notebook)
        self.network_tab = NetworkTab(self.notebook)
        self.security_tab = SecurityTab(self.notebook)
        self.infrastructure_tab = InfrastructureTab(self.notebook)
        
        # Tabs hinzufügen
        self.notebook.add(self.dashboard_tab, text="  📊 Dashboard  ")
        self.notebook.add(self.remote_tab, text="  🌐 Remote-Diagnose  ")
        self.notebook.add(self.eventlog_tab, text="  📋 Event Logs  ")
        self.notebook.add(self.service_tab, text="  ⚙️ Services  ")
        self.notebook.add(self.network_tab, text="  🌐 Netzwerk & Internet  ")
        self.notebook.add(self.security_tab, text="  🔒 Sicherheit  ")
        self.notebook.add(self.infrastructure_tab, text="  🏢 Infrastruktur  ")
        
        # Statusbar
        self.statusbar = tk.Frame(self.root, bg=ModernColors.BG_DARK, height=30)
        self.statusbar.pack(fill=tk.X, side=tk.BOTTOM)
        self.statusbar.pack_propagate(False)
        
        self.status_label = tk.Label(
            self.statusbar,
            text="✅ Bereit",
            font=("Segoe UI", 9),
            bg=ModernColors.BG_DARK,
            fg=ModernColors.TEXT_LIGHT,
            anchor=tk.W,
            padx=20
        )
        self.status_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
    
    def refresh_all_data(self):
        """Aktualisiert alle Daten"""
        self.status_label.config(text="🔄 Aktualisiere Daten...")
        
        def refresh_thread():
            # Dashboard aktualisieren
            if hasattr(self.dashboard_tab, '_update_system_info'):
                self.dashboard_tab._update_system_info()
            
            # Event Log aktualisieren
            if hasattr(self.eventlog_tab, '_analyze_events'):
                self.eventlog_tab._analyze_events()
            
            # Services aktualisieren
            if hasattr(self.service_tab, '_refresh_services'):
                self.service_tab._refresh_services()
            
            self.after(0, lambda: self.status_label.config(text="✅ Aktualisierung abgeschlossen"))
        
        threading.Thread(target=refresh_thread, daemon=True).start()
    
    def export_full_report(self):
        """Exportiert kompletten Report"""
        filename = filedialog.asksaveasfilename(
            defaultextension=".html",
            filetypes=[("HTML Report", "*.html"), ("All Files", "*.*")]
        )
        
        if filename:
            try:
                # Report generieren (vereinfacht)
                report_data = {
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'system_info': SystemUtils.get_system_info_dict(),
                    'note': 'Vollständiger Export wird implementiert'
                }
                
                report_gen = ReportGenerator()
                html_report = report_gen.generate_html_report(report_data, 'Full System Report')
                
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(html_report)
                
                messagebox.showinfo("Export erfolgreich", f"Report gespeichert:\n{filename}")
                
            except Exception as e:
                messagebox.showerror("Export-Fehler", f"Fehler beim Export:\n{str(e)}")
    
    def after(self, ms, func):
        """Wrapper für root.after"""
        self.root.after(ms, func)


def main():
    """Haupteinstiegspunkt"""
    root = tk.Tk()
    app = DiagnoseToolPRO(root)
    root.mainloop()


if __name__ == "__main__":
    main()
