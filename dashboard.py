"""
Streamlit Dashboard for Abuser Detection
Visualize client abuse analysis results
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from detector import AbuseDetector, ClientUsage, AbuseLevel, AbuseReport
from data_loader import load_from_excel, export_report
from mikrotik_connector import MikroTikConnector
from typing import Dict, List

# Initialize MikroTik connector
mikrotik = MikroTikConnector()

st.set_page_config(
    page_title="ISP Abuse Detection Dashboard",
    page_icon="🚨",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    /* Main page background - BLACK */
    .stApp {
        background-color: #121212;
    }
    
    /* Metric card backgrounds - dark gray */
    [data-testid="stMetric"] {
        background-color: #1E1E1E;
        border: 1px solid #333333;
        padding: 15px;
        border
    }
    
    [data-testid="stMetricLabel"] {
        color: #FFFFFF !important;
        font-weight: 600;
    }
    
    [data-testid="stMetricValue"] {
        color: #FFFFFF !important;
        font-weight: 700;
        font-size: 28px;
    }
    
    /* Headers - white text */
    h1, h2, h3 {
        color: #FFFFFF;
    }
    
    /* Sidebar - darker black */
    [data-testid="stSidebar"] {
        background-color: #00FF00;
    }
    
    /* Body text - white */
    body, .stText, p, span {
        color: #FFFFFF;
    }
    
    /* Dataframe - dark theme */
    [data-testid="stDataFrame"] {
        background-color: #1E1E1E;
    }
    
    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        background-color: #1E1E1E;
    }
    
    /* Info boxes */
    .stAlert {
        background-color: #1E1E1E;
    }
</style>
""", unsafe_allow_html=True)

def create_status_color(level: str) -> str:
    """Return color for abuse level"""
    colors = {
        "Termination Required": "#FF4444",
        "FUP - Fair Use Exceeded": "#FF8800",
        "Warning - Approaching FUP": "#FFAA00",
        "Normal": "#00AA44"
    }
    return colors.get(level, "#88FF88")

def render_metrics(results: Dict[str, List[AbuseReport]], detector: AbuseDetector):
    """Render summary metrics"""
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric("Total Clients", len(results["all"]))
    with col2:
        st.metric("🔴 Termination", len(results["termination"]))
    with col3:
        st.metric("🟠 FUP Enforcement", len(results["fup"]))
    with col4:
        st.metric("🟡 Warnings", len(results["warning"]))
    with col5:
        st.metric("🟢 Normal", len(results["normal"]))

def render_charts(results: Dict[str, List[AbuseReport]]):
    """Render visualization charts"""
    col1, col2 = st.columns(2)
    
    # Pie chart - Distribution
    with col1:
        st. subheader("📊 Client Distribution by Abuse Level")
        pie_data = {
            'Level': ['Termination', 'FUP', 'Warning', 'Normal'],
            'Count': [
                len(results["termination"]),
                len(results["fup"]),
                len(results["warning"]),
                len(results["normal"])
            ]
        }
        pie_df = pd.DataFrame(pie_data)
        pie_df = pie_df[pie_df['Count'] > 0]  # Remove zero values
        
        if not pie_df.empty:
            fig = px.pie(
                pie_df, 
                values='Count', 
                names='Level',
                color='Level',
                color_discrete_map={
                    'Termination': '#E53935',  # Red
                    'FUP': '#1E88E5',          # Blue
                    'Warning': '#7B1FA2',      # Purple
                    'Normal': '#00ACC1'        # Cyan
                },
                hole=0.4
            )
            fig.update_layout(showlegend=True)
            st.plotly_chart(fig, width=800)
    
    # Bar chart - By Tier
    with col2:
        st.subheader("📈 Usage by Tier")
        tier_usage = {}
        for report in results["all"]:
            tier = report.tier
            if tier not in tier_usage:
                tier_usage[tier] = 0
            tier_usage[tier] += report.total_usage_gb
        
        if tier_usage:
            tier_df = pd.DataFrame([
                {'Tier': tier, 'Total Usage (GB)': usage}
                for tier, usage in tier_usage.items()
            ])
            fig = px.bar(
                tier_df, 
                x='Tier', 
                y='Total Usage (GB)',
                color='Tier',
                color_discrete_sequence=['#1976D2', '#7B1FA2', '#00ACC1', '#D81B60']
            )
            st.plotly_chart(fig, width='stretch')

