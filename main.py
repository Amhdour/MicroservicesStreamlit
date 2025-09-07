import streamlit as st
import subprocess
import time
import multiprocessing
import signal
import os
import sys
import requests
import json
from datetime import datetime, timedelta
import threading
import random
import pandas as pd
from collections import deque

# Initialize session state for process tracking
if 'running_processes' not in st.session_state:
    st.session_state.running_processes = {}

# Initialize metrics collection system
if 'metrics_data' not in st.session_state:
    st.session_state.metrics_data = {
        'system_metrics': deque(maxlen=100),  # Last 100 data points
        'service_metrics': {},  # Per-service metrics
        'alerts': [],
        'system_health_score': 100.0,
        'last_metrics_update': datetime.now()
    }

def start_service(service_name, script_path, port):
    """Start a microservice simulation"""
    try:
        # For this simulation, we'll track services as running without separate processes
        st.session_state.running_processes[service_name] = {
            'process': None,  # Simulation mode
            'port': port,
            'status': 'starting',
            'start_time': datetime.now(),
            'script_path': script_path
        }
        
        # Simulate startup time
        time.sleep(1)
        
        # Mark as running
        st.session_state.running_processes[service_name]['status'] = 'running'
        
        return True
    except Exception as e:
        st.error(f"Failed to start {service_name}: {str(e)}")
        return None

def stop_service(service_name):
    """Stop a microservice"""
    if service_name in st.session_state.running_processes:
        # For simulation, just remove from running processes
        del st.session_state.running_processes[service_name]
        return True
    return False

def check_service_health(port):
    """Check if a service is healthy"""
    try:
        # For simulation, randomly determine health status
        return random.random() > 0.1  # 90% chance of being healthy
    except:
        return False

def collect_system_metrics():
    """Collect system-wide metrics"""
    try:
        timestamp = datetime.now()
        
        # Calculate system metrics
        running_services = len([s for s in st.session_state.running_processes.values() if s.get('status') == 'running'])
        total_services = len(st.session_state.running_processes)
        
        # Simulate system metrics
        cpu_usage = random.uniform(10, 85)
        memory_usage = random.uniform(30, 80)
        network_io = random.uniform(100, 1000)  # MB/s
        disk_io = random.uniform(10, 100)  # MB/s
        
        # Simulate request metrics
        total_requests = random.randint(50, 200)
        error_count = random.randint(0, max(1, int(total_requests * 0.05)))  # 0-5% error rate
        avg_response_time = random.uniform(50, 300)  # ms
        
        # Calculate health score
        health_factors = [
            (100 - cpu_usage) * 0.3,  # CPU health
            (100 - memory_usage) * 0.2,  # Memory health
            (100 - (error_count / max(total_requests, 1) * 100)) * 0.3,  # Error rate health
            (max(0, 300 - avg_response_time) / 300 * 100) * 0.2  # Response time health
        ]
        health_score = sum(health_factors)
        
        metrics_point = {
            'timestamp': timestamp,
            'cpu_usage': cpu_usage,
            'memory_usage': memory_usage,
            'network_io': network_io,
            'disk_io': disk_io,
            'total_requests': total_requests,
            'error_count': error_count,
            'avg_response_time': avg_response_time,
            'running_services': running_services,
            'health_score': health_score
        }
        
        # Add to metrics history
        st.session_state.metrics_data['system_metrics'].append(metrics_point)
        st.session_state.metrics_data['system_health_score'] = health_score
        st.session_state.metrics_data['last_metrics_update'] = timestamp
        
        return metrics_point
        
    except Exception as e:
        st.error(f"Error collecting metrics: {str(e)}")
        return None

def collect_service_metrics(service_name):
    """Collect metrics for a specific service"""
    if service_name not in st.session_state.running_processes:
        return None
    
    if service_name not in st.session_state.metrics_data['service_metrics']:
        st.session_state.metrics_data['service_metrics'][service_name] = deque(maxlen=50)
    
    # Simulate service-specific metrics
    service_metrics = {
        'timestamp': datetime.now(),
        'cpu_usage': random.uniform(5, 70),
        'memory_usage': random.uniform(20, 60),
        'request_count': random.randint(10, 50),
        'error_count': random.randint(0, 3),
        'response_time': random.uniform(30, 250),
        'active_connections': random.randint(1, 20),
        'throughput': random.uniform(10, 100)  # requests/second
    }
    
    st.session_state.metrics_data['service_metrics'][service_name].append(service_metrics)
    return service_metrics

