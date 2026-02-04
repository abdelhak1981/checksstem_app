"""
Security Analyzer - Firewall, BitLocker und Sicherheits-Features
"""

import subprocess
import json
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class FirewallProfile(Enum):
    """Firewall-Profile"""
    DOMAIN = "Domain"
    PRIVATE = "Private"
    PUBLIC = "Public"


@dataclass
class FirewallRule:
    """Firewall-Regel"""
    name: str
    enabled: bool
    direction: str
    action: str
    protocol: str
    local_port: str
    remote_port: str
    program: Optional[str] = None


@dataclass
class BitLockerVolume:
    """BitLocker-Volume-Information"""
    drive_letter: str
    mount_point: str
    encryption_method: str
    encryption_percentage: float
    volume_status: str
    protection_status: str
    lock_status: str
    auto_unlock_enabled: bool


class SecurityAnalyzer:
    """Analysiert Windows-Sicherheitsfeatures"""
    
    def __init__(self):
        self.cache = {}
    
    def get_firewall_status(self) -> Dict:
        """Holt Windows Firewall Status"""
        try:
            ps_command = """
            $profiles = Get-NetFirewallProfile
            
            $profiles | ForEach-Object {
                [PSCustomObject]@{
                    Profile = $_.Name
                    Enabled = $_.Enabled
                    DefaultInboundAction = $_.DefaultInboundAction
                    DefaultOutboundAction = $_.DefaultOutboundAction
                    AllowInboundRules = $_.AllowInboundRules
                    AllowLocalFirewallRules = $_.AllowLocalFirewallRules
                    AllowLocalIPsecRules = $_.AllowLocalIPsecRules
                    LogFileName = $_.LogFileName
                    LogMaxSizeKilobytes = $_.LogMaxSizeKilobytes
                }
            } | ConvertTo-Json
            """
            
            result = subprocess.run(
                ["powershell", "-Command", ps_command],
                capture_output=True,
                timeout=15,
                check=False
            )
            
            if result.returncode == 0:
                output = result.stdout.decode('utf-8', errors='ignore').strip()
                if not output or output == "[]":
                    return {'success': False, 'error': 'No firewall profiles found'}
                
                try:
                    data = json.loads(output)
                    profiles_list = data if isinstance(data, list) else ([data] if data else [])
                    
                    profiles = {}
                    all_enabled = True
                    
                    for profile in profiles_list:
                        profile_name = profile.get('Profile', 'Unknown')
                        enabled = profile.get('Enabled', False)
                        
                        profiles[profile_name] = {
                            'enabled': enabled,
                            'inbound_action': profile.get('DefaultInboundAction', 'Unknown'),
                            'outbound_action': profile.get('DefaultOutboundAction', 'Unknown'),
                            'allow_inbound_rules': profile.get('AllowInboundRules', False),
                            'log_file': profile.get('LogFileName', 'N/A')
                        }
                        
                        if not enabled:
                            all_enabled = False
                    
                    return {
                        'success': True,
                        'profiles': profiles,
                        'all_enabled': all_enabled,
                        'status': 'PROTECTED' if all_enabled else 'VULNERABLE'
                    }
                    
                except json.JSONDecodeError as e:
                    logger.error("JSON Parse Error: %s", str(e))
                    return {'success': False, 'error': 'JSON parsing failed'}
            else:
                error = result.stderr.decode('utf-8', errors='ignore')
                logger.error("PowerShell Error: %s", error)
                return {'success': False, 'error': error}
                
        except subprocess.TimeoutExpired:
            logger.error("Firewall Status Query Timeout")
            return {'success': False, 'error': 'Timeout'}
        except Exception as e:
            logger.error("Firewall Status Error: %s", str(e))
            return {'success': False, 'error': str(e)}
    
    def get_firewall_rules(self, enabled_only: bool = True, max_rules: int = 100) -> List[FirewallRule]:
        """Holt Firewall-Regeln"""
        try:
            enabled_filter = "| Where-Object { $_.Enabled -eq $true }" if enabled_only else ""
            
            ps_command = f"""
            Get-NetFirewallRule {enabled_filter} | 
            Select-Object -First {max_rules} DisplayName, Enabled, Direction, Action, 
                          @{{Name='Protocol';Expression={{(Get-NetFirewallPortFilter -AssociatedNetFirewallRule $_).Protocol}}}},
                          @{{Name='LocalPort';Expression={{(Get-NetFirewallPortFilter -AssociatedNetFirewallRule $_).LocalPort}}}},
                          @{{Name='RemotePort';Expression={{(Get-NetFirewallPortFilter -AssociatedNetFirewallRule $_).RemotePort}}}} |
            ConvertTo-Json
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
                    rules_list = data if isinstance(data, list) else ([data] if data else [])
                    
                    rules = []
                    for rule in rules_list:
                        rules.append(FirewallRule(
                            name=rule.get('DisplayName', 'Unknown'),
                            enabled=rule.get('Enabled', False),
                            direction=rule.get('Direction', 'Unknown'),
                            action=rule.get('Action', 'Unknown'),
                            protocol=str(rule.get('Protocol', 'Any')),
                            local_port=str(rule.get('LocalPort', 'Any')),
                            remote_port=str(rule.get('RemotePort', 'Any'))
                        ))
                    
                    return rules
                    
                except json.JSONDecodeError as e:
                    logger.error("JSON Parse Error: %s", str(e))
                    return []
            else:
                logger.error("PowerShell Error: %s", result.stderr.decode('utf-8', errors='ignore'))
                return []
                
        except subprocess.TimeoutExpired:
            logger.error("Firewall Rules Query Timeout")
            return []
        except Exception as e:
            logger.error("Firewall Rules Error: %s", str(e))
            return []
    
    def get_blocked_connections(self) -> Dict:
        """Holt blockierte Verbindungen aus Firewall-Log"""
        try:
            ps_command = """
            $logPath = (Get-NetFirewallProfile -Name Domain).LogFileName
            if (Test-Path $logPath) {
                $lastLines = Get-Content $logPath -Tail 100 -ErrorAction SilentlyContinue
                $blocked = $lastLines | Where-Object { $_ -like '*DROP*' } | Measure-Object
                
                [PSCustomObject]@{
                    LogPath = $logPath
                    BlockedCount = $blocked.Count
                    RecentBlocked = ($lastLines | Where-Object { $_ -like '*DROP*' } | Select-Object -First 10)
                }
            } else {
                [PSCustomObject]@{
                    LogPath = 'Not Found'
                    BlockedCount = 0
                    RecentBlocked = @()
                }
            } | ConvertTo-Json
            """
            
            result = subprocess.run(
                ["powershell", "-Command", ps_command],
                capture_output=True,
                timeout=10,
                check=False
            )
            
            if result.returncode == 0:
                output = result.stdout.decode('utf-8', errors='ignore').strip()
                try:
                    data = json.loads(output) if output else {}
                    return {
                        'success': True,
                        'log_path': data.get('LogPath', 'N/A'),
                        'blocked_count': data.get('BlockedCount', 0),
                        'recent_blocked': data.get('RecentBlocked', [])
                    }
                except json.JSONDecodeError:
                    return {'success': False, 'error': 'JSON Parse Error'}
            else:
                return {'success': False, 'error': 'PowerShell Error'}
                
        except subprocess.TimeoutExpired:
            return {'success': False, 'error': 'Timeout'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_bitlocker_status(self) -> List[BitLockerVolume]:
        """Holt BitLocker-Status aller Volumes"""
        try:
            ps_command = """
            Get-BitLockerVolume | ForEach-Object {
                [PSCustomObject]@{
                    DriveLetter = $_.MountPoint
                    EncryptionMethod = $_.EncryptionMethod
                    EncryptionPercentage = $_.EncryptionPercentage
                    VolumeStatus = $_.VolumeStatus
                    ProtectionStatus = $_.ProtectionStatus
                    LockStatus = $_.LockStatus
                    AutoUnlockEnabled = $_.AutoUnlockEnabled
                }
            } | ConvertTo-Json
            """
            
            result = subprocess.run(
                ["powershell", "-Command", ps_command],
                capture_output=True,
                timeout=20,
                check=False
            )
            
            if result.returncode == 0:
                output = result.stdout.decode('utf-8', errors='ignore').strip()
                if not output or output == "[]":
                    return []
                
                try:
                    data = json.loads(output)
                    volumes_list = data if isinstance(data, list) else ([data] if data else [])
                    
                    volumes = []
                    for vol in volumes_list:
                        volumes.append(BitLockerVolume(
                            drive_letter=vol.get('DriveLetter', 'Unknown'),
                            mount_point=vol.get('DriveLetter', 'Unknown'),
                            encryption_method=vol.get('EncryptionMethod', 'None'),
                            encryption_percentage=vol.get('EncryptionPercentage', 0),
                            volume_status=vol.get('VolumeStatus', 'Unknown'),
                            protection_status=vol.get('ProtectionStatus', 'Unknown'),
                            lock_status=vol.get('LockStatus', 'Unknown'),
                            auto_unlock_enabled=vol.get('AutoUnlockEnabled', False)
                        ))
                    
                    return volumes
                    
                except json.JSONDecodeError as e:
                    logger.error("JSON Parse Error: %s", str(e))
                    return []
            else:
                logger.error("PowerShell Error: %s", result.stderr.decode('utf-8', errors='ignore'))
                return []
                
        except subprocess.TimeoutExpired:
            logger.error("BitLocker Status Query Timeout")
            return []
        except Exception as e:
            logger.error("BitLocker Status Error: %s", str(e))
            return []
    
    def get_windows_defender_status(self) -> Dict:
        """Holt Windows Defender Status"""
        try:
            ps_command = """
            $defender = Get-MpComputerStatus
            
            [PSCustomObject]@{
                AntivirusEnabled = $defender.AntivirusEnabled
                RealTimeProtectionEnabled = $defender.RealTimeProtectionEnabled
                BehaviorMonitorEnabled = $defender.BehaviorMonitorEnabled
                IoavProtectionEnabled = $defender.IoavProtectionEnabled
                OnAccessProtectionEnabled = $defender.OnAccessProtectionEnabled
                AntivirusSignatureLastUpdated = $defender.AntivirusSignatureLastUpdated
                QuickScanAge = $defender.QuickScanAge
                FullScanAge = $defender.FullScanAge
            } | ConvertTo-Json
            """
            
            result = subprocess.run(
                ["powershell", "-Command", ps_command],
                capture_output=True,
                timeout=10,
                check=False
            )
            
            if result.returncode == 0:
                output = result.stdout.decode('utf-8', errors='ignore').strip()
                try:
                    data = json.loads(output) if output else {}
                    
                    all_enabled = (
                        data.get('AntivirusEnabled', False) and
                        data.get('RealTimeProtectionEnabled', False)
                    )
                    
                    return {
                        'success': True,
                        'antivirus_enabled': data.get('AntivirusEnabled', False),
                        'realtime_protection': data.get('RealTimeProtectionEnabled', False),
                        'behavior_monitor': data.get('BehaviorMonitorEnabled', False),
                        'signature_last_updated': data.get('AntivirusSignatureLastUpdated', 'Unknown'),
                        'quick_scan_age': data.get('QuickScanAge', 'Unknown'),
                        'full_scan_age': data.get('FullScanAge', 'Unknown'),
                        'status': 'PROTECTED' if all_enabled else 'VULNERABLE'
                    }
                except json.JSONDecodeError:
                    return {'success': False, 'error': 'JSON Parse Error'}
            else:
                return {'success': False, 'error': 'PowerShell Error'}
                
        except subprocess.TimeoutExpired:
            return {'success': False, 'error': 'Timeout'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_uac_status(self) -> Dict:
        """Holt UAC (User Account Control) Status"""
        try:
            ps_command = """
            $uacPath = 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Policies\\System'
            $enableLUA = (Get-ItemProperty -Path $uacPath -Name EnableLUA -ErrorAction SilentlyContinue).EnableLUA
            $consentPrompt = (Get-ItemProperty -Path $uacPath -Name ConsentPromptBehaviorAdmin -ErrorAction SilentlyContinue).ConsentPromptBehaviorAdmin
            
            [PSCustomObject]@{
                UACEnabled = ($enableLUA -eq 1)
                PromptLevel = $consentPrompt
            } | ConvertTo-Json
            """
            
            result = subprocess.run(
                ["powershell", "-Command", ps_command],
                capture_output=True,
                timeout=5,
                check=False
            )
            
            if result.returncode == 0:
                output = result.stdout.decode('utf-8', errors='ignore').strip()
                try:
                    data = json.loads(output) if output else {}
                    uac_enabled = data.get('UACEnabled', False)
                    
                    prompt_levels = {
                        0: "Nie benachrichtigen",
                        1: "Nur bei App-Änderungen benachrichtigen (Desktop nicht dimmen)",
                        2: "Immer benachrichtigen (Desktop nicht dimmen)",
                        5: "Immer benachrichtigen (Desktop dimmen)"
                    }
                    
                    prompt_level = data.get('PromptLevel', 0)
                    
                    return {
                        'success': True,
                        'uac_enabled': uac_enabled,
                        'prompt_level': prompt_level,
                        'prompt_description': prompt_levels.get(prompt_level, 'Unknown'),
                        'status': 'SECURE' if uac_enabled and prompt_level >= 2 else 'VULNERABLE'
                    }
                except json.JSONDecodeError:
                    return {'success': False, 'error': 'JSON Parse Error'}
            else:
                return {'success': False, 'error': 'PowerShell Error'}
                
        except subprocess.TimeoutExpired:
            return {'success': False, 'error': 'Timeout'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def generate_security_report(self) -> Dict:
        """Erstellt umfassenden Sicherheitsbericht"""
        firewall = self.get_firewall_status()
        bitlocker_volumes = self.get_bitlocker_status()
        defender = self.get_windows_defender_status()
        uac = self.get_uac_status()
        blocked_connections = self.get_blocked_connections()
        
        # Sicherheits-Score berechnen
        score = 100
        
        if not firewall.get('all_enabled', False):
            score -= 25
        
        if not defender.get('realtime_protection', False):
            score -= 25
        
        if not uac.get('uac_enabled', False):
            score -= 15
        
        # BitLocker
        encrypted_volumes = sum(1 for v in bitlocker_volumes if v.protection_status == 'On')
        total_volumes = len(bitlocker_volumes)
        
        if total_volumes > 0 and encrypted_volumes == 0:
            score -= 20
        elif total_volumes > 0 and encrypted_volumes < total_volumes:
            score -= 10
        
        score = max(0, score)
        
        # Status
        if score >= 80:
            status = "SECURE"
            status_text = "System ist gut geschützt"
        elif score >= 60:
            status = "WARNING"
            status_text = "Einige Sicherheitslücken vorhanden"
        else:
            status = "VULNERABLE"
            status_text = "System ist gefährdet - sofortiges Handeln erforderlich"
        
        return {
            'security_score': score,
            'status': status,
            'status_text': status_text,
            'firewall': firewall,
            'bitlocker': {
                'total_volumes': total_volumes,
                'encrypted_volumes': encrypted_volumes,
                'encryption_percentage': round((encrypted_volumes / max(total_volumes, 1)) * 100, 1),
                'volumes': [
                    {
                        'drive': v.drive_letter,
                        'status': v.protection_status,
                        'encryption_percentage': v.encryption_percentage,
                        'encryption_method': v.encryption_method
                    }
                    for v in bitlocker_volumes
                ]
            },
            'defender': defender,
            'uac': uac,
            'blocked_connections': blocked_connections.get('blocked_count', 0) if blocked_connections.get('success') else 0,
            'recommendations': self._generate_security_recommendations(
                firewall, bitlocker_volumes, defender, uac, score
            )
        }
    
    def _generate_security_recommendations(
        self,
        firewall: Dict,
        bitlocker_volumes: List[BitLockerVolume],
        defender: Dict,
        uac: Dict,
        score: int
    ) -> List[str]:
        """Generiert Sicherheitsempfehlungen"""
        recommendations = []
        
        if not firewall.get('all_enabled', False):
            recommendations.append("🔥 Windows Firewall ist nicht für alle Profile aktiviert - sofort aktivieren!")
        
        if not defender.get('realtime_protection', False):
            recommendations.append("🛡️ Windows Defender Echtzeitschutz ist deaktiviert - aktivieren!")
        
        if not uac.get('uac_enabled', False):
            recommendations.append("⚠️ UAC (Benutzerkontensteuerung) ist deaktiviert - aktivieren für besseren Schutz")
        
        encrypted_volumes = sum(1 for v in bitlocker_volumes if v.protection_status == 'On')
        total_volumes = len(bitlocker_volumes)
        
        if total_volumes > 0 and encrypted_volumes == 0:
            recommendations.append("🔒 BitLocker ist auf keinem Laufwerk aktiviert - Daten sind unverschlüsselt!")
        elif total_volumes > 0 and encrypted_volumes < total_volumes:
            recommendations.append(f"🔐 Nur {encrypted_volumes} von {total_volumes} Laufwerken verschlüsselt - restliche Laufwerke verschlüsseln")
        
        if score < 60:
            recommendations.append("🚨 Kritische Sicherheitslücken - System dringend absichern!")
        
        if not recommendations:
            recommendations.append("✅ Sicherheitskonfiguration ist optimal")
        
        return recommendations