def render_client_table(results: Dict[str, List[AbuseReport]], detector: AbuseDetector):
    """Render detailed client table with filters"""
    st.subheader("👥 Client Details")
    
    # Filters
    col1, col2, col3 = st.columns(3)
    
    with col1:
        level_filter = st.multiselect(
            "Filter by Abuse Level",
            options=["Termination Required", "FUP - Fair Use Exceeded", 
                     "Warning - Approaching FUP", "Normal"],
            default=["Termination Required", "FUP - Fair Use Exceeded", 
                     "Warning - Approaching FUP"]
        )
    
    with col2:
        tier_filter = st.multiselect(
            "Filter by Tier",
            options=list(set([r.tier for r in results["all"]])),
            default=list(set([r.tier for r in results["all"]]))
        )
    
    with col3:
        bras_filter = st.multiselect(
            "Filter by BRAS",
            options=list(set([r.bras_id for r in results["all"]])),
            default=list(set([r.bras_id for r in results["all"]]))
        )
    
    # Build table data
    table_data = []
    for report in results["all"]:
        if report.abuse_level.value in level_filter:
            if report.tier in tier_filter:
                if report.bras_id in bras_filter:
                    table_data.append({
                        "Priority": report.priority,
                        "Client ID": report.client_id,
                        "BRAS": report.bras_id,
                        "Package": report.package_name,
                        "Tier": report.tier,
                        "Usage (GB)": f"{report.total_usage_gb:,.1f}",
                        "Level": report.abuse_level.value,
                        "Exceeded %": f"{report.threshold_exceeded_pct:.1f}%",
                        "Recommendation": report.recommendation
                    })
    
    if table_data:
        df = pd.DataFrame(table_data)
        
        # Add color column for display
        df['Color'] = df['Level'].map({
            'Termination Required': '🔴',
            'FUP - Fair Use Exceeded': '🟠',
            'Warning - Approaching FUP': '🟡',
            'Normal': '🟢'
        })
        
        # Reorder columns with color first
        cols = ['Color'] + [c for c in df.columns if c != 'Color']
        df = df[cols]
        
        st.dataframe(
            df,
            width='stretch',
            height=400,
            hide_index=True
        )
        
        # Download button
        csv = df.to_csv(index=False)
        st.download_button(
            "📥 Download Filtered Report (CSV)",
            csv,
            "abuse_report_filtered.csv",
            "text/csv"
        )
    else:
        st.info("No clients match the selected filters.")

def render_bras_summary(results: Dict[str, List[AbuseReport]]):
    """Show summary by BRAS"""
    st.subheader("🖥️ Abuse Summary by BRAS")
    
    bras_stats = {}
    for report in results["all"]:
        bras = report.bras_id
        if bras not in bras_stats:
            bras_stats[bras] = {
                'total': 0,
                'termination': 0,
                'fup': 0,
                'warning': 0,
                'normal': 0
            }
        bras_stats[bras]['total'] += 1
        level = report.abuse_level.value
        if level == "Termination Required":
            bras_stats[bras]['termination'] += 1
        elif level == "FUP - Fair Use Exceeded":
            bras_stats[bras]['fup'] += 1
        elif level == "Warning - Approaching FUP":
            bras_stats[bras]['warning'] += 1
        else:
            bras_stats[bras]['normal'] += 1
    
    bras_df = pd.DataFrame([
        {
            'BRAS': bras,
            'Total': stats['total'],
            'Termination': stats['termination'],
            'FUP': stats['fup'],
            'Warning': stats['warning'],
            'Normal': stats['normal']
        }
        for bras, stats in bras_stats.items()
    ])
    
    if not bras_df.empty:
        st.dataframe(bras_df, width='stretch')

# BRAS Configuration Section
def render_bras_config():
    """Render BRAS SSH configuration form"""
    st.sidebar.markdown("---")
    st.sidebar.header("🖥️ BRAS SSH Config")
    
    with st.sidebar.expander("Configure BRAS Connections", expanded=False):
        bras_ip = st.text_input("BRAS IP Address", placeholder="10.0.0.1")
        username = st.text_input("Username", placeholder="admin")
        password = st.text_input("Password", type="password")
        
        if st.button("Add BRAS", use_container_width=True):
            if bras_ip and username and password:
                mikrotik.add_bras(bras_ip, username, password)
                st.sidebar.success(f"✅ Added BRAS: {bras_ip}")
            else:
                st.sidebar.error("Please fill all fields")