def generate_alert(service_name, metric_type, message, severity='warning'):
    """Generate a system alert"""
    alert = {
        'id': f"alert_{len(st.session_state.metrics_data['alerts'])}",
        'timestamp': datetime.now(),
        'service': service_name,
        'type': metric_type,
        'message': message,
        'severity': severity,
        'acknowledged': False
    }
    
    st.session_state.metrics_data['alerts'].append(alert)
    
    # Keep only last 50 alerts
    if len(st.session_state.metrics_data['alerts']) > 50:
        st.session_state.metrics_data['alerts'] = st.session_state.metrics_data['alerts'][-50:]
    
    return alert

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
            service_status = st.session_state.running_processes.get(service_name, {}).get('status', 'stopped')
            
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
                    if service_name not in st.session_state.running_processes:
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
                    if service_name in st.session_state.running_processes:
                        port = config['port']
                        is_healthy = check_service_health(port)
                        if is_healthy:
                            st.session_state.running_processes[service_name]['status'] = 'running'
                            st.success("Healthy")
                        else:
                            st.session_state.running_processes[service_name]['status'] = 'unhealthy'
                            st.error("Unhealthy")
                        st.rerun()
        
        # Bulk operations
        st.markdown("---")
        col_start_all, col_stop_all = st.columns(2)
        
        with col_start_all:
            if st.button("🚀 Start All Services"):
                for service_name, config in services_config.items():
                    if service_name not in st.session_state.running_processes:
                        start_service(service_name, config['script'], config['port'])
                        time.sleep(1)  # Stagger startup
                st.success("Starting all services...")
                time.sleep(5)
                st.rerun()
        
        with col_stop_all:
            if st.button("🛑 Stop All Services"):
                for service_name in list(st.session_state.running_processes.keys()):
                    stop_service(service_name)
                st.success("Stopped all services")
                st.rerun()
    
    with col2:
        st.header("📊 Real-Time Metrics Dashboard")
        
        # Auto-refresh toggle and manual refresh
        auto_refresh = st.checkbox("🔄 Auto-refresh (every 3 seconds)", value=True)
        
        refresh_col1, refresh_col2 = st.columns([3, 1])
        with refresh_col1:
            if auto_refresh:
                st.info("📊 Dashboard auto-refreshing...")
        with refresh_col2:
            manual_refresh = st.button("🔄 Refresh Now")
        
        # Trigger metrics collection
        should_refresh = manual_refresh or (auto_refresh and (datetime.now() - st.session_state.metrics_data['last_metrics_update']).seconds > 3)
        
        if should_refresh:
            # Collect fresh metrics
            current_metrics = collect_system_metrics()
            
            # Collect metrics for running services and generate alerts
            for service_name in st.session_state.running_processes:
                service_metrics = collect_service_metrics(service_name)
                
                # Generate alerts based on thresholds
                if service_metrics:
                    if service_metrics['cpu_usage'] > 80:
                        generate_alert(service_name, 'resource', f"High CPU usage: {service_metrics['cpu_usage']:.1f}%", 'critical')
                    elif service_metrics['cpu_usage'] > 60:
                        generate_alert(service_name, 'resource', f"Elevated CPU usage: {service_metrics['cpu_usage']:.1f}%", 'warning')
                    
                    if service_metrics['response_time'] > 200:
                        generate_alert(service_name, 'performance', f"Slow response time: {service_metrics['response_time']:.0f}ms", 'warning')
                    
                    if service_metrics['error_count'] > 2:
                        generate_alert(service_name, 'reliability', f"Multiple errors detected: {service_metrics['error_count']}", 'critical')
            
            # System-level alerts
            if current_metrics:
                if current_metrics['health_score'] < 60:
                    generate_alert('System', 'health', f"System health degraded: {current_metrics['health_score']:.1f}%", 'critical')
                elif current_metrics['health_score'] < 80:
                    generate_alert('System', 'health', f"System health warning: {current_metrics['health_score']:.1f}%", 'warning')
        
        # Auto-refresh the page if enabled
        if auto_refresh:
            time.sleep(1)  # Small delay to show the refresh status
            st.rerun()
        
        # Service status summary
        total_services = len(services_config)
        running_services = len([s for s in st.session_state.running_processes.values() if s.get('status') == 'running'])
        starting_services = len([s for s in st.session_state.running_processes.values() if s.get('status') == 'starting'])
        
        # Top-level metrics with health score
        metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
        
        with metric_col1:
            st.metric("Total Services", total_services)
        
        with metric_col2:
            st.metric("Running Services", running_services)
        
        with metric_col3:
            st.metric("Starting Services", starting_services)
            
        with metric_col4:
            health_score = st.session_state.metrics_data['system_health_score']
            st.metric("System Health", f"{health_score:.1f}%", 
                     delta=f"{'🟢' if health_score > 80 else '🟡' if health_score > 60 else '🔴'}")
        
        # Real-time charts
        if len(st.session_state.metrics_data['system_metrics']) > 0:
            st.markdown("### 📈 Live System Metrics")
            
            # Create DataFrame for charts
            metrics_df = pd.DataFrame(list(st.session_state.metrics_data['system_metrics']))
            
            # System resource charts
            chart_col1, chart_col2 = st.columns(2)
            
            with chart_col1:
                st.subheader("🖥️ CPU & Memory Usage")
                resource_chart_data = metrics_df[['timestamp', 'cpu_usage', 'memory_usage']].copy()
                resource_chart_data.set_index('timestamp', inplace=True)
                st.line_chart(resource_chart_data, width=400, height=250)
            
            with chart_col2:
                st.subheader("📡 Network & Disk I/O")
                io_chart_data = metrics_df[['timestamp', 'network_io', 'disk_io']].copy()
                io_chart_data.set_index('timestamp', inplace=True)
                st.line_chart(io_chart_data, width=400, height=250)
            
            # Request metrics charts
            chart_col3, chart_col4 = st.columns(2)
            
            with chart_col3:
                st.subheader("📊 Request Volume & Errors")
                request_chart_data = metrics_df[['timestamp', 'total_requests', 'error_count']].copy()
                request_chart_data.set_index('timestamp', inplace=True)
                st.line_chart(request_chart_data, width=400, height=250)
            
            with chart_col4:
                st.subheader("⚡ Response Times")
                response_chart_data = metrics_df[['timestamp', 'avg_response_time']].copy()
                response_chart_data.set_index('timestamp', inplace=True)
                st.line_chart(response_chart_data, width=400, height=250)
            
            # Health score trend
            st.subheader("💚 System Health Score Over Time")
            health_chart_data = metrics_df[['timestamp', 'health_score']].copy()
            health_chart_data.set_index('timestamp', inplace=True)
            st.line_chart(health_chart_data, width=0, height=200)
        
        # Service details table
        st.subheader("📋 Service Details")
        
        service_data = []
        for service_name, config in services_config.items():
            service_info = st.session_state.running_processes.get(service_name, {})
            service_data.append({
                'Service': service_name,
                'Port': config['port'],
                'Status': service_info.get('status', 'stopped'),
                'Uptime': str(datetime.now() - service_info.get('start_time', datetime.now()))[:8] if 'start_time' in service_info else 'N/A'
            })
        
        st.dataframe(service_data, width=0)
        
        # Per-Service Metrics
        if any(service_name in st.session_state.metrics_data['service_metrics'] for service_name in st.session_state.running_processes):
            st.markdown("### 🔍 Per-Service Metrics")
            
            # Service metrics tabs
            service_tabs = st.tabs([f"📊 {svc}" for svc in st.session_state.running_processes.keys() if svc in st.session_state.metrics_data['service_metrics']])
            
            for idx, service_name in enumerate([svc for svc in st.session_state.running_processes.keys() if svc in st.session_state.metrics_data['service_metrics']]):
                with service_tabs[idx]:
                    service_metrics = list(st.session_state.metrics_data['service_metrics'][service_name])
                    
                    if service_metrics:
                        service_df = pd.DataFrame(service_metrics)
                        
                        # Service KPIs
                        latest_metrics = service_metrics[-1]
                        kpi_col1, kpi_col2, kpi_col3, kpi_col4 = st.columns(4)
                        
                        with kpi_col1:
                            st.metric("CPU Usage", f"{latest_metrics['cpu_usage']:.1f}%")
                        with kpi_col2:
                            st.metric("Memory", f"{latest_metrics['memory_usage']:.1f}%")
                        with kpi_col3:
                            st.metric("Response Time", f"{latest_metrics['response_time']:.0f}ms")
                        with kpi_col4:
                            st.metric("Throughput", f"{latest_metrics['throughput']:.1f} req/s")
                        
                        # Service performance charts
                        perf_col1, perf_col2 = st.columns(2)
                        
                        with perf_col1:
                            st.caption("Resource Usage Over Time")
                            resource_data = service_df[['timestamp', 'cpu_usage', 'memory_usage']].copy()
                            resource_data.set_index('timestamp', inplace=True)
                            st.line_chart(resource_data, height=200)
                        
                        with perf_col2:
                            st.caption("Response Time & Throughput")
                            perf_data = service_df[['timestamp', 'response_time', 'throughput']].copy()
                            perf_data.set_index('timestamp', inplace=True)
                            st.line_chart(perf_data, height=200)
        
        # System Alerts
        if st.session_state.metrics_data['alerts']:
            st.markdown("### 🚨 System Alerts")
            
            # Filter alerts by severity
            critical_alerts = [a for a in st.session_state.metrics_data['alerts'] if a['severity'] == 'critical']
            warning_alerts = [a for a in st.session_state.metrics_data['alerts'] if a['severity'] == 'warning']
            
            if critical_alerts:
                st.error(f"🔴 {len(critical_alerts)} Critical Alert(s)")
                for alert in critical_alerts[-3:]:  # Show last 3 critical
                    st.error(f"**{alert['service']}**: {alert['message']} ({alert['timestamp'].strftime('%H:%M:%S')})")
            
            if warning_alerts:
                st.warning(f"🟡 {len(warning_alerts)} Warning(s)")
                for alert in warning_alerts[-2:]:  # Show last 2 warnings
                    st.warning(f"**{alert['service']}**: {alert['message']} ({alert['timestamp'].strftime('%H:%M:%S')})")
        
        # Service navigation
        st.subheader("🔗 Service Navigation")
        for service_name, config in services_config.items():
            if service_name in st.session_state.running_processes and st.session_state.running_processes[service_name].get('status') == 'running':
                port = config['port']
                script_path = config['script']
                
                # Create navigation button for each running service
                if st.button(f"Open {service_name}", key=f"nav_{service_name}"):
                    # Store the selected service in session state
                    st.session_state.selected_service = service_name
                    st.session_state.service_config = config
                    st.rerun()
                
                st.caption(f"Port: {port} | Script: {script_path}")
    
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
    
    # Service viewer section
    if hasattr(st.session_state, 'selected_service') and st.session_state.selected_service:
        st.markdown("---")
        st.header(f"📱 {st.session_state.selected_service.replace('-', ' ').title()}")
        
        # Back button
        if st.button("← Back to Dashboard"):
            del st.session_state.selected_service
            st.rerun()
        
        # Load and display the selected service
        try:
            service_config = st.session_state.service_config
            script_path = service_config['script']
            
            # Import and run the service module
            if script_path == 'services/service_registry.py':
                st.markdown("### 📋 Service Registry")
                st.markdown("Central service discovery and health monitoring hub")
                
                # Basic service registry simulation
                st.subheader("Registered Services")
                for svc_name, svc_config in services_config.items():
                    if svc_name in st.session_state.running_processes:
                        st.write(f"✅ **{svc_name}** - Port {svc_config['port']} - Running")
                    else:
                        st.write(f"❌ **{svc_name}** - Port {svc_config['port']} - Stopped")
            
            elif script_path == 'services/user_service.py':
                st.markdown("### 👥 User Service")
                st.markdown("User management and authentication service")
                
                # Sample user data
                users = [
                    {"id": "user1", "username": "john_doe", "email": "john@example.com"},
                    {"id": "user2", "username": "jane_smith", "email": "jane@example.com"},
                    {"id": "user3", "username": "bob_wilson", "email": "bob@example.com"}
                ]
                
                st.subheader("Current Users")
                st.dataframe(users, use_container_width=True)
                
                # Add new user form
                with st.form("add_user"):
                    st.subheader("Add New User")
                    username = st.text_input("Username")
                    email = st.text_input("Email")
                    if st.form_submit_button("Add User"):
                        if username and email:
                            st.success(f"User {username} added successfully!")
            
            elif script_path == 'services/product_service.py':
                st.markdown("### 📦 Product Service")
                st.markdown("Product catalog and inventory management")
                
                # Sample product data
                products = [
                    {"id": "prod1", "name": "Laptop", "price": 999.99, "inventory": 50},
                    {"id": "prod2", "name": "Phone", "price": 699.99, "inventory": 30},
                    {"id": "prod3", "name": "Book", "price": 19.99, "inventory": 100},
                    {"id": "prod4", "name": "Headphones", "price": 149.99, "inventory": 25}
                ]
                
                st.subheader("Product Catalog")
                st.dataframe(products, use_container_width=True)
                
                # Inventory management
                st.subheader("Update Inventory")
                selected_product = st.selectbox("Select Product", [p["name"] for p in products])
                new_inventory = st.number_input("New Inventory Count", min_value=0, value=50)
                if st.button("Update Inventory"):
                    st.success(f"Updated {selected_product} inventory to {new_inventory}")
            
            elif script_path == 'services/order_service.py':
                st.markdown("### 🛒 Order Service")
                st.markdown("Order processing and management")
                
                # Sample order data
                orders = [
                    {"id": "order1", "user": "john_doe", "total": 999.99, "status": "completed"},
                    {"id": "order2", "user": "jane_smith", "total": 1399.98, "status": "processing"},
                    {"id": "order3", "user": "bob_wilson", "total": 19.99, "status": "pending"}
                ]
                
                st.subheader("Current Orders")
                st.dataframe(orders, use_container_width=True)
                
                # Create new order
                with st.form("create_order"):
                    st.subheader("Create New Order")
                    user_id = st.text_input("User ID")
                    product_id = st.text_input("Product ID")
                    quantity = st.number_input("Quantity", min_value=1, value=1)
                    if st.form_submit_button("Create Order"):
                        if user_id and product_id:
                            st.success(f"Order created for {user_id}!")
            
            elif script_path == 'monitoring/dashboard.py':
                st.markdown("### 📊 Monitoring Dashboard")
                st.markdown("Real-time monitoring and alerting")
                
                # System metrics
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("System Health", "95.2%")
                with col2:
                    st.metric("Active Services", len([s for s in st.session_state.running_processes.values() if s.get('status') == 'running']))
                with col3:
                    st.metric("Total Requests", "1,247")
                with col4:
                    st.metric("Error Rate", "0.8%")
                
                # Sample alerts
                st.subheader("Recent Alerts")
                alerts = [
                    {"time": "14:30", "service": "user-service", "message": "High response time detected", "severity": "Warning"},
                    {"time": "14:25", "service": "product-service", "message": "Low inventory alert", "severity": "Info"},
                    {"time": "14:20", "service": "order-service", "message": "Payment processing delay", "severity": "Warning"}
                ]
                for alert in alerts:
                    severity_color = {"Warning": "🟡", "Info": "🔵", "Critical": "🔴"}.get(alert["severity"], "⚪")
                    st.write(f"{severity_color} **{alert['time']}** - {alert['service']}: {alert['message']}")
            
            elif script_path == 'load_balancer/balancer.py':
                st.markdown("### ⚖️ Load Balancer")
                st.markdown("Traffic distribution and fault tolerance")
                
                # Load balancing metrics
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Total Requests", "2,456")
                with col2:
                    st.metric("Success Rate", "99.2%")
                with col3:
                    st.metric("Avg Response Time", "145ms")
                
                # Instance health
                st.subheader("Service Instance Health")
                instances = [
                    {"service": "user-service-1", "status": "healthy", "connections": 12},
                    {"service": "user-service-2", "status": "healthy", "connections": 8},
                    {"service": "product-service-1", "status": "healthy", "connections": 15},
                    {"service": "order-service-1", "status": "healthy", "connections": 6}
                ]
                
                for instance in instances:
                    status_icon = "🟢" if instance["status"] == "healthy" else "🔴"
                    st.write(f"{status_icon} **{instance['service']}** - {instance['connections']} active connections")
        
        except Exception as e:
            st.error(f"Error loading service: {str(e)}")
    
    # Auto-refresh toggle
    if st.checkbox("🔄 Auto-refresh (10 seconds)", value=False):
        time.sleep(10)
        st.rerun()

if __name__ == "__main__":
    main()
