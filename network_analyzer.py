"""
Network & Internet Analyzer - Umfassende Netzwerk- und Internetdiagnose
"""

import subprocess
import socket
import logging
import json
import time
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import re

logger = logging.getLogger(__name__)


@dataclass
class NetworkInterface:
    """Netzwerkschnittstellen-Information"""
    name: str
    description: str
    ip_address: str
    subnet_mask: str
    default_gateway: Optional[str]
    dns_servers: List[str]
    mac_address: str
    status: str
    speed: Optional[str] = None


@dataclass
class InternetTestResult:
    """Internet-Verbindungstest-Ergebnis"""
    provider: str
    reachable: bool
    response_time_ms: float
    status_code: Optional[int] = None


class NetworkAnalyzer:
    """Analysiert Netzwerk und Internet-Konnektivität"""
    
    # Test-Hosts für Internet-Konnektivität
    TEST_HOSTS = [
        ("8.8.8.8", "Google DNS"),
        ("1.1.1.1", "Cloudflare DNS"),
        ("208.67.222.222", "OpenDNS"),
    ]
    
    TEST_URLS = [
        ("www.google.com", "Google"),
        ("www.microsoft.com", "Microsoft"),
        ("www.cloudflare.com", "Cloudflare")
    ]
    
    def __init__(self):
        self.cache = {}
    
    def get_network_interfaces(self) -> List[NetworkInterface]:
        """Holt alle Netzwerkschnittstellen"""
        try:
            ps_command = """
            Get-NetIPConfiguration | ForEach-Object {
                $interface = $_
                $adapter = Get-NetAdapter -InterfaceIndex $interface.InterfaceIndex -ErrorAction SilentlyContinue
                
                [PSCustomObject]@{
                    Name = $interface.InterfaceAlias
                    Description = if($adapter) { $adapter.InterfaceDescription } else { 'N/A' }
                    IPAddress = ($interface.IPv4Address.IPAddress -join ', ')
                    SubnetMask = ($interface.IPv4Address.PrefixLength -join ', ')
                    Gateway = ($interface.IPv4DefaultGateway.NextHop -join ', ')
                    DNSServers = ($interface.DNSServer.ServerAddresses -join ', ')
                    MACAddress = if($adapter) { $adapter.MacAddress } else { 'N/A' }
                    Status = if($adapter) { $adapter.Status } else { 'Unknown' }
                    Speed = if($adapter) { $adapter.LinkSpeed } else { 'N/A' }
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
                    return []
                
                try:
                    data = json.loads(output)
                    interfaces_list = data if isinstance(data, list) else ([data] if data else [])
                    
                    interfaces = []
                    for iface in interfaces_list:
                        interfaces.append(NetworkInterface(
                            name=iface.get('Name', 'Unknown'),
                            description=iface.get('Description', 'N/A'),
                            ip_address=iface.get('IPAddress', 'N/A'),
                            subnet_mask=iface.get('SubnetMask', 'N/A'),
                            default_gateway=iface.get('Gateway', None),
                            dns_servers=iface.get('DNSServers', '').split(', ') if iface.get('DNSServers') else [],
                            mac_address=iface.get('MACAddress', 'N/A'),
                            status=iface.get('Status', 'Unknown'),
                            speed=iface.get('Speed', None)
                        ))
                    
                    return interfaces
                    
                except json.JSONDecodeError as e:
                    logger.error("JSON Parse Error: %s", str(e))
                    return []
            else:
                logger.error("PowerShell Error: %s", result.stderr.decode('utf-8', errors='ignore'))
                return []
                
        except subprocess.TimeoutExpired:
            logger.error("Network Interface Query Timeout")
            return []
        except Exception as e:
            logger.error("Network Interface Error: %s", str(e))
            return []
    
    def test_internet_connectivity(self) -> Dict:
        """Testet Internet-Verbindung zu verschiedenen Hosts"""
        results = []
        
        for ip, provider in self.TEST_HOSTS:
            result = self._ping_host(ip, provider)
            results.append(result)
        
        # DNS-Tests
        dns_results = []
        for url, provider in self.TEST_URLS:
            dns_result = self._test_dns_resolution(url, provider)
            dns_results.append(dns_result)
        
        # Gesamt-Status
        reachable_count = sum(1 for r in results if r.reachable)
        dns_working_count = sum(1 for r in dns_results if r.reachable)
        
        status = "ONLINE" if reachable_count >= 2 and dns_working_count >= 2 else "LIMITED" if reachable_count >= 1 else "OFFLINE"
        
        avg_response_time = sum(r.response_time_ms for r in results if r.reachable) / max(reachable_count, 1)
        
        return {
            'status': status,
            'reachable_hosts': reachable_count,
            'total_hosts': len(results),
            'dns_working': dns_working_count,
            'total_dns': len(dns_results),
            'avg_response_time_ms': round(avg_response_time, 2),
            'test_results': [
                {
                    'provider': r.provider,
                    'reachable': r.reachable,
                    'response_time_ms': r.response_time_ms
                }
                for r in results
            ],
            'dns_results': [
                {
                    'provider': r.provider,
                    'reachable': r.reachable,
                    'response_time_ms': r.response_time_ms
                }
                for r in dns_results
            ]
        }
    
    def _ping_host(self, host: str, provider: str) -> InternetTestResult:
        """Pingt einen Host"""
        try:
            start_time = time.time()
            
            result = subprocess.run(
                ["ping", "-n", "1", "-w", "3000", host],
                capture_output=True,
                timeout=5,
                check=False
            )
            
            response_time = (time.time() - start_time) * 1000
            
            if result.returncode == 0:
                # Parse Response Time aus Ping-Output
                output = result.stdout.decode('utf-8', errors='ignore')
                match = re.search(r'Zeit[=<](\d+)ms', output)
                if match:
                    response_time = float(match.group(1))
                
                return InternetTestResult(
                    provider=provider,
                    reachable=True,
                    response_time_ms=round(response_time, 2)
                )
            else:
                return InternetTestResult(
                    provider=provider,
                    reachable=False,
                    response_time_ms=0
                )
                
        except (subprocess.TimeoutExpired, Exception) as e:
            logger.error("Ping error for %s: %s", host, str(e))
            return InternetTestResult(
                provider=provider,
                reachable=False,
                response_time_ms=0
            )
    
    def _test_dns_resolution(self, hostname: str, provider: str) -> InternetTestResult:
        """Testet DNS-Auflösung"""
        try:
            start_time = time.time()
            
            socket.gethostbyname(hostname)
            
            response_time = (time.time() - start_time) * 1000
            
            return InternetTestResult(
                provider=provider,
                reachable=True,
                response_time_ms=round(response_time, 2)
            )
            
        except (socket.gaierror, socket.timeout):
            return InternetTestResult(
                provider=provider,
                reachable=False,
                response_time_ms=0
            )
        except Exception as e:
            logger.error("DNS resolution error for %s: %s", hostname, str(e))
            return InternetTestResult(
                provider=provider,
                reachable=False,
                response_time_ms=0
            )
    
    def get_network_statistics(self) -> Dict:
        """Holt Netzwerk-Statistiken"""
        try:
            ps_command = """
            $stats = Get-NetAdapterStatistics | Select-Object -First 1
            
            [PSCustomObject]@{
                ReceivedBytes = $stats.ReceivedBytes
                SentBytes = $stats.SentBytes
                ReceivedUnicastPackets = $stats.ReceivedUnicastPackets
                SentUnicastPackets = $stats.SentUnicastPackets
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
                        'received_bytes': data.get('ReceivedBytes', 0),
                        'sent_bytes': data.get('SentBytes', 0),
                        'received_packets': data.get('ReceivedUnicastPackets', 0),
                        'sent_packets': data.get('SentUnicastPackets', 0)
                    }
                except json.JSONDecodeError:
                    return {'success': False, 'error': 'JSON Parse Error'}
            else:
                return {'success': False, 'error': 'PowerShell Error'}
                
        except subprocess.TimeoutExpired:
            return {'success': False, 'error': 'Timeout'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_open_ports(self, local: bool = True) -> List[Dict]:
        """Listet offene Ports auf"""
        try:
            ps_command = """
            Get-NetTCPConnection | Where-Object { $_.State -eq 'Listen' } | 
            Select-Object LocalAddress, LocalPort, State, OwningProcess | 
            Sort-Object LocalPort | 
            ConvertTo-Json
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
                    return []
                
                try:
                    data = json.loads(output)
                    ports_list = data if isinstance(data, list) else ([data] if data else [])
                    
                    return [
                        {
                            'address': p.get('LocalAddress', ''),
                            'port': p.get('LocalPort', 0),
                            'state': p.get('State', ''),
                            'process_id': p.get('OwningProcess', 0)
                        }
                        for p in ports_list
                    ]
                    
                except json.JSONDecodeError:
                    return []
            else:
                return []
                
        except (subprocess.TimeoutExpired, Exception) as e:
            logger.error("Open Ports Error: %s", str(e))
            return []
    
    def get_routing_table(self) -> List[Dict]:
        """Holt Routing-Tabelle"""
        try:
            ps_command = """
            Get-NetRoute | Where-Object { $_.DestinationPrefix -ne '::1/128' } | 
            Select-Object DestinationPrefix, NextHop, RouteMetric, InterfaceAlias | 
            Sort-Object RouteMetric | 
            Select-Object -First 20 |
            ConvertTo-Json
            """
            
            result = subprocess.run(
                ["powershell", "-Command", ps_command],
                capture_output=True,
                timeout=10,
                check=False
            )
            
            if result.returncode == 0:
                output = result.stdout.decode('utf-8', errors='ignore').strip()
                if not output or output == "[]":
                    return []
                
                try:
                    data = json.loads(output)
                    routes_list = data if isinstance(data, list) else ([data] if data else [])
                    
                    return [
                        {
                            'destination': r.get('DestinationPrefix', ''),
                            'gateway': r.get('NextHop', ''),
                            'metric': r.get('RouteMetric', 0),
                            'interface': r.get('InterfaceAlias', '')
                        }
                        for r in routes_list
                    ]
                    
                except json.JSONDecodeError:
                    return []
            else:
                return []
                
        except (subprocess.TimeoutExpired, Exception) as e:
            logger.error("Routing Table Error: %s", str(e))
            return []
    
    def test_bandwidth(self) -> Dict:
        """Einfacher Bandbreiten-Test (Download von bekanntem Host)"""
        try:
            # Download kleines File von Microsoft
            start_time = time.time()
            
            result = subprocess.run(
                ["powershell", "-Command", 
                 "(Measure-Command { Invoke-WebRequest -Uri 'https://www.microsoft.com' -UseBasicParsing }).TotalMilliseconds"],
                capture_output=True,
                timeout=10,
                check=False
            )
            
            if result.returncode == 0:
                output = result.stdout.decode('utf-8', errors='ignore').strip()
                try:
                    response_time = float(output)
                    return {
                        'success': True,
                        'response_time_ms': round(response_time, 2),
                        'status': 'GOOD' if response_time < 500 else 'SLOW' if response_time < 2000 else 'VERY_SLOW'
                    }
                except ValueError:
                    return {'success': False, 'error': 'Invalid response'}
            else:
                return {'success': False, 'error': 'Request failed'}
                
        except subprocess.TimeoutExpired:
            return {'success': False, 'error': 'Timeout'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def generate_network_report(self) -> Dict:
        """Erstellt umfassenden Netzwerk-Bericht"""
        interfaces = self.get_network_interfaces()
        internet = self.test_internet_connectivity()
        stats = self.get_network_statistics()
        open_ports = self.get_open_ports()
        bandwidth = self.test_bandwidth()
        
        # Gesundheits-Score
        score = 100
        
        if internet['status'] == 'OFFLINE':
            score -= 50
        elif internet['status'] == 'LIMITED':
            score -= 25
        
        if internet.get('avg_response_time_ms', 0) > 100:
            score -= 10
        
        if bandwidth.get('status') == 'VERY_SLOW':
            score -= 15
        elif bandwidth.get('status') == 'SLOW':
            score -= 5
        
        active_interfaces = sum(1 for i in interfaces if i.status == 'Up')
        if active_interfaces == 0:
            score -= 30
        
        score = max(0, score)
        
        return {
            'network_health_score': score,
            'status': 'HEALTHY' if score >= 80 else 'WARNING' if score >= 50 else 'CRITICAL',
            'interfaces': [
                {
                    'name': i.name,
                    'ip': i.ip_address,
                    'gateway': i.default_gateway,
                    'status': i.status,
                    'speed': i.speed
                }
                for i in interfaces
            ],
            'internet_connectivity': internet,
            'statistics': stats,
            'open_ports_count': len(open_ports),
            'open_ports': open_ports[:20],  # Top 20
            'bandwidth_test': bandwidth,
            'recommendations': self._generate_network_recommendations(score, internet, bandwidth, interfaces)
        }
    
    def _generate_network_recommendations(self, score: int, internet: Dict, bandwidth: Dict, interfaces: List) -> List[str]:
        """Generiert Netzwerk-Empfehlungen"""
        recommendations = []
        
        if internet['status'] == 'OFFLINE':
            recommendations.append("🔴 Keine Internet-Verbindung - Netzwerkkabel/Router prüfen")
        elif internet['status'] == 'LIMITED':
            recommendations.append("⚠️ Eingeschränkte Internet-Verbindung - DNS-Server prüfen")
        
        if internet.get('avg_response_time_ms', 0) > 200:
            recommendations.append("🐌 Hohe Latenz erkannt - Netzwerkauslastung prüfen")
        
        if bandwidth.get('status') == 'VERY_SLOW':
            recommendations.append("📉 Sehr langsame Bandbreite - ISP kontaktieren")
        
        active_interfaces = sum(1 for i in interfaces if i.status == 'Up')
        if active_interfaces == 0:
            recommendations.append("❌ Keine aktiven Netzwerkadapter - Treiber prüfen")
        
        if not recommendations:
            recommendations.append("✅ Netzwerk funktioniert optimal")
        
        return recommendations
