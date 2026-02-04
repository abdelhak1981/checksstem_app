"""
Service Monitor - Windows Service Überwachung und Management
"""

import subprocess
import json
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class ServiceStatus(Enum):
    """Service Status"""
    RUNNING = "Running"
    STOPPED = "Stopped"
    PAUSED = "Paused"
    START_PENDING = "StartPending"
    STOP_PENDING = "StopPending"


class ServiceStartType(Enum):
    """Service Start Typ"""
    AUTOMATIC = "Automatic"
    AUTOMATIC_DELAYED = "Automatic (Delayed Start)"
    MANUAL = "Manual"
    DISABLED = "Disabled"


@dataclass
class ServiceInfo:
    """Windows Service Information"""
    name: str
    display_name: str
    status: str
    start_type: str
    description: Optional[str] = None
    can_stop: bool = True
    can_pause: bool = False
    
    def to_dict(self) -> Dict:
        return {
            'name': self.name,
            'display_name': self.display_name,
            'status': self.status,
            'start_type': self.start_type,
            'description': self.description,
            'can_stop': self.can_stop,
            'can_pause': self.can_pause
        }


class ServiceMonitor:
    """Überwacht und verwaltet Windows Services"""
    
    # Kritische Windows Services die immer laufen sollten
    CRITICAL_SERVICES = {
        'EventLog': 'Windows Event Log',
        'Winmgmt': 'Windows Management Instrumentation',
        'RpcSs': 'Remote Procedure Call (RPC)',
        'DcomLaunch': 'DCOM Server Process Launcher',
        'SENS': 'System Event Notification Service',
        'Dhcp': 'DHCP Client',
        'Dnscache': 'DNS Client',
        'LanmanWorkstation': 'Workstation',
        'LanmanServer': 'Server',
        'W32Time': 'Windows Time',
        'Spooler': 'Print Spooler',
        'WSearch': 'Windows Search'
    }
    
    def __init__(self):
        self.service_cache = {}
    
    def get_all_services(self, refresh: bool = False) -> List[ServiceInfo]:
        """Holt alle Windows Services"""
        if not refresh and self.service_cache:
            return self.service_cache.get('all_services', [])
        
        try:
            ps_command = """
            Get-Service | ForEach-Object {
                $svc = $_
                $config = Get-WmiObject Win32_Service -Filter "Name='$($svc.Name)'" -ErrorAction SilentlyContinue
                
                [PSCustomObject]@{
                    Name = $svc.Name
                    DisplayName = $svc.DisplayName
                    Status = $svc.Status.ToString()
                    StartType = if($config) { $config.StartMode } else { 'Unknown' }
                    Description = if($config) { $config.Description } else { '' }
                    CanStop = $svc.CanStop
                    CanPauseAndContinue = $svc.CanPauseAndContinue
                }
            } | ConvertTo-Json
            """
            
            result = subprocess.run(
                ["powershell", "-Command", ps_command],
                capture_output=True,
                timeout=60,
                check=False
            )
            
            if result.returncode == 0:
                output = result.stdout.decode('utf-8', errors='ignore')
                try:
                    data = json.loads(output) if output.strip() else []
                    services_list = data if isinstance(data, list) else [data]
                    
                    services = []
                    for svc in services_list:
                        services.append(ServiceInfo(
                            name=svc.get('Name', ''),
                            display_name=svc.get('DisplayName', ''),
                            status=svc.get('Status', 'Unknown'),
                            start_type=svc.get('StartType', 'Unknown'),
                            description=svc.get('Description', ''),
                            can_stop=svc.get('CanStop', False),
                            can_pause=svc.get('CanPauseAndContinue', False)
                        ))
                    
                    # Cache speichern
                    self.service_cache['all_services'] = services
                    return services
                    
                except json.JSONDecodeError as e:
                    logger.error("JSON Parse Error: %s", str(e))
                    return []
            else:
                logger.error("PowerShell Error: %s", result.stderr.decode('utf-8', errors='ignore'))
                return []
                
        except subprocess.TimeoutExpired:
            logger.error("Service Query Timeout")
            return []
        except Exception as e:
            logger.error("Service Query Error: %s", str(e))
            return []
    
    def get_service_by_name(self, service_name: str) -> Optional[ServiceInfo]:
        """Holt einen bestimmten Service"""
        try:
            ps_command = f"""
            $svc = Get-Service -Name '{service_name}' -ErrorAction Stop
            $config = Get-WmiObject Win32_Service -Filter "Name='$($svc.Name)'" -ErrorAction SilentlyContinue
            
            [PSCustomObject]@{{
                Name = $svc.Name
                DisplayName = $svc.DisplayName
                Status = $svc.Status.ToString()
                StartType = if($config) {{ $config.StartMode }} else {{ 'Unknown' }}
                Description = if($config) {{ $config.Description }} else {{ '' }}
                CanStop = $svc.CanStop
                CanPauseAndContinue = $svc.CanPauseAndContinue
            }} | ConvertTo-Json
            """
            
            result = subprocess.run(
                ["powershell", "-Command", ps_command],
                capture_output=True,
                timeout=10,
                check=False
            )
            
            if result.returncode == 0:
                output = result.stdout.decode('utf-8', errors='ignore')
                data = json.loads(output)
                
                return ServiceInfo(
                    name=data.get('Name', ''),
                    display_name=data.get('DisplayName', ''),
                    status=data.get('Status', 'Unknown'),
                    start_type=data.get('StartType', 'Unknown'),
                    description=data.get('Description', ''),
                    can_stop=data.get('CanStop', False),
                    can_pause=data.get('CanPauseAndContinue', False)
                )
            else:
                return None
                
        except (subprocess.TimeoutExpired, json.JSONDecodeError, Exception) as e:
            logger.error("Error getting service %s: %s", service_name, str(e))
            return None
    
    def get_stopped_services(self) -> List[ServiceInfo]:
        """Holt alle gestoppten Services"""
        all_services = self.get_all_services()
        return [svc for svc in all_services if svc.status == 'Stopped']
    
    def get_running_services(self) -> List[ServiceInfo]:
        """Holt alle laufenden Services"""
        all_services = self.get_all_services()
        return [svc for svc in all_services if svc.status == 'Running']
    
    def check_critical_services(self) -> Dict:
        """Prüft ob kritische Services laufen"""
        all_services = self.get_all_services()
        service_dict = {svc.name: svc for svc in all_services}
        
        critical_status = {}
        issues = []
        
        for svc_name, svc_description in self.CRITICAL_SERVICES.items():
            service = service_dict.get(svc_name)
            
            if service:
                is_running = service.status == 'Running'
                critical_status[svc_name] = {
                    'description': svc_description,
                    'status': service.status,
                    'running': is_running,
                    'start_type': service.start_type
                }
                
                if not is_running:
                    issues.append({
                        'service': svc_name,
                        'description': svc_description,
                        'status': service.status,
                        'severity': 'HIGH',
                        'recommendation': f'Service {svc_description} sollte gestartet werden'
                    })
            else:
                critical_status[svc_name] = {
                    'description': svc_description,
                    'status': 'NOT_FOUND',
                    'running': False
                }
                issues.append({
                    'service': svc_name,
                    'description': svc_description,
                    'status': 'NOT_FOUND',
                    'severity': 'CRITICAL',
                    'recommendation': f'Service {svc_description} nicht gefunden - Windows-Installation prüfen'
                })
        
        return {
            'critical_services': critical_status,
            'issues': issues,
            'healthy': len(issues) == 0,
            'issues_count': len(issues)
        }
    
    def start_service(self, service_name: str) -> Tuple[bool, str]:
        """Startet einen Service"""
        try:
            ps_command = f"""
            Start-Service -Name '{service_name}' -ErrorAction Stop
            $svc = Get-Service -Name '{service_name}'
            
            [PSCustomObject]@{{
                Success = ($svc.Status -eq 'Running')
                Status = $svc.Status.ToString()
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
                data = json.loads(output)
                
                if data.get('Success'):
                    logger.info("Service %s erfolgreich gestartet", service_name)
                    return True, f"Service gestartet - Status: {data.get('Status')}"
                else:
                    return False, f"Service nicht gestartet - Status: {data.get('Status')}"
            else:
                error = result.stderr.decode('utf-8', errors='ignore')
                logger.error("Fehler beim Starten von %s: %s", service_name, error)
                return False, f"Fehler: {error}"
                
        except subprocess.TimeoutExpired:
            return False, "Timeout beim Starten des Service"
        except Exception as e:
            return False, f"Fehler: {str(e)}"
    
    def stop_service(self, service_name: str) -> Tuple[bool, str]:
        """Stoppt einen Service"""
        try:
            ps_command = f"""
            Stop-Service -Name '{service_name}' -Force -ErrorAction Stop
            $svc = Get-Service -Name '{service_name}'
            
            [PSCustomObject]@{{
                Success = ($svc.Status -eq 'Stopped')
                Status = $svc.Status.ToString()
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
                data = json.loads(output)
                
                if data.get('Success'):
                    logger.info("Service %s erfolgreich gestoppt", service_name)
                    return True, f"Service gestoppt - Status: {data.get('Status')}"
                else:
                    return False, f"Service nicht gestoppt - Status: {data.get('Status')}"
            else:
                error = result.stderr.decode('utf-8', errors='ignore')
                return False, f"Fehler: {error}"
                
        except subprocess.TimeoutExpired:
            return False, "Timeout beim Stoppen des Service"
        except Exception as e:
            return False, f"Fehler: {str(e)}"
    
    def restart_service(self, service_name: str) -> Tuple[bool, str]:
        """Startet einen Service neu"""
        try:
            ps_command = f"""
            Restart-Service -Name '{service_name}' -Force -ErrorAction Stop
            Start-Sleep -Seconds 2
            $svc = Get-Service -Name '{service_name}'
            
            [PSCustomObject]@{{
                Success = ($svc.Status -eq 'Running')
                Status = $svc.Status.ToString()
            }} | ConvertTo-Json
            """
            
            result = subprocess.run(
                ["powershell", "-Command", ps_command],
                capture_output=True,
                timeout=45,
                check=False
            )
            
            if result.returncode == 0:
                output = result.stdout.decode('utf-8', errors='ignore')
                data = json.loads(output)
                
                if data.get('Success'):
                    logger.info("Service %s erfolgreich neu gestartet", service_name)
                    return True, f"Service neu gestartet - Status: {data.get('Status')}"
                else:
                    return False, f"Service nicht neu gestartet - Status: {data.get('Status')}"
            else:
                error = result.stderr.decode('utf-8', errors='ignore')
                return False, f"Fehler: {error}"
                
        except subprocess.TimeoutExpired:
            return False, "Timeout beim Neustart des Service"
        except Exception as e:
            return False, f"Fehler: {str(e)}"
    
    def set_service_startup_type(self, service_name: str, startup_type: str) -> Tuple[bool, str]:
        """Setzt den Starttyp eines Service (Automatic, Manual, Disabled)"""
        try:
            valid_types = ['Automatic', 'Manual', 'Disabled']
            if startup_type not in valid_types:
                return False, f"Ungültiger Starttyp. Erlaubt: {', '.join(valid_types)}"
            
            ps_command = f"""
            Set-Service -Name '{service_name}' -StartupType {startup_type} -ErrorAction Stop
            $config = Get-WmiObject Win32_Service -Filter "Name='{service_name}'"
            
            [PSCustomObject]@{{
                Success = ($config.StartMode -like '*{startup_type}*')
                StartMode = $config.StartMode
            }} | ConvertTo-Json
            """
            
            result = subprocess.run(
                ["powershell", "-Command", ps_command],
                capture_output=True,
                timeout=15,
                check=False
            )
            
            if result.returncode == 0:
                output = result.stdout.decode('utf-8', errors='ignore')
                data = json.loads(output)
                
                logger.info("Service %s Starttyp geändert auf %s", service_name, startup_type)
                return True, f"Starttyp geändert: {data.get('StartMode')}"
            else:
                error = result.stderr.decode('utf-8', errors='ignore')
                return False, f"Fehler: {error}"
                
        except subprocess.TimeoutExpired:
            return False, "Timeout beim Ändern des Starttyps"
        except Exception as e:
            return False, f"Fehler: {str(e)}"
    
    def get_service_dependencies(self, service_name: str) -> Dict:
        """Holt Service-Abhängigkeiten"""
        try:
            ps_command = f"""
            $svc = Get-Service -Name '{service_name}' -ErrorAction Stop
            
            [PSCustomObject]@{{
                Name = $svc.Name
                DependentServices = @($svc.DependentServices | ForEach-Object {{ $_.Name }})
                RequiredServices = @($svc.RequiredServices | ForEach-Object {{ $_.Name }})
            }} | ConvertTo-Json
            """
            
            result = subprocess.run(
                ["powershell", "-Command", ps_command],
                capture_output=True,
                timeout=10,
                check=False
            )
            
            if result.returncode == 0:
                output = result.stdout.decode('utf-8', errors='ignore')
                data = json.loads(output)
                
                return {
                    'success': True,
                    'service': data.get('Name'),
                    'dependent_services': data.get('DependentServices', []),
                    'required_services': data.get('RequiredServices', [])
                }
            else:
                return {'success': False, 'error': 'Service nicht gefunden'}
                
        except (subprocess.TimeoutExpired, json.JSONDecodeError, Exception) as e:
            return {'success': False, 'error': str(e)}
    
    def generate_service_report(self) -> Dict:
        """Erstellt umfassenden Service-Bericht"""
        all_services = self.get_all_services(refresh=True)
        critical_check = self.check_critical_services()
        
        running = [s for s in all_services if s.status == 'Running']
        stopped = [s for s in all_services if s.status == 'Stopped']
        
        # Automatische Services die gestoppt sind
        auto_stopped = [
            s for s in stopped 
            if 'Automatic' in s.start_type or s.start_type == 'Auto'
        ]
        
        return {
            'total_services': len(all_services),
            'running': len(running),
            'stopped': len(stopped),
            'automatic_stopped': len(auto_stopped),
            'critical_issues': critical_check['issues_count'],
            'critical_details': critical_check['issues'],
            'auto_stopped_list': [
                {
                    'name': s.name,
                    'display_name': s.display_name,
                    'start_type': s.start_type
                }
                for s in auto_stopped[:10]  # Top 10
            ],
            'health_status': 'HEALTHY' if critical_check['healthy'] and len(auto_stopped) == 0 else 'WARNING'
        }
