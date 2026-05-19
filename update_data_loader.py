"""Data loading utilities for ISP Abuse Detection"""
import pandas as pd
from typing import List, Dict
from detector import ClientUsage, AbuseResult

def load_from_excel(filepath, sheet_name=0):
    df = pd.read_excel(filepath, sheet_name=sheet_name)
    return df

def auto_detect_columns(df):
    col_map = {}
    cols_lower = {c.lower(): c for c in df.columns}
    
    for name in ["client_id", "clientid", "username", "user", "account"]:
        if name in cols_lower:
            col_map["client_id"] = cols_lower[name]
            break
    else:
        col_map["client_id"] = df.columns[0]
    
    for name in ["bras_id", "bras", "loopback", "nas", "server"]:
        if name in cols_lower:
            col_map["bras_id"] = cols_lower[name]
            break
    else:
        col_map["bras_id"] = df.columns[1] if len(df.columns) > 1 else df.columns[0]
    
    for name in ["package_name", "package", "plan_name", "plan", "profile"]:
        if name in cols_lower:
            col_map["package_name"] = cols_lower[name]
            break
    
    for name in ["bandwidth", "bw", "speed", "mbps"]:
        if name in cols_lower:
            col_map["bandwidth"] = cols_lower[name]
            break
    
    for name in ["package_value", "price", "amount", "bdt"]:
        if name in cols_lower:
            col = cols_lower[name]
            if df[col].dtype in ["int64", "float64"] or _is_numeric_column(df[col]):
                col_map["package_value"] = col
                break
    
    for name in ["total_usage", "usage", "total_gb", "data_usage"]:
        if name in cols_lower:
            col_map["usage"] = cols_lower[name]
            break
    
    for name in ["client_ip", "ip", "ip_address"]:
        if name in cols_lower:
            col_map["client_ip"] = cols_lower[name]
            break
    
    return col_map

def _is_numeric_column(series):
    numeric_count = pd.to_numeric(series, errors="coerce").notna().sum()
    return numeric_count / len(series) > 0.5

def df_to_clients(df):
    clients = []
    col_map = auto_detect_columns(df)
    
    for _, row in df.iterrows():
        client_id = str(row[col_map["client_id"]])
        bras_id = str(row[col_map["bras_id"]])
        client_ip = str(row.get(col_map.get("client_ip", "client_ip"), client_id))
        pkg_name = str(row[col_map["package_name"]]) if "package_name" in col_map else "Unknown"
        
        bw_raw = row.get(col_map.get("bandwidth"), 20)
        try:
            bandwidth = int(float(bw_raw))
        except:
            bandwidth = 20
        
        pkg_raw = row.get(col_map.get("package_value", col_map.get("package", None)), 500)
        try:
            package_value = int(float(pkg_raw))
        except:
            package_value = 500
        
        usage_raw = row.get(col_map.get("usage", "Usage_GB"), 0)
        try:
            usage = float(usage_raw)
        except:
            usage = 0.0
        
        client = ClientUsage(client_id=client_id, bras_id=bras_id, client_ip=client_ip,
            package_name=pkg_name, bandwidth_mbps=bandwidth, package_value=package_value, total_usage_gb=usage)
        clients.append(client)
    
    return clients

def export_report(reports, filepath):
    data = []
    for r in reports:
        data.append({"Client ID": r.client_id, "BRAS": r.bras_id, "Package": r.package_name,
            "Tier": r.tier, "Usage": r.total_usage_gb, "Abuse Level": r.abuse_level.value,
            "Exceeded": r.threshold_exceeded_pct, "Recommendation": r.recommendation})
    pd.DataFrame(data).to_excel(filepath, index=False)

def print_detailed_report(results: List[AbuseResult]):
    """Print detailed abuse report for flagged clients"""
    if not results:
        print("\n No abuse detected!")
        return
    
    sorted_results = sorted(results, key=lambda x: x.priority)
    
    print("\n DETAILED ABUSE REPORT")
    print("=" * 100)
    print(f"{'Priority':<10} {'Client ID':<15} {'Package':<25} {'Usage':<12} {'Exceed%':<10} {'Level':<10} {'Action'}")
    print("-" * 100)
    
    for r in sorted_results:
        abuse_icon = "[CRITICAL]" if r.abuse_level.value == "CRITICAL" else "[HIGH]" if r.abuse_level.value == "HIGH" else "[MEDIUM]"
        print(f"{r.priority:<10} {r.client_id:<15} {r.package_name:<25} "
              f"{r.total_usage_gb:<12.2f} {r.threshold_exceeded_pct:<10.1f} "
              f"{abuse_icon:<10} {r.recommendation}")
    print("-" * 100)
    print(f"Total flagged: {len(results)} clients")