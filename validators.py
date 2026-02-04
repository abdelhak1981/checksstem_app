"""
Validators - Validierungslogik für DiagnoseTool
Enthält Validierungen und Sicherheitsprüfungen
"""

import re
import socket
import subprocess
import platform
from typing import Tuple, Optional, Dict


class ValidationError(Exception):
    """Custom Exception für Validierungsfehler"""


class InputValidator:
    """Validiert Eingaben"""
    
    @staticmethod
    def validate_ip_address(ip: str) -> bool:
        """Validiert eine IP-Adresse"""
        pattern = r'^(\d{1,3}\.){3}\d{1,3}$'
        if not re.match(pattern, ip):
            return False
        
        parts = ip.split('.')
        return all(0 <= int(part) <= 255 for part in parts)
    
    @staticmethod
    def validate_hostname(hostname: str) -> bool:
        """Validiert einen Hostnamen"""
        if len(hostname) > 255:
            return False
        
        pattern = r'^[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?)*$'
        return re.match(pattern, hostname) is not None
    
    @staticmethod
    def validate_port(port: str) -> bool:
        """Validiert einen Port"""
        try:
            port_int = int(port)
            return 1 <= port_int <= 65535
        except ValueError:
            return False
    
    @staticmethod
    def validate_path(path: str) -> bool:
        """Validiert einen Dateipfad"""
        import os
        return os.path.isdir(path)


class NetworkValidator:
    """Validiert Netzwerk-Verbindungen"""
    
    @staticmethod
    def check_host_reachable(host: str, timeout: int = 5) -> Tuple[bool, Optional[str]]:
        """Prüft ob ein Host erreichbar ist"""
        try:
            param = "-n" if platform.system().lower() == "windows" else "-c"
            command = ["ping", param, "1", host]
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False
            )
            
            if result.returncode == 0:
                return True, "Host erreichbar"
            else:
                return False, "Host nicht erreichbar"
        except subprocess.TimeoutExpired:
            return False, "Timeout beim Ping"
        except (OSError, socket.error):
            return False, "Fehler beim Ping"
    
    @staticmethod
    def check_port_open(host: str, port: int, timeout: int = 5) -> Tuple[bool, Optional[str]]:
        """Prüft ob ein Port offen ist"""
        try:
            socket.create_connection((host, port), timeout=timeout)
            return True, f"Port {port} offen"
        except socket.timeout:
            return False, "Port-Check Timeout"
        except (socket.error, OSError):
            return False, f"Port {port} geschlossen oder Fehler"


class SecurityValidator:
    """Validiert Sicherheitsaspekte"""
    
    @staticmethod
    def validate_password_strength(password: str) -> Tuple[bool, str]:
        """Validiert die Passwort-Stärke"""
        errors = []
        
        if len(password) < 8:
            errors.append("Mindestens 8 Zeichen erforderlich")
        
        if not re.search(r'[A-Z]', password):
            errors.append("Großbuchstabe erforderlich")
        
        if not re.search(r'[a-z]', password):
            errors.append("Kleinbuchstabe erforderlich")
        
        if not re.search(r'\d', password):
            errors.append("Ziffer erforderlich")
        
        if errors:
            return False, "; ".join(errors)
        
        return True, "Passwort ist stark"
    
    @staticmethod
    def validate_admin_privileges() -> bool:
        """Prüft ob Admin-Rechte vorhanden sind"""
        if platform.system() == "Windows":
            import ctypes
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        else:
            try:
                import os as os_module
                return hasattr(os_module, 'geteuid') and os_module.geteuid() == 0
            except (AttributeError, OSError):
                return False


# ============================================================================
# ERGEBNIS-VALIDIERUNG
# ============================================================================
class ResultValidator:
    """Validiert Diagnoseergebnisse"""
    
    @staticmethod
    def validate_system_resources() -> Tuple[bool, Dict]:
        """Validiert System-Ressourcen"""
        import psutil
        
        warnings = []
        info = {}
        
        # CPU Check
        cpu = psutil.cpu_percent(interval=1)
        info['cpu'] = cpu
        if cpu > 80:
            warnings.append(f"CPU-Auslastung hoch: {cpu}%")
        
        # Memory Check
        memory = psutil.virtual_memory()
        info['memory_percent'] = memory.percent
        if memory.percent > 80:
            warnings.append(f"RAM-Auslastung hoch: {memory.percent}%")
        
        # Disk Check
        try:
            disk = psutil.disk_usage('/')
            info['disk_percent'] = disk.percent
            if disk.percent > 90:
                warnings.append(f"Festplatte fast voll: {disk.percent}%")
        except (OSError, AttributeError):
            pass


class ConfigValidator:
    """Validiert Konfiguration"""
    
    @staticmethod
    def validate_settings(settings: dict) -> Tuple[bool, list]:
        """Validiert Einstellungsdatei"""
        errors = []
        
        required_keys = ['theme', 'auto_save', 'notifications']
        for key in required_keys:
            if key not in settings:
                errors.append(f"Fehlendes Feld: {key}")
        
        return len(errors) == 0, errors
