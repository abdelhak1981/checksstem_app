"""
Remote Diagnostics - Ferndiagnose für Remote-Systeme
Unterstützt: PowerShell Remoting, WMI, SSH
"""

import subprocess
import socket
import logging
from typing import Dict, Optional, Tuple, List
from dataclasses import dataclass
from enum import Enum
import json

logger = logging.getLogger(__name__)


class ConnectionType(Enum):
    """Verbindungstypen für Remote-Diagnose"""
    POWERSHELL_REMOTING = "PowerShell Remoting"
    WMI = "WMI"
    SSH = "SSH"
    RDP = "RDP"


@dataclass
class RemoteCredentials:
    """Anmeldedaten für Remote-Verbindung"""
    hostname: str
    username: str
    password: str
    port: Optional[int] = None
    domain: Optional[str] = None
    
    def __repr__(self):
        return f"RemoteCredentials(hostname={self.hostname}, username={self.username}, domain={self.domain})"


class RemoteConnectionManager:
    """Verwaltet Remote-Verbindungen zu Zielsystemen"""
    
    def __init__(self):
        self.active_connections: Dict[str, dict] = {}
        self.connection_history: List[dict] = []
    
    def test_connection(self, credentials: RemoteCredentials, conn_type: ConnectionType) -> Tuple[bool, str]:
        """Testet ob eine Verbindung möglich ist"""
        try:
            if conn_type == ConnectionType.POWERSHELL_REMOTING:
                return self._test_powershell_remoting(credentials)
            elif conn_type == ConnectionType.WMI:
                return self._test_wmi_connection(credentials)
            elif conn_type == ConnectionType.SSH:
                return self._test_ssh_connection(credentials)
            elif conn_type == ConnectionType.RDP:
                return self._test_rdp_port(credentials)
            else:
                return False, "Unbekannter Verbindungstyp"
        except Exception as e:
            logger.error("Verbindungstest fehlgeschlagen: %s", str(e))
            return False, f"Fehler: {str(e)}"
    
    def _test_powershell_remoting(self, credentials: RemoteCredentials) -> Tuple[bool, str]:
        """Testet PowerShell Remoting Verbindung"""
        try:
            # Test WinRM Port 5985 (HTTP) oder 5986 (HTTPS)
            port = credentials.port or 5985
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            result = sock.connect_ex((credentials.hostname, port))
            sock.close()
            
            if result == 0:
                # Versuche Test-Verbindung
                ps_command = f"""
                $password = ConvertTo-SecureString '{credentials.password}' -AsPlainText -Force
                $cred = New-Object System.Management.Automation.PSCredential ('{credentials.username}', $password)
                Test-WSMan -ComputerName {credentials.hostname} -Credential $cred -ErrorAction Stop
                """
                
                result = subprocess.run(
                    ["powershell", "-Command", ps_command],
                    capture_output=True,
                    timeout=10,
                    check=False
                )
                
                if result.returncode == 0:
                    return True, f"PowerShell Remoting erfolgreich auf Port {port}"
                else:
                    return False, f"Authentifizierung fehlgeschlagen: {result.stderr.decode('utf-8', errors='ignore')}"
            else:
                return False, f"WinRM Port {port} nicht erreichbar"
                
        except socket.timeout:
            return False, "Verbindungs-Timeout"
        except subprocess.TimeoutExpired:
            return False, "PowerShell-Befehl Timeout"
        except Exception as e:
            return False, f"Fehler: {str(e)}"
    
    def _test_wmi_connection(self, credentials: RemoteCredentials) -> Tuple[bool, str]:
        """Testet WMI-Verbindung"""
        try:
            # WMI verwendet Port 135 (RPC)
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            result = sock.connect_ex((credentials.hostname, 135))
            sock.close()
            
            if result == 0:
                # Test WMI Query
                ps_command = f"""
                $password = ConvertTo-SecureString '{credentials.password}' -AsPlainText -Force
                $cred = New-Object System.Management.Automation.PSCredential ('{credentials.username}', $password)
                Get-WmiObject -Class Win32_OperatingSystem -ComputerName {credentials.hostname} -Credential $cred -ErrorAction Stop | Select-Object Caption
                """
                
                result = subprocess.run(
                    ["powershell", "-Command", ps_command],
                    capture_output=True,
                    timeout=15,
                    check=False
                )
                
                if result.returncode == 0:
                    return True, "WMI-Verbindung erfolgreich"
                else:
                    return False, f"WMI-Authentifizierung fehlgeschlagen"
            else:
                return False, "WMI Port 135 nicht erreichbar"
                
        except socket.timeout:
            return False, "Verbindungs-Timeout"
        except subprocess.TimeoutExpired:
            return False, "WMI-Query Timeout"
        except Exception as e:
            return False, f"Fehler: {str(e)}"
    
    def _test_ssh_connection(self, credentials: RemoteCredentials) -> Tuple[bool, str]:
        """Testet SSH-Verbindung"""
        try:
            port = credentials.port or 22
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            result = sock.connect_ex((credentials.hostname, port))
            sock.close()
            
            if result == 0:
                return True, f"SSH Port {port} erreichbar (Authentifizierung manuell prüfen)"
            else:
                return False, f"SSH Port {port} nicht erreichbar"
                
        except socket.timeout:
            return False, "Verbindungs-Timeout"
        except Exception as e:
            return False, f"Fehler: {str(e)}"
    
    def _test_rdp_port(self, credentials: RemoteCredentials) -> Tuple[bool, str]:
        """Testet RDP-Port"""
        try:
            port = credentials.port or 3389
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            result = sock.connect_ex((credentials.hostname, port))
            sock.close()
            
            if result == 0:
                return True, f"RDP Port {port} erreichbar"
            else:
                return False, f"RDP Port {port} nicht erreichbar"
                
        except socket.timeout:
            return False, "Verbindungs-Timeout"
        except Exception as e:
            return False, f"Fehler: {str(e)}"
    
    def connect(self, credentials: RemoteCredentials, conn_type: ConnectionType) -> Tuple[bool, str]:
        """Stellt Verbindung zu Remote-System her"""
        success, message = self.test_connection(credentials, conn_type)
        
        if success:
            conn_id = f"{credentials.hostname}_{conn_type.value}"
            self.active_connections[conn_id] = {
                'credentials': credentials,
                'type': conn_type,
                'status': 'connected'
            }
            
            # In Historie speichern
            self.connection_history.append({
                'hostname': credentials.hostname,
                'type': conn_type.value,
                'username': credentials.username,
                'timestamp': 'NOW',
                'success': True
            })
            
            logger.info("Verbindung hergestellt: %s via %s", credentials.hostname, conn_type.value)
            return True, f"Erfolgreich verbunden mit {credentials.hostname}"
        else:
            # Fehlgeschlagenen Versuch in Historie speichern
            self.connection_history.append({
                'hostname': credentials.hostname,
                'type': conn_type.value,
                'username': credentials.username,
                'timestamp': 'NOW',
                'success': False,
                'error': message
            })
            
            logger.warning("Verbindung fehlgeschlagen: %s - %s", credentials.hostname, message)
            return False, message
    
    def disconnect(self, hostname: str) -> bool:
        """Trennt Verbindung zu Remote-System"""
        connections_to_remove = [k for k in self.active_connections.keys() if k.startswith(hostname)]
        
        for conn_id in connections_to_remove:
            del self.active_connections[conn_id]
            logger.info("Verbindung getrennt: %s", conn_id)
        
        return len(connections_to_remove) > 0
    
    def get_active_connections(self) -> List[Dict]:
        """Gibt Liste aktiver Verbindungen zurück"""
        return [
            {
                'id': conn_id,
                'hostname': conn_data['credentials'].hostname,
                'type': conn_data['type'].value,
                'username': conn_data['credentials'].username,
                'status': conn_data['status']
            }
            for conn_id, conn_data in self.active_connections.items()
        ]


