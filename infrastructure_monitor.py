"""
Infrastructure Monitor - Load Balancer, Server Pools, Multi-System Monitoring
"""

import subprocess
import json
import logging
import concurrent.futures
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import time

logger = logging.getLogger(__name__)


class ServerHealth(Enum):
    """Server-Gesundheitsstatus"""
    HEALTHY = "Healthy"
    DEGRADED = "Degraded"
    UNHEALTHY = "Unhealthy"
    UNKNOWN = "Unknown"


@dataclass
class ServerNode:
    """Server-Node in einem Pool"""
    hostname: str
    ip_address: str
    port: int
    health_status: ServerHealth = ServerHealth.UNKNOWN
    response_time_ms: float = 0.0
    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    disk_usage: float = 0.0
    uptime_seconds: int = 0
    last_check: Optional[str] = None
    services_running: int = 0
    critical_services_down: List[str] = field(default_factory=list)


@dataclass
class ServerPool:
    """Server-Pool / Load Balancer Pool"""
    name: str
    nodes: List[ServerNode]
    load_balancing_method: str = "Round Robin"
    health_check_interval: int = 60
    total_nodes: int = 0
    healthy_nodes: int = 0
    degraded_nodes: int = 0
    unhealthy_nodes: int = 0


class InfrastructureMonitor:
    """Überwacht IT-Infrastruktur"""
    
    def __init__(self):
        self.server_pools: Dict[str, ServerPool] = {}
        self.monitoring_data: Dict[str, Dict] = {}
    
    def add_server_pool(self, pool_name: str, servers: List[Tuple[str, str, int]]) -> None:
        """Fügt Server-Pool hinzu"""
        nodes = []
        for hostname, ip, port in servers:
            nodes.append(ServerNode(
                hostname=hostname,
                ip_address=ip,
                port=port
            ))
        
        pool = ServerPool(
            name=pool_name,
            nodes=nodes,
            total_nodes=len(nodes)
        )
        
        self.server_pools[pool_name] = pool
        logger.info("Server pool '%s' added with %d nodes", pool_name, len(nodes))
    
    def check_server_health(self, node: ServerNode, timeout: int = 5) -> ServerNode:
        """Prüft Gesundheit eines einzelnen Servers"""
        try:
            # Ping-Test
            start_time = time.time()
            
            result = subprocess.run(
                ["ping", "-n", "1", "-w", str(timeout * 1000), node.ip_address],
                capture_output=True,
                timeout=timeout + 1,
                check=False
            )
            
            response_time = (time.time() - start_time) * 1000
            
            if result.returncode == 0:
                node.response_time_ms = round(response_time, 2)
                
                # Versuche erweiterte Informationen zu holen (nur bei Windows)
                try:
                    # CPU, RAM via WMI (erfordert Berechtigung)
                    ps_command = f"""
                    $computer = '{node.hostname}'
                    try {{
                        $cpu = (Get-WmiObject Win32_Processor -ComputerName $computer -ErrorAction Stop | Measure-Object -Property LoadPercentage -Average).Average
                        $os = Get-WmiObject Win32_OperatingSystem -ComputerName $computer -ErrorAction Stop
                        $mem = [math]::Round((($os.TotalVisibleMemorySize - $os.FreePhysicalMemory) / $os.TotalVisibleMemorySize) * 100, 1)
                        
                        [PSCustomObject]@{{
                            CPU = $cpu
                            Memory = $mem
                            Uptime = (Get-Date) - $os.ConvertToDateTime($os.LastBootUpTime)
                        }} | ConvertTo-Json
                    }} catch {{
                        [PSCustomObject]@{{CPU=0;Memory=0;Uptime=0}} | ConvertTo-Json
                    }}
                    """
                    
                    result = subprocess.run(
                        ["powershell", "-Command", ps_command],
                        capture_output=True,
                        timeout=10,
                        check=False
                    )
                    
                    if result.returncode == 0:
                        output = result.stdout.decode('utf-8', errors='ignore').strip()
                        data = json.loads(output) if output else {}
                        
                        node.cpu_usage = data.get('CPU', 0)
                        node.memory_usage = data.get('Memory', 0)
                        
                        uptime_data = data.get('Uptime', {})
                        if isinstance(uptime_data, dict):
                            node.uptime_seconds = uptime_data.get('TotalSeconds', 0)
                    
                except (subprocess.TimeoutExpired, json.JSONDecodeError, Exception):
                    pass
                
                # Gesundheitsstatus basierend auf Metriken
                if response_time < 100 and node.cpu_usage < 80 and node.memory_usage < 90:
                    node.health_status = ServerHealth.HEALTHY
                elif response_time < 500 and node.cpu_usage < 95 and node.memory_usage < 95:
                    node.health_status = ServerHealth.DEGRADED
                else:
                    node.health_status = ServerHealth.UNHEALTHY
                
            else:
                node.health_status = ServerHealth.UNHEALTHY
                node.response_time_ms = 0
            
            node.last_check = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
        except subprocess.TimeoutExpired:
            node.health_status = ServerHealth.UNHEALTHY
            node.response_time_ms = 0
            node.last_check = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        except Exception as e:
            logger.error("Health check error for %s: %s", node.hostname, str(e))
            node.health_status = ServerHealth.UNKNOWN
        
        return node
    
    def monitor_server_pool(self, pool_name: str, parallel: bool = True) -> ServerPool:
        """Überwacht alle Server in einem Pool"""
        if pool_name not in self.server_pools:
            raise ValueError(f"Server pool '{pool_name}' not found")
        
        pool = self.server_pools[pool_name]
        
        if parallel:
            # Parallele Überwachung
            with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
                futures = {executor.submit(self.check_server_health, node): node for node in pool.nodes}
                
                for future in concurrent.futures.as_completed(futures):
                    try:
                        updated_node = future.result()
                        # Node aktualisieren
                        for i, node in enumerate(pool.nodes):
                            if node.hostname == updated_node.hostname:
                                pool.nodes[i] = updated_node
                                break
                    except Exception as e:
                        logger.error("Error monitoring node: %s", str(e))
        else:
            # Sequentielle Überwachung
            for i, node in enumerate(pool.nodes):
                pool.nodes[i] = self.check_server_health(node)
        
        # Pool-Statistiken aktualisieren
        pool.healthy_nodes = sum(1 for n in pool.nodes if n.health_status == ServerHealth.HEALTHY)
        pool.degraded_nodes = sum(1 for n in pool.nodes if n.health_status == ServerHealth.DEGRADED)
        pool.unhealthy_nodes = sum(1 for n in pool.nodes if n.health_status == ServerHealth.UNHEALTHY)
        
        self.server_pools[pool_name] = pool
        
        logger.info(
            "Pool '%s' status: %d healthy, %d degraded, %d unhealthy",
            pool_name, pool.healthy_nodes, pool.degraded_nodes, pool.unhealthy_nodes
        )
        
        return pool
    
    def get_pool_health_report(self, pool_name: str) -> Dict:
        """Erstellt Gesundheitsbericht für Server-Pool"""
        if pool_name not in self.server_pools:
            return {'error': f"Pool '{pool_name}' not found"}
        
        pool = self.server_pools[pool_name]
        
        # Gesundheits-Score
        healthy_percentage = (pool.healthy_nodes / max(pool.total_nodes, 1)) * 100
        
        if healthy_percentage >= 90:
            pool_status = "EXCELLENT"
        elif healthy_percentage >= 70:
            pool_status = "GOOD"
        elif healthy_percentage >= 50:
            pool_status = "DEGRADED"
        else:
            pool_status = "CRITICAL"
        
        # Durchschnittswerte
        avg_response_time = sum(n.response_time_ms for n in pool.nodes if n.health_status != ServerHealth.UNHEALTHY) / max(pool.healthy_nodes + pool.degraded_nodes, 1)
        avg_cpu = sum(n.cpu_usage for n in pool.nodes) / max(pool.total_nodes, 1)
        avg_memory = sum(n.memory_usage for n in pool.nodes) / max(pool.total_nodes, 1)
        
        return {
            'pool_name': pool.name,
            'pool_status': pool_status,
            'healthy_percentage': round(healthy_percentage, 1),
            'total_nodes': pool.total_nodes,
            'healthy_nodes': pool.healthy_nodes,
            'degraded_nodes': pool.degraded_nodes,
            'unhealthy_nodes': pool.unhealthy_nodes,
            'avg_response_time_ms': round(avg_response_time, 2),
            'avg_cpu_usage': round(avg_cpu, 1),
            'avg_memory_usage': round(avg_memory, 1),
            'nodes': [
                {
                    'hostname': n.hostname,
                    'ip': n.ip_address,
                    'port': n.port,
                    'health': n.health_status.value,
                    'response_time_ms': n.response_time_ms,
                    'cpu_usage': n.cpu_usage,
                    'memory_usage': n.memory_usage,
                    'last_check': n.last_check
                }
                for n in pool.nodes
            ],
            'recommendations': self._generate_pool_recommendations(pool, pool_status)
        }
    
    def _generate_pool_recommendations(self, pool: ServerPool, status: str) -> List[str]:
        """Generiert Empfehlungen für Server-Pool"""
        recommendations = []
        
        if status == "CRITICAL":
            recommendations.append(f"🚨 Kritisch: Nur {pool.healthy_nodes} von {pool.total_nodes} Servern sind gesund!")
        
        if pool.unhealthy_nodes > 0:
            recommendations.append(f"❌ {pool.unhealthy_nodes} Server nicht erreichbar - sofort prüfen")
        
        if pool.degraded_nodes > 0:
            recommendations.append(f"⚠️ {pool.degraded_nodes} Server mit Performance-Problemen")
        
        # Hohe CPU/RAM bei einzelnen Nodes
        high_cpu_nodes = [n for n in pool.nodes if n.cpu_usage > 90]
        if high_cpu_nodes:
            recommendations.append(f"🔥 {len(high_cpu_nodes)} Server mit >90% CPU-Auslastung")
        
        high_mem_nodes = [n for n in pool.nodes if n.memory_usage > 90]
        if high_mem_nodes:
            recommendations.append(f"💾 {len(high_mem_nodes)} Server mit >90% RAM-Auslastung")
        
        # Langsame Response Times
        slow_nodes = [n for n in pool.nodes if n.response_time_ms > 200 and n.health_status != ServerHealth.UNHEALTHY]
        if slow_nodes:
            recommendations.append(f"🐌 {len(slow_nodes)} Server mit hoher Latenz (>200ms)")
        
        if not recommendations:
            recommendations.append("✅ Server-Pool läuft optimal")
        
        return recommendations
    
    def monitor_all_pools(self) -> Dict:
        """Überwacht alle registrierten Server-Pools"""
        results = {}
        
        for pool_name in self.server_pools.keys():
            try:
                self.monitor_server_pool(pool_name, parallel=True)
                results[pool_name] = self.get_pool_health_report(pool_name)
            except Exception as e:
                logger.error("Error monitoring pool %s: %s", pool_name, str(e))
                results[pool_name] = {'error': str(e)}
        
        # Gesamt-Übersicht
        total_nodes = sum(p.total_nodes for p in self.server_pools.values())
        total_healthy = sum(p.healthy_nodes for p in self.server_pools.values())
        total_degraded = sum(p.degraded_nodes for p in self.server_pools.values())
        total_unhealthy = sum(p.unhealthy_nodes for p in self.server_pools.values())
        
        overall_health_percentage = (total_healthy / max(total_nodes, 1)) * 100
        
        return {
            'pools': results,
            'summary': {
                'total_pools': len(self.server_pools),
                'total_nodes': total_nodes,
                'healthy_nodes': total_healthy,
                'degraded_nodes': total_degraded,
                'unhealthy_nodes': total_unhealthy,
                'overall_health_percentage': round(overall_health_percentage, 1),
                'status': 'HEALTHY' if overall_health_percentage >= 80 else 'WARNING' if overall_health_percentage >= 60 else 'CRITICAL'
            }
        }
    
    def compare_servers(self, hostnames: List[str]) -> Dict:
        """Vergleicht mehrere Server"""
        comparison = {
            'servers': [],
            'metrics_comparison': {},
            'anomalies': []
        }
        
        # Sammle Daten von allen Servern
        for hostname in hostnames:
            # Finde Server in Pools
            server_found = False
            for pool in self.server_pools.values():
                for node in pool.nodes:
                    if node.hostname == hostname:
                        comparison['servers'].append({
                            'hostname': node.hostname,
                            'cpu': node.cpu_usage,
                            'memory': node.memory_usage,
                            'response_time': node.response_time_ms,
                            'health': node.health_status.value
                        })
                        server_found = True
                        break
                if server_found:
                    break
        
        if len(comparison['servers']) < 2:
            return {'error': 'Not enough servers for comparison'}
        
        # Berechne Durchschnitte
        avg_cpu = sum(s['cpu'] for s in comparison['servers']) / len(comparison['servers'])
        avg_memory = sum(s['memory'] for s in comparison['servers']) / len(comparison['servers'])
        avg_response = sum(s['response_time'] for s in comparison['servers']) / len(comparison['servers'])
        
        comparison['metrics_comparison'] = {
            'avg_cpu': round(avg_cpu, 1),
            'avg_memory': round(avg_memory, 1),
            'avg_response_time': round(avg_response, 2)
        }
        
        # Finde Anomalien (>20% Abweichung vom Durchschnitt)
        for server in comparison['servers']:
            if abs(server['cpu'] - avg_cpu) > 20:
                comparison['anomalies'].append(f"{server['hostname']}: CPU-Abweichung ({server['cpu']}% vs {round(avg_cpu,1)}% Durchschnitt)")
            
            if abs(server['memory'] - avg_memory) > 20:
                comparison['anomalies'].append(f"{server['hostname']}: RAM-Abweichung ({server['memory']}% vs {round(avg_memory,1)}% Durchschnitt)")
        
        return comparison


