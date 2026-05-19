"""
Main Entry Point - Abuser Detection System
"""
import sys
import pandas as pd
from detector import AbuseDetector, ClientUsage, AbuseLevel
from data_loader import load_from_excel, df_to_clients, export_report, print_detailed_report
from tier_config import TIER_CONFIG

def main():
    print("=" * 70)
    print("       BANDWIDTH ABUSE DETECTION SYSTEM")
    print("=" * 70)
    
    # Show tier configuration
    print("\n📦 TIER CONFIGURATION:")
    print("-" * 70)
    print(f"{'Tier':<20} {'BW Range':<12} {'Pkg Value':<12} {'Normal':<10} {'FUP':<10} {'Terminate':<10}")
    print("-" * 70)
    for name, cfg in TIER_CONFIG.items():
        print(f"{name:<20} {cfg.bw_range[0]}-{cfg.bw_range[1]:<10}Mb "
              f"{cfg.pkg_value_range[0]}-{cfg.pkg_value_range[1]:<10} "
              f"{cfg.threshold_normal}GB  {cfg.threshold_fup}GB  {cfg.threshold_termination}GB")
    print("-" * 70)
    
    # Load data - try to find Excel file in parent directory or current dir
    excel_paths = [
        "../Package Information@31Mar26-Sent to Team.xlsx",
        "Package Information@31Mar26-Sent to Team.xlsx",
        "../testtttttttttttt.xlsx",
        "testtttttttttttt.xlsx"
    ]
    
    df = None
    for path in excel_paths:
        try:
            df = load_from_excel(path)
            print(f"\n✅ Loaded data from: {path}")
            print(f"   Rows: {len(df)}, Columns: {len(df.columns)}")
            print(f"   Columns: {df.columns.tolist()}")
            break
        except Exception as e:
            print(f"❌ Error loading {path}: {e}")
    
    if df is None:
        # Use sample data for demo
        df = create_sample_data()
        print(f"\n📋 Using sample data for demonstration")
    
    # Convert to clients
    try:
        clients = df_to_clients(df)
        print(f"\n✅ Converted {len(clients)} clients")
    except Exception as e:
        print(f"❌ Error converting data: {e}")
        clients = create_sample_clients()
        print(f"   Using sample clients instead")
    
    # Run detection
    detector = AbuseDetector()
    results = detector.analyze_clients(clients)
    
    # Print summary
    print(detector.get_summary(results))
    
    # Print detailed reports
    print_detailed_report(results)
    
    # Export results
    output_file = "abuse_detection_report.xlsx"
    try:
        export_report(detector.all_clients, output_file)
        print(f"\n✅ Full report exported to: {output_file}")
    except Exception as e:
        print(f"\n❌ Could not export: {e}")
    
    # Export priority abusers
    priority_file = "priority_abusers.xlsx"
    try:
        priority_list = [r for r in detector.detected_abusers if r.priority <= 2]
        export_report(priority_list, priority_file)
        print(f"✅ Priority abuser report: {priority_file}")
    except Exception as e:
        print(f"❌ Could not export priority list: {e}")
    
    print("\n" + "=" * 70)
    print("                    DETECTION COMPLETE")
    print("=" * 70)

def create_sample_data():
    """Create sample Excel-like data for testing"""
    data = {
        'ClientID': [f'CL{i:04d}' for i in range(1, 21)],
        'BRAS_ID': [f'10.0.{i}.1' for i in range(1, 21)],
        'Bandwidth': [10, 15, 25, 35, 50, 100, 20, 30, 45, 80, 
                      12, 22, 38, 60, 150, 18, 28, 42, 90, 200],
        'Package': [550, 600, 700, 850, 1100, 1500, 580, 720, 950, 1300,
                   520, 680, 920, 1050, 2000, 590, 750, 980, 1400, 3500],
        'Usage_GB': [850, 950, 1300, 1500, 2700, 3200, 780, 1100, 2100, 4500,
                    600, 1400, 1800, 2800, 3800, 900, 1600, 2400, 4200, 5200]
    }
    return pd.DataFrame(data)

def create_sample_clients():
    """Create sample client list for testing"""
    return [
        ClientUsage("CL0001", "10.0.1.1", 10, 550, 850),
        ClientUsage("CL0002", "10.0.2.1", 15, 600, 950),
        ClientUsage("CL0003", "10.0.3.1", 25, 700, 1300),
        ClientUsage("CL0004", "10.0.4.1", 35, 850, 1500),
        ClientUsage("CL0005", "10.0.5.1", 50, 1100, 2700),
        ClientUsage("CL0006", "10.0.6.1", 100, 1500, 3200),
        ClientUsage("CL0007", "10.0.7.1", 20, 580, 780),
        ClientUsage("CL0008", "10.0.8.1", 30, 720, 1100),
        ClientUsage("CL0009", "10.0.9.1", 45, 950, 2100),
        ClientUsage("CL0010", "10.0.10.1", 80, 1300, 4500),
        ClientUsage("CL0011", "10.0.11.1", 12, 520, 600),
        ClientUsage("CL0012", "10.0.12.1", 22, 680, 1400),
        ClientUsage("CL0013", "10.0.13.1", 38, 920, 1800),
        ClientUsage("CL0014", "10.0.14.1", 60, 1050, 2800),
        ClientUsage("CL0015", "10.0.15.1", 150, 2000, 3800),
    ]

if __name__ == "__main__":
    main()