import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import time
from datetime import datetime, timedelta
import random
import threading
import queue
import json
import os

# Configure page
st.set_page_config(
    page_title="Cell Management System",
    page_icon="🔋",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for professional styling
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #1e3c72 0%, #2a5298 100%);
        padding: 1.5rem;
        border-radius: 15px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
        box-shadow: 0 8px 16px rgba(0, 0, 0, 0.2);
    }
    
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 12px;
        margin-bottom: 1rem;
        text-align: center;
        box-shadow: 0 4px 8px rgba(0, 0, 0, 0.1);
    }
    
    .status-good { color: #28a745; font-weight: bold; }
    .status-warning { color: #ffc107; font-weight: bold; }
    .status-danger { color: #dc3545; font-weight: bold; }
    
    .cell-card {
        background: white;
        padding: 1rem;
        border-radius: 8px;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
        border-left: 4px solid #2a5298;
        margin-bottom: 1rem;
    }
    
    .sidebar-section {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 8px;
        margin-bottom: 1rem;
        border: 1px solid #dee2e6;
    }
</style>
""", unsafe_allow_html=True)

class Cell:
    def __init__(self, cell_id):
        self.cell_id = cell_id
        self.voltage = round(random.uniform(3.0, 4.2), 3)
        self.current = round(random.uniform(-2.0, 2.0), 2)  # Negative for discharge, positive for charge
        self.temperature = round(random.uniform(20, 40), 1)
        self.soc = round(random.uniform(20, 100), 1)  # State of Charge %
        self.health = round(random.uniform(85, 100), 1)  # Battery health %
        self.cycles = random.randint(0, 500)
        self.status = "Idle"
        self.is_charging = False
        self.is_discharging = False
        self.timestamp = datetime.now()
        self.history = []

    def update(self):
        # Update timestamp
        self.timestamp = datetime.now()
        
        # Simulate realistic battery behavior
        voltage_drift = random.uniform(-0.01, 0.01)
        temp_drift = random.uniform(-0.2, 0.2)
        
        # SOC changes based on current
        if self.is_charging:
            soc_change = random.uniform(0.1, 0.5)
            self.soc = min(100, self.soc + soc_change)
            self.current = abs(random.uniform(0.5, 2.0))
        elif self.is_discharging:
            soc_change = random.uniform(0.1, 0.3)
            self.soc = max(0, self.soc - soc_change)
            self.current = -abs(random.uniform(0.5, 2.0))
        else:
            self.current = random.uniform(-0.1, 0.1)
        
        # Update voltage based on SOC and current
        self.voltage = round(max(2.8, min(4.3, self.voltage + voltage_drift)), 3)
        self.temperature = round(max(15, min(50, self.temperature + temp_drift)), 1)
        
        # Update status
        if self.is_charging:
            self.status = "Charging"
        elif self.is_discharging:
            self.status = "Discharging"
        else:
            self.status = "Idle"
        
        # Add to history
        self.history.append({
            'timestamp': self.timestamp,
            'voltage': self.voltage,
            'current': self.current,
            'temperature': self.temperature,
            'soc': self.soc,
            'status': self.status
        })
        
        # Keep only last 1000 records
        if len(self.history) > 1000:
            self.history = self.history[-1000:]

    def start_charging(self):
        self.is_charging = True
        self.is_discharging = False

    def start_discharging(self):
        self.is_discharging = True
        self.is_charging = False

    def stop_testing(self):
        self.is_charging = False
        self.is_discharging = False

    def get_status_color(self):
        if self.soc > 80 and self.health > 90:
            return "status-good"
        elif self.soc > 50 and self.health > 70:
            return "status-warning"
        else:
            return "status-danger"

class CellManagementSystem:
    def __init__(self, num_cells=10):
        self.cells = [Cell(i+1) for i in range(num_cells)]
        self.test_running = False
        self.auto_refresh = False
        self.refresh_interval = 1
        self.test_data = []

    def update_all_cells(self):
        for cell in self.cells:
            cell.update()
        
        # Store test data
        if self.test_running:
            test_record = {
                'timestamp': datetime.now(),
                'cells_data': [{
                    'cell_id': cell.cell_id,
                    'voltage': cell.voltage,
                    'current': cell.current,
                    'temperature': cell.temperature,
                    'soc': cell.soc,
                    'health': cell.health,
                    'status': cell.status
                } for cell in self.cells]
            }
            self.test_data.append(test_record)

    def start_charging_all(self):
        for cell in self.cells:
            cell.start_charging()

    def start_discharging_all(self):
        for cell in self.cells:
            cell.start_discharging()

    def stop_all_tests(self):
        for cell in self.cells:
            cell.stop_testing()

    def get_cells_dataframe(self):
        data = []
        for cell in self.cells:
            data.append({
                'Cell ID': cell.cell_id,
                'Voltage (V)': cell.voltage,
                'Current (A)': cell.current,
                'Temperature (°C)': cell.temperature,
                'SOC (%)': cell.soc,
                'Health (%)': cell.health,
                'Cycles': cell.cycles,
                'Status': cell.status,
                'Timestamp': cell.timestamp
            })
        return pd.DataFrame(data)

    def export_csv(self):
        df = self.get_cells_dataframe()
        return df.to_csv(index=False)

    def get_test_report_data(self):
        if not self.test_data:
            return pd.DataFrame()
        
        data = []
        for record in self.test_data:
            for cell_data in record['cells_data']:
                data.append({
                    'Timestamp': record['timestamp'],
                    'Cell ID': cell_data['cell_id'],
                    'Voltage (V)': cell_data['voltage'],
                    'Current (A)': cell_data['current'],
                    'Temperature (°C)': cell_data['temperature'],
                    'SOC (%)': cell_data['soc'],
                    'Health (%)': cell_data['health'],
                    'Status': cell_data['status']
                })
        return pd.DataFrame(data)

def render_dashboard(cms):
    st.markdown("""
    <div class='main-header'>
        <h1>🔋 Cell Management System - Dashboard</h1>
        <p>Real-time monitoring and control of 10 battery cells</p>
    </div>
    """, unsafe_allow_html=True)

    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        avg_voltage = np.mean([cell.voltage for cell in cms.cells])
        st.markdown(f"""
        <div class='metric-card'>
            <h3>Average Voltage</h3>
            <h2>{avg_voltage:.3f} V</h2>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        avg_soc = np.mean([cell.soc for cell in cms.cells])
        st.markdown(f"""
        <div class='metric-card'>
            <h3>Average SOC</h3>
            <h2>{avg_soc:.1f}%</h2>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        avg_temp = np.mean([cell.temperature for cell in cms.cells])
        st.markdown(f"""
        <div class='metric-card'>
            <h3>Average Temperature</h3>
            <h2>{avg_temp:.1f}°C</h2>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        active_cells = sum(1 for cell in cms.cells if cell.status != "Idle")
        st.markdown(f"""
        <div class='metric-card'>
            <h3>Active Cells</h3>
            <h2>{active_cells}/10</h2>
        </div>
        """, unsafe_allow_html=True)

    # Cell status grid
    st.subheader("📊 Cell Status Overview")
    
    # Create a 2x5 grid for 10 cells
    cols = st.columns(5)
    for i, cell in enumerate(cms.cells):
        col_idx = i % 5
        row_idx = i // 5
        
        with cols[col_idx]:
            status_color = cell.get_status_color()
            st.markdown(f"""
            <div class='cell-card'>
                <h4>Cell {cell.cell_id}</h4>
                <p><strong>Voltage:</strong> {cell.voltage} V</p>
                <p><strong>Current:</strong> {cell.current} A</p>
                <p><strong>SOC:</strong> {cell.soc:.1f}%</p>
                <p><strong>Temp:</strong> {cell.temperature}°C</p>
                <p class='{status_color}'><strong>Status:</strong> {cell.status}</p>
            </div>
            """, unsafe_allow_html=True)

    # Real-time charts
    st.subheader("📈 Real-time Charts")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Voltage chart
        voltage_data = [cell.voltage for cell in cms.cells]
        cell_ids = [f"Cell {cell.cell_id}" for cell in cms.cells]
        
        fig_voltage = px.bar(
            x=cell_ids,
            y=voltage_data,
            title="Cell Voltages",
            labels={'x': 'Cell', 'y': 'Voltage (V)'},
            color=voltage_data,
            color_continuous_scale='RdYlGn'
        )
        st.plotly_chart(fig_voltage, use_container_width=True)
    
    with col2:
        # SOC chart
        soc_data = [cell.soc for cell in cms.cells]
        
        fig_soc = px.bar(
            x=cell_ids,
            y=soc_data,
            title="State of Charge",
            labels={'x': 'Cell', 'y': 'SOC (%)'},
            color=soc_data,
            color_continuous_scale='RdYlGn'
        )
        st.plotly_chart(fig_soc, use_container_width=True)

def render_setup(cms):
    st.markdown("""
    <div class='main-header'>
        <h1>⚙️ System Setup & Configuration</h1>
        <p>Configure test parameters and system settings</p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🔧 Test Configuration")
        
        # Test parameters
        st.markdown("### Test Parameters")
        test_duration = st.number_input("Test Duration (minutes)", min_value=1, max_value=480, value=60)
        target_voltage = st.slider("Target Voltage (V)", 3.0, 4.2, 4.0, 0.1)
        max_current = st.slider("Maximum Current (A)", 0.1, 5.0, 2.0, 0.1)
        temperature_limit = st.slider("Temperature Limit (°C)", 30, 60, 45, 1)
        
        st.markdown("### Cell Selection")
        selected_cells = st.multiselect(
            "Select cells for testing",
            [f"Cell {i+1}" for i in range(10)],
            default=[f"Cell {i+1}" for i in range(10)]
        )
        
        # Test type selection
        st.markdown("### Test Type")
        test_type = st.selectbox(
            "Select test type",
            ["Charge Test", "Discharge Test", "Cycle Test", "Health Check"]
        )
        
        if st.button("🚀 Start Test", type="primary", use_container_width=True):
            cms.test_running = True
            st.success("Test started successfully!")
    
    with col2:
        st.subheader("📊 System Status")
        
        # System information
        st.markdown("### System Information")
        st.info(f"**Total Cells:** 10")
        st.info(f"**Active Tests:** {sum(1 for cell in cms.cells if cell.status != 'Idle')}")
        st.info(f"**System Health:** Good")
        st.info(f"**Last Update:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Auto-refresh settings
        st.markdown("### 🔄 Auto-Refresh Settings")
        cms.auto_refresh = st.checkbox("Enable Auto-Refresh", value=cms.auto_refresh)
        if cms.auto_refresh:
            cms.refresh_interval = st.slider("Refresh Interval (seconds)", 1, 30, 1)
            st.info(f"Auto-refresh enabled: {cms.refresh_interval} second intervals")
        
        # Data export settings
        st.markdown("### 📥 Data Export Settings")
        export_format = st.selectbox("Export Format", ["CSV", "JSON", "Excel"])
        include_history = st.checkbox("Include Historical Data", value=True)
        
        if st.button("📄 Export Current Data", use_container_width=True):
            if export_format == "CSV":
                csv_data = cms.export_csv()
                st.download_button(
                    label="Download CSV",
                    data=csv_data,
                    file_name=f"cell_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )

def render_control_panel(cms):
    st.markdown("""
    <div class='main-header'>
        <h1>🎛️ Control Panel</h1>
        <p>Direct control over cell operations and testing</p>
    </div>
    """, unsafe_allow_html=True)

    # Main control buttons
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.subheader("🔋 Charging Control")
        if st.button("⚡ Start Charging All", type="primary", use_container_width=True):
            cms.start_charging_all()
            st.success("Charging started for all cells!")
        
        if st.button("⏹️ Stop Charging", use_container_width=True):
            cms.stop_all_tests()
            st.success("Charging stopped!")
    
    with col2:
        st.subheader("🔌 Discharging Control")
        if st.button("⚡ Start Discharging All", type="primary", use_container_width=True):
            cms.start_discharging_all()
            st.success("Discharging started for all cells!")
        
        if st.button("⏹️ Stop Discharging", use_container_width=True):
            cms.stop_all_tests()
            st.success("Discharging stopped!")
    
    with col3:
        st.subheader("🔄 Test Control")
        if st.button("🔄 Start Cycle Test", type="primary", use_container_width=True):
            cms.start_charging_all()
            st.success("Cycle test started!")
        
        if st.button("⏹️ Stop All Tests", use_container_width=True):
            cms.stop_all_tests()
            st.success("All tests stopped!")

    # Individual cell control
    st.subheader("🎛️ Individual Cell Control")
    
    # Create a grid for individual cell controls
    cols = st.columns(5)
    for i, cell in enumerate(cms.cells):
        col_idx = i % 5
        with cols[col_idx]:
            st.markdown(f"**Cell {cell.cell_id}**")
            
            col_charge, col_discharge = st.columns(2)
            with col_charge:
                if st.button(f"⚡", key=f"charge_{i}", help="Start charging"):
                    cell.start_charging()
                    st.success(f"Cell {cell.cell_id} charging!")
            
            with col_discharge:
                if st.button(f"🔌", key=f"discharge_{i}", help="Start discharging"):
                    cell.start_discharging()
                    st.success(f"Cell {cell.cell_id} discharging!")
            
            if st.button(f"⏹️", key=f"stop_{i}", help="Stop testing"):
                cell.stop_testing()
                st.success(f"Cell {cell.cell_id} stopped!")

    # Real-time monitoring
    st.subheader("📊 Real-time Monitoring")
    
    # Update cells
    cms.update_all_cells()
    
    # Display current data
    df = cms.get_cells_dataframe()
    st.dataframe(df, use_container_width=True)
    
    # Test status
    if cms.test_running:
        st.success("🟢 Test is currently running")
    else:
        st.info("⚪ No active tests")

def render_graph_analysis(cms):
    st.markdown("""
    <div class='main-header'>
        <h1>📈 Graph Analysis</h1>
        <p>Advanced analytics and visualization of cell performance</p>
    </div>
    """, unsafe_allow_html=True)

    # Analysis options
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📊 Analysis Options")
        analysis_type = st.selectbox(
            "Select Analysis Type",
            ["Real-time Performance", "Historical Trends", "Comparative Analysis", "Health Assessment"]
        )
        
        time_range = st.selectbox(
            "Time Range",
            ["Last Hour", "Last 6 Hours", "Last 24 Hours", "All Data"]
        )
    
    with col2:
        st.subheader("📈 Chart Options")
        chart_type = st.selectbox(
            "Chart Type",
            ["Line Chart", "Bar Chart", "Scatter Plot", "Heatmap"]
        )
        
        selected_cells = st.multiselect(
            "Select cells to analyze",
            [f"Cell {i+1}" for i in range(10)],
            default=[f"Cell {i+1}" for i in range(5)]
        )

    # Generate charts based on selection
    if analysis_type == "Real-time Performance":
        st.subheader("⚡ Real-time Performance Analysis")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Voltage over time
            if len(selected_cells) > 0:
                fig_voltage = go.Figure()
                for cell_name in selected_cells:
                    cell_id = int(cell_name.split()[1])
                    cell = cms.cells[cell_id - 1]
                    if cell.history:
                        timestamps = [h['timestamp'] for h in cell.history[-50:]]
                        voltages = [h['voltage'] for h in cell.history[-50:]]
                        fig_voltage.add_trace(go.Scatter(
                            x=timestamps, y=voltages, name=f"Cell {cell_id}"
                        ))
                
                fig_voltage.update_layout(
                    title="Voltage Over Time",
                    xaxis_title="Time",
                    yaxis_title="Voltage (V)"
                )
                st.plotly_chart(fig_voltage, use_container_width=True)
        
        with col2:
            # SOC over time
            if len(selected_cells) > 0:
                fig_soc = go.Figure()
                for cell_name in selected_cells:
                    cell_id = int(cell_name.split()[1])
                    cell = cms.cells[cell_id - 1]
                    if cell.history:
                        timestamps = [h['timestamp'] for h in cell.history[-50:]]
                        socs = [h['soc'] for h in cell.history[-50:]]
                        fig_soc.add_trace(go.Scatter(
                            x=timestamps, y=socs, name=f"Cell {cell_id}"
                        ))
                
                fig_soc.update_layout(
                    title="State of Charge Over Time",
                    xaxis_title="Time",
                    yaxis_title="SOC (%)"
                )
                st.plotly_chart(fig_soc, use_container_width=True)

    elif analysis_type == "Historical Trends":
        st.subheader("📈 Historical Trends Analysis")
        
        # Temperature trends
        fig_temp = go.Figure()
        for cell in cms.cells:
            if cell.history:
                timestamps = [h['timestamp'] for h in cell.history[-100:]]
                temps = [h['temperature'] for h in cell.history[-100:]]
                fig_temp.add_trace(go.Scatter(
                    x=timestamps, y=temps, name=f"Cell {cell.cell_id}"
                ))
        
        fig_temp.update_layout(
            title="Temperature Trends",
            xaxis_title="Time",
            yaxis_title="Temperature (°C)"
        )
        st.plotly_chart(fig_temp, use_container_width=True)

    elif analysis_type == "Comparative Analysis":
        st.subheader("🔍 Comparative Analysis")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Voltage comparison
            cell_ids = [cell.cell_id for cell in cms.cells]
            voltages = [cell.voltage for cell in cms.cells]
            
            fig_voltage_comp = px.bar(
                x=cell_ids,
                y=voltages,
                title="Voltage Comparison",
                labels={'x': 'Cell ID', 'y': 'Voltage (V)'},
                color=voltages,
                color_continuous_scale='RdYlGn'
            )
            st.plotly_chart(fig_voltage_comp, use_container_width=True)
        
        with col2:
            # SOC comparison
            socs = [cell.soc for cell in cms.cells]
            
            fig_soc_comp = px.bar(
                x=cell_ids,
                y=socs,
                title="SOC Comparison",
                labels={'x': 'Cell ID', 'y': 'SOC (%)'},
                color=socs,
                color_continuous_scale='RdYlGn'
            )
            st.plotly_chart(fig_soc_comp, use_container_width=True)

    elif analysis_type == "Health Assessment":
        st.subheader("🏥 Health Assessment")
        
        # Health radar chart
        health_data = [cell.health for cell in cms.cells]
        cell_ids = [f"Cell {cell.cell_id}" for cell in cms.cells]
        
        fig_health = px.bar(
            x=cell_ids,
            y=health_data,
            title="Cell Health Assessment",
            labels={'x': 'Cell', 'y': 'Health (%)'},
            color=health_data,
            color_continuous_scale='RdYlGn'
        )
        st.plotly_chart(fig_health, use_container_width=True)

    # Export analysis data
    st.subheader("📥 Export Analysis")
    
    if st.button("📊 Export Analysis Report", use_container_width=True):
        # Generate comprehensive report
        report_data = {
            'timestamp': datetime.now(),
            'analysis_type': analysis_type,
            'cells_analyzed': selected_cells,
            'summary': {
                'avg_voltage': np.mean([cell.voltage for cell in cms.cells]),
                'avg_soc': np.mean([cell.soc for cell in cms.cells]),
                'avg_health': np.mean([cell.health for cell in cms.cells]),
                'avg_temperature': np.mean([cell.temperature for cell in cms.cells])
            }
        }
        
        # Convert to CSV
        df_report = pd.DataFrame([report_data])
        csv_report = df_report.to_csv(index=False)
        
        st.download_button(
            label="📄 Download Analysis Report",
            data=csv_report,
            file_name=f"analysis_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )

def main():
    # Initialize session state
    if "cms" not in st.session_state:
        st.session_state.cms = CellManagementSystem(num_cells=10)
    
    cms = st.session_state.cms
    
    # Sidebar navigation
    with st.sidebar:
        st.markdown("""
        <div style='text-align: center; padding: 1rem; background: linear-gradient(90deg, #1e3c72 0%, #2a5298 100%); border-radius: 10px; margin-bottom: 1rem;'>
            <h2 style='color: white; margin: 0;'>🔋 CMS Control</h2>
        </div>
        """, unsafe_allow_html=True)
        
        # Navigation
        page = st.selectbox(
            "🧭 Navigation",
            ["Dashboard", "Setup", "Control Panel", "Graph Analysis"],
            index=0
        )
        
        st.markdown("---")
        
        # Quick controls
        st.markdown("### ⚡ Quick Controls")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔄 Update", use_container_width=True):
                cms.update_all_cells()
                st.success("Data updated!")
        
        with col2:
            if st.button("📸 Snapshot", use_container_width=True):
                st.success("Snapshot taken!")
        
        # Auto-refresh
        st.markdown("### 🔄 Auto-Refresh")
        cms.auto_refresh = st.checkbox("Enable Auto-Refresh", value=cms.auto_refresh)
        if cms.auto_refresh:
            cms.refresh_interval = st.slider("Interval (seconds)", 1, 30, 1)
        
        # Export options
        st.markdown("### 📥 Export Data")
        if st.button("📄 Export CSV", use_container_width=True):
            csv_data = cms.export_csv()
            st.download_button(
                label="Download CSV",
                data=csv_data,
                file_name=f"cell_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )
        
        # System status
        st.markdown("### 📊 System Status")
        active_tests = sum(1 for cell in cms.cells if cell.status != "Idle")
        st.info(f"Active Tests: {active_tests}/10")
        st.info(f"Auto-refresh: {'On' if cms.auto_refresh else 'Off'}")

    # Main content area
    if page == "Dashboard":
        render_dashboard(cms)
    elif page == "Setup":
        render_setup(cms)
    elif page == "Control Panel":
        render_control_panel(cms)
    elif page == "Graph Analysis":
        render_graph_analysis(cms)
    
    # Auto-refresh logic
    if cms.auto_refresh:
        time.sleep(cms.refresh_interval)
        st.rerun()

if __name__ == "__main__":
    main()