class RemoteSystemChecker:
    """Führt Diagnose auf Remote-Systemen durch"""
    
    def __init__(self, connection_manager: RemoteConnectionManager):
        self.connection_manager = connection_manager
    
    def get_remote_system_info(self, credentials: RemoteCredentials) -> Dict:
        """Sammelt System-Informationen von Remote-System"""
        try:
            ps_command = f"""
            $password = ConvertTo-SecureString '{credentials.password}' -AsPlainText -Force
            $cred = New-Object System.Management.Automation.PSCredential ('{credentials.username}', $password)
            
            Invoke-Command -ComputerName {credentials.hostname} -Credential $cred -ScriptBlock {{
                $os = Get-WmiObject Win32_OperatingSystem
                $cs = Get-WmiObject Win32_ComputerSystem
                $cpu = Get-WmiObject Win32_Processor | Select-Object -First 1
                
                [PSCustomObject]@{{
                    Hostname = $env:COMPUTERNAME
                    OS = $os.Caption
                    Version = $os.Version
                    Architecture = $os.OSArchitecture
                    LastBootTime = $os.ConvertToDateTime($os.LastBootUpTime)
                    TotalMemoryGB = [math]::Round($cs.TotalPhysicalMemory / 1GB, 2)
                    Manufacturer = $cs.Manufacturer
                    Model = $cs.Model
                    Processor = $cpu.Name
                    Cores = $cpu.NumberOfCores
                    LogicalProcessors = $cpu.NumberOfLogicalProcessors
                }}
            }} | ConvertTo-Json
            """
            
            result = subprocess.run(
                ["powershell", "-Command", ps_command],
                capture_output=True,
                timeout=30,
                check=False
            )
            
            if result.returncode == 0:
                output = result.stdout.decode('utf-8', errors='ignore')
                # JSON parsen
                try:
                    data = json.loads(output)
                    return {
                        'success': True,
                        'data': data
                    }
                except json.JSONDecodeError:
                    return {
                        'success': False,
                        'error': 'JSON-Parse-Fehler',
                        'raw_output': output
                    }
            else:
                error = result.stderr.decode('utf-8', errors='ignore')
                return {
                    'success': False,
                    'error': f'PowerShell-Fehler: {error}'
                }
                
        except subprocess.TimeoutExpired:
            return {'success': False, 'error': 'Timeout bei Remote-Abfrage'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_remote_processes(self, credentials: RemoteCredentials, top_n: int = 10) -> Dict:
        """Holt Top-Prozesse von Remote-System"""
        try:
            ps_command = f"""
            $password = ConvertTo-SecureString '{credentials.password}' -AsPlainText -Force
            $cred = New-Object System.Management.Automation.PSCredential ('{credentials.username}', $password)
            
            Invoke-Command -ComputerName {credentials.hostname} -Credential $cred -ScriptBlock {{
                Get-Process | Sort-Object CPU -Descending | Select-Object -First {top_n} Name, CPU, WorkingSet, Id | ConvertTo-Json
            }}
            """
            
            result = subprocess.run(
                ["powershell", "-Command", ps_command],
                capture_output=True,
                timeout=20,
                check=False
            )
            
            if result.returncode == 0:
                output = result.stdout.decode('utf-8', errors='ignore')
                try:
                    data = json.loads(output) if output.strip() else []
                    return {'success': True, 'processes': data if isinstance(data, list) else [data]}
                except json.JSONDecodeError:
                    return {'success': False, 'error': 'JSON-Parse-Fehler'}
            else:
                return {'success': False, 'error': result.stderr.decode('utf-8', errors='ignore')}
                
        except subprocess.TimeoutExpired:
            return {'success': False, 'error': 'Timeout'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_remote_services(self, credentials: RemoteCredentials, status_filter: Optional[str] = None) -> Dict:
        """Holt Service-Status von Remote-System"""
        try:
            filter_clause = f" | Where-Object {{$_.Status -eq '{status_filter}'}}" if status_filter else ""
            
            ps_command = f"""
            $password = ConvertTo-SecureString '{credentials.password}' -AsPlainText -Force
            $cred = New-Object System.Management.Automation.PSCredential ('{credentials.username}', $password)
            
            Invoke-Command -ComputerName {credentials.hostname} -Credential $cred -ScriptBlock {{
                Get-Service{filter_clause} | Select-Object Name, DisplayName, Status, StartType | ConvertTo-Json
            }}
            """
            
            result = subprocess.run(
                ["powershell", "-Command", ps_command],
                capture_output=True,
                timeout=30,
                check=False
            )
            
            if result.returncode == 0:
                output = result.stdout.decode('utf-8', errors='ignore')
                try:
                    data = json.loads(output) if output.strip() else []
                    return {'success': True, 'services': data if isinstance(data, list) else [data]}
                except json.JSONDecodeError:
                    return {'success': False, 'error': 'JSON-Parse-Fehler'}
            else:
                return {'success': False, 'error': result.stderr.decode('utf-8', errors='ignore')}
                
        except subprocess.TimeoutExpired:
            return {'success': False, 'error': 'Timeout'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def execute_remote_command(self, credentials: RemoteCredentials, command: str) -> Dict:
        """Führt beliebigen Befehl auf Remote-System aus"""
        try:
            ps_command = f"""
            $password = ConvertTo-SecureString '{credentials.password}' -AsPlainText -Force
            $cred = New-Object System.Management.Automation.PSCredential ('{credentials.username}', $password)
            
            Invoke-Command -ComputerName {credentials.hostname} -Credential $cred -ScriptBlock {{
                {command}
            }}
            """
            
            result = subprocess.run(
                ["powershell", "-Command", ps_command],
                capture_output=True,
                timeout=60,
                check=False
            )
            
            return {
                'success': result.returncode == 0,
                'output': result.stdout.decode('utf-8', errors='ignore'),
                'error': result.stderr.decode('utf-8', errors='ignore') if result.returncode != 0 else None
            }
            
        except subprocess.TimeoutExpired:
            return {'success': False, 'error': 'Command Timeout (60s)'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
