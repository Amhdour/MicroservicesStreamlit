import streamlit as st
import subprocess
import time
import multiprocessing
import signal
import os
import sys
import requests
import json
from datetime import datetime
import threading

# Global process tracking
running_processes = {}

def start_service(service_name, script_path, port):
    """Start a microservice as a separate process"""
    try:
        cmd = [sys.executable, "-m", "streamlit", "run", script_path, "--server.port", str(port), "--server.headless", "true"]
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        running_processes[service_name] = {
            'process': process,
            'port': port,
            'status': 'starting',
            'start_time': datetime.now()
        }
        return process
    except Exception as e:
        st.error(f"Failed to start {service_name}: {str(e)}")
        return None

def stop_service(service_name):
    """Stop a microservice"""
    if service_name in running_processes:
        process_info = running_processes[service_name]
        process = process_info['process']
        try:
            process.terminate()
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
        del running_processes[service_name]
        return True
    return False

def check_service_health(port):
    """Check if a service is healthy"""
    try:
        response = requests.get(f"http://localhost:{port}/", timeout=2)
        return response.status_code == 200
    except:
        return False

def main():
    st.set_page_config(
        page_title="Microservices Architecture Simulator",
        page_icon="🏗️",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    st.title("🏗️ Microservices Architecture Simulator")
    st.markdown("---")
    
    # Service configuration
    services_config = {
        'Service Registry': {'script': 'services/service_registry.py', 'port': 5001},
        'User Service': {'script': 'services/user_service.py', 'port': 5002},
        'Product Service': {'script': 'services/product_service.py', 'port': 5003},
        'Order Service': {'script': 'services/order_service.py', 'port': 5004},
        'Monitoring Dashboard': {'script': 'monitoring/dashboard.py', 'port': 5005},
        'Load Balancer': {'script': 'load_balancer/balancer.py', 'port': 5006}
    }
    
    # Sidebar for service control
    st.sidebar.header("🎛️ Service Control Panel")
    
    # Service management
    col1, col2 = st.columns(2)
    
    with col1:
        st.header("🚀 Service Management")
        
        for service_name, config in services_config.items():
            service_status = running_processes.get(service_name, {}).get('status', 'stopped')
            
            # Service status indicator
            if service_status == 'running':
                status_color = "🟢"
            elif service_status == 'starting':
                status_color = "🟡"
            else:
                status_color = "🔴"
            
            st.write(f"{status_color} **{service_name}** - {service_status}")
            
            col_start, col_stop, col_health = st.columns(3)
            
            with col_start:
                if st.button(f"Start", key=f"start_{service_name}"):
                    if service_name not in running_processes:
                        start_service(service_name, config['script'], config['port'])
                        st.success(f"Starting {service_name}...")
                        time.sleep(2)
                        st.rerun()
            
            with col_stop:
                if st.button(f"Stop", key=f"stop_{service_name}"):
                    if stop_service(service_name):
                        st.success(f"Stopped {service_name}")
                        st.rerun()
            
            with col_health:
                if st.button(f"Check", key=f"health_{service_name}"):
                    if service_name in running_processes:
                        port = config['port']
                        is_healthy = check_service_health(port)
                        if is_healthy:
                            running_processes[service_name]['status'] = 'running'
                            st.success("Healthy")
                        else:
                            running_processes[service_name]['status'] = 'unhealthy'
                            st.error("Unhealthy")
                        st.rerun()
        
        # Bulk operations
        st.markdown("---")
        col_start_all, col_stop_all = st.columns(2)
        
        with col_start_all:
            if st.button("🚀 Start All Services"):
                for service_name, config in services_config.items():
                    if service_name not in running_processes:
                        start_service(service_name, config['script'], config['port'])
                        time.sleep(1)  # Stagger startup
                st.success("Starting all services...")
                time.sleep(5)
                st.rerun()
        
        with col_stop_all:
            if st.button("🛑 Stop All Services"):
                for service_name in list(running_processes.keys()):
                    stop_service(service_name)
                st.success("Stopped all services")
                st.rerun()
    
    with col2:
        st.header("📊 System Overview")
        
        # Service status summary
        total_services = len(services_config)
        running_services = len([s for s in running_processes.values() if s.get('status') == 'running'])
        starting_services = len([s for s in running_processes.values() if s.get('status') == 'starting'])
        
        # Metrics
        metric_col1, metric_col2, metric_col3 = st.columns(3)
        
        with metric_col1:
            st.metric("Total Services", total_services)
        
        with metric_col2:
            st.metric("Running Services", running_services)
        
        with metric_col3:
            st.metric("Starting Services", starting_services)
        
        # Service details table
        st.subheader("📋 Service Details")
        
        service_data = []
        for service_name, config in services_config.items():
            service_info = running_processes.get(service_name, {})
            service_data.append({
                'Service': service_name,
                'Port': config['port'],
                'Status': service_info.get('status', 'stopped'),
                'Uptime': str(datetime.now() - service_info.get('start_time', datetime.now()))[:8] if 'start_time' in service_info else 'N/A'
            })
        
        st.dataframe(service_data, use_container_width=True)
        
        # Quick links
        st.subheader("🔗 Service Links")
        for service_name, config in services_config.items():
            if service_name in running_processes and running_processes[service_name].get('status') == 'running':
                port = config['port']
                st.markdown(f"[{service_name}](http://localhost:{port}) - Port {port}")
    
    # Architecture diagram
    st.markdown("---")
    st.header("🏛️ Architecture Overview")
    
    st.markdown("""
    ### Microservices Architecture Components:
    
    - **Service Registry** (Port 5001): Central registry for service discovery and health checks
    - **User Service** (Port 5002): Manages user data and authentication
    - **Product Service** (Port 5003): Handles product catalog and inventory
    - **Order Service** (Port 5004): Processes orders and integrates with other services
    - **Monitoring Dashboard** (Port 5005): Real-time monitoring and alerting
    - **Load Balancer** (Port 5006): Distributes traffic across service instances
    
    ### Key Features:
    - ✅ Service Discovery and Registration
    - ✅ Health Monitoring and Alerting
    - ✅ Inter-service Communication
    - ✅ Fault Tolerance and Retry Logic
    - ✅ Load Balancing Simulation
    - ✅ Real-time Service Status Tracking
    """)
    
    # Auto-refresh toggle
    if st.checkbox("🔄 Auto-refresh (10 seconds)", value=False):
        time.sleep(10)
        st.rerun()

if __name__ == "__main__":
    main()
