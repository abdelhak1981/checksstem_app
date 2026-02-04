"""
Event Log Analyzer - Windows Event Log Analyse mit automatischer Fehlererkennung
"""

import subprocess
import json
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

logger = logging.getLogger(__name__)


class EventLevel(Enum):
    """Event Log Levels"""
    CRITICAL = 1
    ERROR = 2
    WARNING = 3
    INFORMATION = 4
    VERBOSE = 5


class EventLogType(Enum):
    """Windows Event Log Typen"""
    APPLICATION = "Application"
    SYSTEM = "System"
    SECURITY = "Security"
    SETUP = "Setup"


@dataclass
class EventLogEntry:
    """Einzelner Event Log Eintrag"""
    time_created: str
    level: str
    event_id: int
    source: str
    message: str
    log_name: str
    
    def to_dict(self) -> Dict:
        return {
            'time': self.time_created,
            'level': self.level,
            'event_id': self.event_id,
            'source': self.source,
            'message': self.message,
            'log': self.log_name
        }


class EventLogAnalyzer:
    """Analysiert Windows Event Logs und findet Probleme"""
    
    # Bekannte kritische Event IDs mit Lösungsvorschlägen
    CRITICAL_EVENTS = {
        1000: {
            'description': 'Application Error',
            'solution': 'Anwendung abstürzt - Neuinstallation oder Updates prüfen'
        },
        1001: {
            'description': 'Windows Error Reporting',
            'solution': 'Fehlerberichte prüfen, Treiber oder Software aktualisieren'
        },
        6008: {
            'description': 'Unexpected Shutdown',
            'solution': 'System unerwartet heruntergefahren - Hardware oder Stromversorgung prüfen'
        },
        7000: {
            'description': 'Service Start Failure',
            'solution': 'Dienst konnte nicht gestartet werden - Dienstabhängigkeiten und Berechtigungen prüfen'
        },
        7001: {
            'description': 'Service Dependency Failure',
            'solution': 'Abhängiger Dienst fehlt - Dienst-Abhängigkeiten im Services.msc prüfen'
        },
        7023: {
            'description': 'Service Terminated with Error',
            'solution': 'Dienst mit Fehler beendet - Event Log Details und Dienst-Konfiguration prüfen'
        },
        7034: {
            'description': 'Service Crashed',
            'solution': 'Dienst unerwartet beendet - Dienst-Recovery-Optionen konfigurieren'
        },
        10016: {
            'description': 'DCOM Permission Error',
            'solution': 'DCOM-Berechtigungsfehler - Component Services (dcomcnfg) Berechtigungen prüfen'
        },
        41: {
            'description': 'Kernel Power Critical',
            'solution': 'System ohne ordnungsgemäßes Herunterfahren neu gestartet - Stromversorgung/USV prüfen'
        },
        1014: {
            'description': 'DNS Resolution Failed',
            'solution': 'DNS-Name kann nicht aufgelöst werden - DNS-Server-Einstellungen prüfen'
        },
        4103: {
            'description': 'PowerShell Module Logging',
            'solution': 'PowerShell-Modul-Protokollierung aktiviert - normale Aktivität'
        },
        4104: {
            'description': 'PowerShell Script Block Logging',
            'solution': 'PowerShell-Skript ausgeführt - auf verdächtige Befehle prüfen'
        }
    }
    
    def __init__(self):
        self.cache = {}
    
    def get_event_logs(
        self, 
        log_type: EventLogType, 
        level: Optional[EventLevel] = None,
        hours: int = 24,
        max_events: int = 100
    ) -> List[EventLogEntry]:
        """Holt Event Logs aus Windows Event Log"""
        try:
            level_filter = f"-Level {level.value}" if level else ""
            
            ps_command = f"""
            $startTime = (Get-Date).AddHours(-{hours})
            $events = Get-WinEvent -FilterHashtable @{{
                LogName='{log_type.value}'
                StartTime=$startTime
            }} -MaxEvents {max_events} -ErrorAction SilentlyContinue
            
            if ($events) {{
                $events | Select-Object TimeCreated, Level, Id, ProviderName, Message, LogName | ConvertTo-Json
            }} else {{
                "[]"
            }}
            """
            
            result = subprocess.run(
                ["powershell", "-Command", ps_command],
                capture_output=True,
                timeout=30,
                check=False
            )
            
            if result.returncode == 0:
                output = result.stdout.decode('utf-8', errors='ignore').strip()
                if not output or output == "[]":
                    return []
                
                try:
                    data = json.loads(output)
                    events_list = data if isinstance(data, list) else ([data] if data else [])
                    
                    entries = []
                    for event in events_list:
                        # Level-Filter anwenden
                        if level and event.get('Level') != level.value:
                            continue
                        
                        entries.append(EventLogEntry(
                            time_created=event.get('TimeCreated', 'Unknown'),
                            level=self._level_to_string(event.get('Level', 4)),
                            event_id=event.get('Id', 0),
                            source=event.get('ProviderName', 'Unknown'),
                            message=event.get('Message', '')[:200],  # Kürzen für Übersicht
                            log_name=event.get('LogName', log_type.value)
                        ))
                    
                    return entries
                    
                except json.JSONDecodeError as e:
                    logger.error("JSON Parse Error: %s", str(e))
                    return []
            else:
                logger.error("PowerShell Error: %s", result.stderr.decode('utf-8', errors='ignore'))
                return []
                
        except subprocess.TimeoutExpired:
            logger.error("Event Log Query Timeout")
            return []
        except Exception as e:
            logger.error("Event Log Error: %s", str(e))
            return []
    
    def _level_to_string(self, level: int) -> str:
        """Konvertiert Level-Nummer zu String"""
        mapping = {
            1: "CRITICAL",
            2: "ERROR",
            3: "WARNING",
            4: "INFORMATION",
            5: "VERBOSE"
        }
        return mapping.get(level, "UNKNOWN")
    
    def analyze_critical_events(self, hours: int = 24) -> Dict:
        """Findet kritische Events und gibt Lösungsvorschläge"""
        critical_events = []
        error_events = []
        
        # System Log durchsuchen
        system_logs = self.get_event_logs(
            EventLogType.SYSTEM,
            level=None,
            hours=hours,
            max_events=500
        )
        
        # Application Log durchsuchen
        app_logs = self.get_event_logs(
            EventLogType.APPLICATION,
            level=None,
            hours=hours,
            max_events=500
        )
        
        all_logs = system_logs + app_logs
        
        for entry in all_logs:
            if entry.level in ['CRITICAL', 'ERROR']:
                event_info = self.CRITICAL_EVENTS.get(entry.event_id)
                
                if event_info and isinstance(event_info, dict):
                    critical_events.append({
                        'time': entry.time_created,
                        'level': entry.level,
                        'event_id': entry.event_id,
                        'source': entry.source,
                        'log': entry.log_name,
                        'message': entry.message,
                        'known_issue': True,
                        'description': event_info.get('description', 'Unknown'),
                        'solution': event_info.get('solution', 'No solution available')
                    })
                else:
                    error_events.append(entry.to_dict())
        
        return {
            'critical_events': critical_events,
            'error_events': error_events[:20],  # Top 20 andere Fehler
            'total_errors': len(error_events),
            'total_criticals': len(critical_events),
            'analysis_period_hours': hours
        }
    
    def get_service_failures(self, hours: int = 24) -> List[Dict]:
        """Findet fehlgeschlagene Service-Starts"""
        service_failure_ids = [7000, 7001, 7023, 7034]
        
        system_logs = self.get_event_logs(
            EventLogType.SYSTEM,
            level=EventLevel.ERROR,
            hours=hours,
            max_events=200
        )
        
        failures = []
        for entry in system_logs:
            if entry.event_id in service_failure_ids:
                event_info = self.CRITICAL_EVENTS.get(entry.event_id, {})
                solution = 'Unbekannt'
                if event_info and isinstance(event_info, dict):
                    solution = event_info.get('solution', 'Unbekannt')
                failures.append({
                    'time': entry.time_created,
                    'event_id': entry.event_id,
                    'source': entry.source,
                    'message': entry.message,
                    'solution': solution
                })
        
        return failures
    
    def get_application_crashes(self, hours: int = 24) -> List[Dict]:
        """Findet Application Crashes"""
        crash_event_ids = [1000, 1001]
        
        app_logs = self.get_event_logs(
            EventLogType.APPLICATION,
            level=EventLevel.ERROR,
            hours=hours,
            max_events=200
        )
        
        crashes = []
        crash_summary = {}
        
        for entry in app_logs:
            if entry.event_id in crash_event_ids:
                # Zähle Crashes pro Anwendung
                app_name = entry.source
                if app_name not in crash_summary:
                    crash_summary[app_name] = {
                        'count': 0,
                        'last_crash': entry.time_created,
                        'message': entry.message
                    }
                crash_summary[app_name]['count'] += 1
                
                crashes.append({
                    'time': entry.time_created,
                    'application': entry.source,
                    'event_id': entry.event_id,
                    'message': entry.message[:150] if entry.message else ''
                })
        
        result = {
            'crashes': crashes[:20] if crashes else [],  # Letzten 20 Crashes
            'summary': crash_summary if crash_summary else {},
            'total_crashes': len(crashes) if crashes else 0
        }
        return result
    
    def get_security_events(self, hours: int = 24) -> Dict:
        """Analysiert Security Event Log"""
        try:
            # Wichtige Security Event IDs:
            # 4624 - Successful logon
            # 4625 - Failed logon
            # 4634 - Logoff
            # 4647 - User initiated logoff
            # 4648 - Logon using explicit credentials
            
            ps_command = f"""
            $startTime = (Get-Date).AddHours(-{hours})
            $events = @()
            
            # Fehlgeschlagene Anmeldungen
            $failedLogons = (Get-WinEvent -FilterHashtable @{{
                LogName='Security'
                Id=4625
                StartTime=$startTime
            }} -ErrorAction SilentlyContinue | Measure-Object).Count
            
            # Erfolgreiche Anmeldungen
            $successLogons = (Get-WinEvent -FilterHashtable @{{
                LogName='Security'
                Id=4624
                StartTime=$startTime
            }} -ErrorAction SilentlyContinue | Measure-Object).Count
            
            [PSCustomObject]@{{
                FailedLogons = $failedLogons
                SuccessfulLogons = $successLogons
                TimeRange = "{hours} Stunden"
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
                try:
                    data = json.loads(output) if output.strip() else {}
                    return {
                        'success': True,
                        'failed_logons': data.get('FailedLogons', 0),
                        'successful_logons': data.get('SuccessfulLogons', 0),
                        'time_range': data.get('TimeRange', f'{hours} Stunden'),
                        'warning': data.get('FailedLogons', 0) > 10
                    }
                except json.JSONDecodeError:
                    return {'success': False, 'error': 'JSON Parse Error'}
            else:
                return {'success': False, 'error': 'Keine Berechtigung für Security Log'}
                
        except subprocess.TimeoutExpired:
            return {'success': False, 'error': 'Timeout'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def generate_health_report(self, hours: int = 24) -> Dict:
        """Erstellt kompletten Gesundheitsbericht basierend auf Event Logs"""
        critical_analysis = self.analyze_critical_events(hours)
        service_failures = self.get_service_failures(hours)
        app_crashes = self.get_application_crashes(hours)
        security_info = self.get_security_events(hours)
        
        # Gesundheits-Score berechnen (0-100)
        score = 100
        score -= min(critical_analysis.get('total_criticals', 0) * 5, 30)  # Max -30 für kritische Events
        score -= min(len(service_failures) if service_failures else 0 * 3, 20)  # Max -20 für Service-Fehler
        total_crashes = app_crashes.get('total_crashes', 0) if app_crashes and isinstance(app_crashes, dict) else 0
        score -= min(total_crashes * 2, 20)  # Max -20 für Crashes
        
        if security_info.get('success') and security_info.get('failed_logons', 0) > 10:
            score -= 10  # -10 für viele fehlgeschlagene Anmeldungen
        
        score = max(0, score)  # Minimum 0
        
        # Status bestimmen
        if score >= 80:
            health_status = "EXCELLENT"
            status_text = "System läuft stabil"
        elif score >= 60:
            health_status = "GOOD"
            status_text = "Kleinere Probleme vorhanden"
        elif score >= 40:
            health_status = "WARNING"
            status_text = "Mehrere Probleme gefunden"
        else:
            health_status = "CRITICAL"
            status_text = "Kritische Probleme - sofortiges Handeln erforderlich"
        
        summary_dict = app_crashes.get('summary', {}) if app_crashes and isinstance(app_crashes, dict) else {}
        crash_count = app_crashes.get('total_crashes', 0) if app_crashes and isinstance(app_crashes, dict) else 0
        
        return {
            'health_score': score,
            'health_status': health_status,
            'status_text': status_text,
            'analysis_period': f'{hours} Stunden',
            'summary': {
                'critical_events': critical_analysis.get('total_criticals', 0),
                'total_errors': critical_analysis.get('total_errors', 0),
                'service_failures': len(service_failures) if service_failures else 0,
                'application_crashes': crash_count,
                'failed_logons': security_info.get('failed_logons', 0) if security_info and security_info.get('success') else 'N/A'
            },
            'critical_details': critical_analysis.get('critical_events', [])[:10],  # Top 10
            'service_failures': service_failures[:5] if service_failures else [],  # Top 5
            'top_crashing_apps': dict(list(summary_dict.items())[:5]) if summary_dict else {},
            'recommendations': self._generate_recommendations(critical_analysis, service_failures, app_crashes, score)
        }
    
    def _generate_recommendations(self, critical_analysis: Dict, service_failures: List, app_crashes: Dict, score: int) -> List[str]:
        """Generiert Handlungsempfehlungen"""
        recommendations = []
        
        if score < 60:
            recommendations.append("⚠ System-Gesundheit unter 60% - dringende Wartung empfohlen")
        
        total_criticals = critical_analysis.get('total_criticals', 0) if critical_analysis else 0
        if total_criticals > 5:
            recommendations.append(f"🔴 {total_criticals} kritische Events gefunden - Event Viewer prüfen")
        
        if service_failures and len(service_failures) > 3:
            recommendations.append(f"🔧 {len(service_failures)} Dienste fehlgeschlagen - Services.msc überprüfen")
        
        total_crashes = app_crashes.get('total_crashes', 0) if app_crashes and isinstance(app_crashes, dict) else 0
        if total_crashes > 5:
            recommendations.append(f"💥 {total_crashes} Application Crashes - fehlerhafte Software aktualisieren oder deinstallieren")
        
        # Spezifische Empfehlungen für häufigste Probleme
        critical_events = critical_analysis.get('critical_events', []) if critical_analysis else []
        for event in critical_events[:3]:
            if event and isinstance(event, dict) and event.get('solution'):
                event_id = event.get('event_id', 'Unknown')
                solution = event.get('solution', '')
                recommendations.append(f"💡 Event {event_id}: {solution}")
        
        if not recommendations:
            recommendations.append("✅ Keine kritischen Probleme gefunden - System läuft stabil")
        
        return recommendations