class BatchScanner:
    """Batch-Scanning mehrerer Systeme"""
    
    def __init__(self):
        self.scan_results: Dict[str, Dict] = {}
    
    def scan_multiple_systems(
        self,
        systems: List[Tuple[str, str]],
        checks: List[str] = None
    ) -> Dict:
        """Scannt mehrere Systeme parallel
        
        Args:
            systems: Liste von (hostname, ip) Tuples
            checks: Liste der durchzuführenden Checks (cpu, memory, disk, services)
        """
        if checks is None:
            checks = ['cpu', 'memory', 'disk', 'services']
        
        results = {}
        
        def scan_system(hostname: str, ip: str) -> Dict:
            """Scannt ein einzelnes System"""
            system_result = {
                'hostname': hostname,
                'ip': ip,
                'scan_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'checks': {}
            }
            
            try:
                # Ping-Test
                ping_result = subprocess.run(
                    ["ping", "-n", "1", "-w", "2000", ip],
                    capture_output=True,
                    timeout=3,
                    check=False
                )
                
                if ping_result.returncode != 0:
                    system_result['status'] = 'UNREACHABLE'
                    return system_result
                
                system_result['status'] = 'REACHABLE'
                
                # Weitere Checks (vereinfacht - erfordert Remote-Zugriff)
                if 'cpu' in checks:
                    system_result['checks']['cpu'] = {'status': 'NOT_IMPLEMENTED', 'value': 0}
                
                if 'memory' in checks:
                    system_result['checks']['memory'] = {'status': 'NOT_IMPLEMENTED', 'value': 0}
                
                if 'disk' in checks:
                    system_result['checks']['disk'] = {'status': 'NOT_IMPLEMENTED', 'value': 0}
                
                if 'services' in checks:
                    system_result['checks']['services'] = {'status': 'NOT_IMPLEMENTED', 'count': 0}
                
            except Exception as e:
                system_result['status'] = 'ERROR'
                system_result['error'] = str(e)
            
            return system_result
        
        # Paralleles Scannen
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = {executor.submit(scan_system, hostname, ip): hostname for hostname, ip in systems}
            
            for future in concurrent.futures.as_completed(futures):
                hostname = futures[future]
                try:
                    result = future.result()
                    results[hostname] = result
                except Exception as e:
                    logger.error("Error scanning %s: %s", hostname, str(e))
                    results[hostname] = {'status': 'ERROR', 'error': str(e)}
        
        # Zusammenfassung
        reachable = sum(1 for r in results.values() if r.get('status') == 'REACHABLE')
        unreachable = sum(1 for r in results.values() if r.get('status') == 'UNREACHABLE')
        errors = sum(1 for r in results.values() if r.get('status') == 'ERROR')
        
        return {
            'total_systems': len(systems),
            'reachable': reachable,
            'unreachable': unreachable,
            'errors': errors,
            'systems': results,
            'scan_completed': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
