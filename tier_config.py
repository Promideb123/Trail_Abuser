"""
Tier-based Package Configuration
Maps package bandwidth to tier categories with thresholds
3 Tiers based on bandwidth (Mbps):
- Tier 1 (1-20 Mb): Starter, Simple packages
- Tier 2 (21-40 Mb): Mid-range packages
- Tier 3 (41-300 Mb): Premium packages
"""
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional

@dataclass
class TierConfig:
    """Configuration for each package tier"""
    tier_name: str
    bw_range: Tuple[int, int]  # (min, max) Mbps
    bandwidth_mbps: int  # Max bandwidth in Mbps
    threshold_normal: int  # GB - warning threshold
    threshold_fup: int  # GB - FUP enforcement threshold
    threshold_termination: int  # GB - disconnect threshold

# 3-Tier Bandwidth-based configuration
TIER_CONFIG: Dict[str, TierConfig] = {
    # Tier 1: BW 1-20Mb
    "Tier 1": TierConfig(
        tier_name="Tier 1 (1-20 Mb)",
        bw_range=(1, 20),
        bandwidth_mbps=20,
        threshold_normal=800,
        threshold_fup=1024,
        threshold_termination=1024  # 1 TB
    ),
    
    # Tier 2: BW 21-40Mb
    "Tier 2": TierConfig(
        tier_name="Tier 2 (21-40 Mb)",
        bw_range=(21, 40),
        bandwidth_mbps=40,
        threshold_normal=1024,
        threshold_fup=2048,
        threshold_termination=4096  # 4 TB
    ),
    
    # Tier 3: BW 41-300Mb
    "Tier 3": TierConfig(
        tier_name="Tier 3 (41-300 Mb)",
        bw_range=(41, 300),
        bandwidth_mbps=300,
        threshold_normal=2560,
        threshold_fup=3072,
        threshold_termination=5120  # 5 TB
    ),
}


def get_tier_from_bw(bandwidth_mbps: int) -> Optional[str]:
    """Determine tier based on bandwidth (Mbps)"""
    if bandwidth_mbps is None:
        return None
    
    for tier_key, config in TIER_CONFIG.items():
        min_bw, max_bw = config.bw_range
        if min_bw <= bandwidth_mbps <= max_bw:
            return tier_key
    
    return None


def get_tier_from_package_name(package_name: str) -> Optional[str]:
    """Fallback tier based on package name keywords"""
    if package_name is None:
        return None
    
    pkg_upper = str(package_name).upper()
    
    # Premium packages (41-300 Mb)
    if any(kw in pkg_upper for kw in ["SURFER PLUS", "SURFER UP", "CHEETAH", "GAMER", "FREELANCER", "ULTRA", "MEGA", "PREMIUM", "PRO"]):
        return "Tier 3"
    # Mid-range packages (21-40 Mb)
    if any(kw in pkg_upper for kw in ["SIMPLE PLUS", "SURFER PRIME", "SMARTSHOP", "YOUTH", "PLUS", "GOLD", "SILVER"]):
        return "Tier 2"
    # Basic packages (1-20 Mb)
    if any(kw in pkg_upper for kw in ["STARTER", "SIMPLE", "BASIC", "ECONOMY"]):
        return "Tier 1"
    
    return None


def get_tier_config(tier_key: str) -> Optional[TierConfig]:
    """Get tier config by tier key"""
    return TIER_CONFIG.get(tier_key)