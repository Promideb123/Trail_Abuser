"""
Abuser Detection Engine
Analyzes client usage against tier thresholds
"""
from enum import Enum
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from tier_config import TIER_CONFIG, get_tier_from_bw, TierConfig, get_tier_from_package_name, get_tier_config

class AbuseLevel(Enum):
    """Classification of abuse severity"""
    NORMAL = "Normal"
    WARNING = "Warning - Approaching FUP"
    FUP = "FUP - Fair Use Exceeded"
    TERMINATION = "Termination Required"

@dataclass
class ClientUsage:
    """Client usage data"""
    client_id: str
    bras_id: str  # Loopback address
    client_ip: str  # Client IP address (for MikroTik targeting)
    package_name: str  # Package name from billing system
    bandwidth_mbps: int  # Bandwidth in Mbps
    package_value: int  # Package price in BDT
    total_usage_gb: float  # Total usage in GB
    current_month_gb: float = 0.0
    
@dataclass
class AbuseReport:
    """Result of abuse detection"""
    client_id: str
    bras_id: str
    client_ip: str
    package_name: str
    tier: str
    tier_bandwidth: int  # Tier's bandwidth
    total_usage_gb: float
    abuse_level: AbuseLevel
    threshold_exceeded_pct: float
    recommendation: str
    priority: int = 1  # 1=highest priority

class AbuseDetector:
    """Main detector class"""
    
    def __init__(self):
        self.tier_config = TIER_CONFIG
        self.detected_abusers: List[AbuseReport] = []
        self.all_clients: List[AbuseReport] = []
    
    def classify_client(self, client: ClientUsage) -> AbuseReport:
        """Classify a single client"""
        # PRIMARY: Determine tier from bandwidth
        tier_key = get_tier_from_bw(client.bandwidth_mbps)
        
        if tier_key is None:
            # Fallback: try package name
            tier_key = get_tier_from_package_name(client.package_name)
        
        if tier_key is None:
            # Final fallback: use bandwidth ranges
            if client.bandwidth_mbps <= 20:
                tier_key = "Tier 1"
            elif client.bandwidth_mbps <= 40:
                tier_key = "Tier 2"
            else:
                tier_key = "Tier 3"
        
        config = get_tier_config(tier_key)
        
        if config is None:
            return AbuseReport(
                client_id=client.client_id,
                bras_id=client.bras_id,
                client_ip=client.client_ip,
                package_name=client.package_name,
                tier="Unclassified",
                tier_bandwidth=client.bandwidth_mbps,
                total_usage_gb=client.total_usage_gb,
                abuse_level=AbuseLevel.NORMAL,
                threshold_exceeded_pct=0.0,
                recommendation="Manual review required"
            )
        
        tier_bandwidth = config.bandwidth_mbps
        threshold_termination = config.threshold_termination
        threshold_fup = config.threshold_fup
        threshold_normal = config.threshold_normal
        
        # Calculate percentage of FUP threshold
        fup_pct = (client.total_usage_gb / config.threshold_fup) * 100
        
        # Classify abuse level
        if client.total_usage_gb >= config.threshold_termination:
            abuse_level = AbuseLevel.TERMINATION
            priority = 1
            recommendation = f"TERMINATE - Usage {client.total_usage_gb:.1f}GB exceeds termination threshold {config.threshold_termination}GB"
        elif client.total_usage_gb >= config.threshold_fup:
            abuse_level = AbuseLevel.FUP
            priority = 2
            recommendation = f"Apply FUP policy - Usage {client.total_usage_gb:.1f}GB exceeds FUP threshold {config.threshold_fup}GB"
        elif client.total_usage_gb >= config.threshold_normal:
            abuse_level = AbuseLevel.WARNING
            priority = 3
            recommendation = f"Warning issued - Usage approaching FUP threshold"
        else:
            abuse_level = AbuseLevel.NORMAL
            priority = 4
            recommendation = f"Normal usage - {client.total_usage_gb:.1f}GB / {config.threshold_fup}GB"
        
        return AbuseReport(
            client_id=client.client_id,
            bras_id=client.bras_id,
            client_ip=client.client_ip,
            package_name=client.package_name,
            tier=config.tier_name,
            tier_bandwidth=tier_bandwidth,
            total_usage_gb=client.total_usage_gb,
            abuse_level=abuse_level,
            threshold_exceeded_pct=max(0, fup_pct - 100),
            recommendation=recommendation,
            priority=priority
        )
    
    def analyze_clients(self, clients: List[ClientUsage]) -> Dict[str, List[AbuseReport]]:
        """Analyze all clients and return categorized results"""
        self.all_clients = []
        self.detected_abusers = []
        
        results = {
            "all": [],
            "termination": [],
            "fup": [],
            "warning": [],
            "normal": []
        }
        
        for client in clients:
            report = self.classify_client(client)
            self.all_clients.append(report)
            results["all"].append(report)
            
            if report.abuse_level == AbuseLevel.TERMINATION:
                results["termination"].append(report)
            elif report.abuse_level == AbuseLevel.FUP:
                results["fup"].append(report)
            elif report.abuse_level == AbuseLevel.WARNING:
                results["warning"].append(report)
            else:
                results["normal"].append(report)
        
        self.detected_abusers = (
            results["termination"] + 
            results["fup"] + 
            results["warning"]
        )
        
        return results
    
    def get_summary(self, results: Dict[str, List[AbuseReport]]) -> str:
        """Generate summary report"""
        total = len(results["all"])
        summary = f"""
╔════════════════════════════════════════════════════════════════╗
║                    ABUSE DETECTION SUMMARY                     ║
╠════════════════════════════════════════════════════════════════╣
║  Total Clients Analyzed: {total:>38} ║
║  ─────────────────────────────────────────────────────────────  ║
║  Termination Required: {len(results["termination"]):>38} ║
║  FUP Enforcement:      {len(results["fup"]):>38} ║
║  Warning:               {len(results["warning"]):>38} ║
║  Normal:                {len(results["normal"]):>38} ║
║  ─────────────────────────────────────────────────────────────  ║
║  Potential Abusers:     {len(self.detected_abusers):>38} ║
╚════════════════════════════════════════════════════════════════╝
"""
        return summary