def render_capping_panel(results: Dict[str, List[AbuseReport]]):
    """Render bandwidth capping controls"""
    st.markdown("---")
    st.subheader("⚡ Bandwidth Capping")
    
    # Get abuser clients
    abuser_clients = results["termination"] + results["fup"] + results["warning"]
    
    if not abuser_clients:
        st.info("No clients require capping")
        return
    
    # Create selection options
    options = [f"{c.client_id} ({c.bras_id}) - {c.total_usage_gb:.1f}GB - {c.abuse_level.value}" 
               for c in abuser_clients]
    
    selected = st.multiselect(
        "Select clients to cap:",
        options=options,
        help="Select clients whose bandwidth will be capped to 1/8 (12.5%)"
    )
    
    if selected:
        col1, col2 = st.columns(2)
        with col1:
            cap_ratio = st.select_slider(
                "Cap Ratio",
                options=[0.125, 0.25, 0.5],
                value=0.125,
                format_func=lambda x: f"1/{int(1/x)} ({x*100}%)"
            )
        
        with col2:
            st.caption(f"Bandwidth will be limited to {cap_ratio*100:.1f}% of original speed")
        
        if st.button("🔒 Apply Bandwidth Cap", type="primary", use_container_width=True):
            progress_bar = st.progress(0)
            status_container = st.empty()
            
            capped_count = 0
            failed_count = 0
            
            for i, option in enumerate(selected):
                client_id = option.split(" (")[0]
                
                # Find the client
                for report in abuser_clients:
                    if report.client_id == client_id:
                        # Check if BRAS is configured
                        if report.bras_id not in mikrotik.connections:
                            status_container.error(f"⚠️ BRAS {report.bras_id} not configured")
                            failed_count += 1
                            continue
                        
                        orig_bw = report.tier_bandwidth
                        
                        success, msg = mikrotik.apply_bw_cap(
                            report.bras_id,
                            report.client_id,
                            report.client_ip,
                            orig_bw,
                            cap_ratio
                        )
                        
                        if success:
                            status_container.success(f"✅ {msg}")
                            capped_count += 1
                        else:
                            status_container.error(f"❌ {msg}")
                            failed_count += 1
                        
                        progress_bar.progress((i + 1) / len(selected))
                        break
            
            st.success(f"🎉 Capping complete: {capped_count} capped, {failed_count} failed")

def main():
    st.title("🚨 ISP Abuse Detection Dashboard")
    st.markdown("---")
    
    # Sidebar - File Upload
    st.sidebar.header("📁 Data Source")
    uploaded_file = st.sidebar.file_uploader(
        "Upload Excel/CSV file",
        type=['xlsx', 'csv']
    )
    
    # BRAS Configuration
    render_bras_config()
    
    if uploaded_file:
        try:
            # Load data
            if uploaded_file.name.endswith('.csv'):
                df = pd.read_csv(uploaded_file)
            else:
                df = pd.read_excel(uploaded_file)
            
            st.sidebar.success(f"✅ Loaded {len(df)} records")
            
            # Convert to clients and analyze
            from data_loader import df_to_clients
            clients = df_to_clients(df)
            
            detector = AbuseDetector()
            results = detector.analyze_clients(clients)
            
            # Render dashboard
            render_metrics(results, detector)
            st.markdown("---")
            
            col1, col2 = st.columns([3, 1])
            with col1:
                render_charts(results)
            with col2:
                st.subheader("🎯 Top Priority")
                priority_clients = sorted(
                    [r for r in results["termination"] + results["fup"]],
                    key=lambda x: x.priority
                )[:10]
                
                for i, client in enumerate(priority_clients, 1):
                    st.caption(f"{i}. {client.client_id} - {client.abuse_level.value}")
            
            st.markdown("---")
            render_bras_summary(results)
            st.markdown("---")
            render_client_table(results, detector)
            st.markdown("---")
            render_capping_panel(results)
            
        except Exception as e:
            st.error(f"Error loading file: {e}")
    else:
        # Show demo data option
        st.info("👈 Please upload an Excel or CSV file from the sidebar to analyze client data.")
        
        if st.button("📊 Load Demo Data"):
            # Generate demo data
            import random
            demo_clients = []
            bras_ids = ["10.0.0.1", "10.0.0.2", "10.0.0.3", "10.0.0.4"]
            
            for i in range(100):
                bw = random.choice([10, 15, 25, 35, 50, 100, 200])
                pkg = random.randint(500, 5000)
                usage = random.uniform(100, 6000)
                
                demo_clients.append(ClientUsage(
                    client_id=f"CLI-{1000+i}",
                    bras_id=random.choice(bras_ids),
                    client_ip=f"192.168.{random.randint(1,255)}.{random.randint(1,254)}",
                    package_name="Demo Package",
                    bandwidth_mbps=bw,
                    package_value=pkg,
                    total_usage_gb=usage
                ))
            
            detector = AbuseDetector()
            results = detector.analyze_clients(demo_clients)
            
            st.success("✅ Demo data loaded with 100 clients")
            
            render_metrics(results, detector)
            st.markdown("---")
            render_charts(results)
            st.markdown("---")
            render_bras_summary(results)
            st.markdown("---")
            render_client_table(results, detector)
            st.markdown("---")
            render_capping_panel(results)

if __name__ == "__main__":
    main()