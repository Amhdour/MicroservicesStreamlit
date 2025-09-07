import streamlit as st
import json
import time
import requests
import threading
from datetime import datetime, timedelta
import os

# Service registry data
if 'registry' not in st.session_state:
    st.session_state.registry = {}

if 'service_health' not in st.session_state:
    st.session_state.service_health = {}

def register_service(service_name, host, port, health_check_url=None):
    """Register a service in the registry"""
    service_id = f"{service_name}_{host}_{port}"
    st.session_state.registry[service_id] = {
        'name': service_name,
        'host': host,
        'port': port,
        'health_check_url': health_check_url or f"http://{host}:{port}/",
        'registered_at': datetime.now(),
        'last_heartbeat': datetime.now(),
        'status': 'registered'
    }
    return service_id

def deregister_service(service_id):
    """Remove a service from the registry"""
    if service_id in st.session_state.registry:
        del st.session_state.registry[service_id]
        if service_id in st.session_state.service_health:
            del st.session_state.service_health[service_id]
        return True
    return False

def check_service_health(service_id):
    """Check the health of a registered service"""
    if service_id not in st.session_state.registry:
        return False
    
    service = st.session_state.registry[service_id]
    try:
        response = requests.get(service['health_check_url'], timeout=5)
        is_healthy = response.status_code == 200
        
        st.session_state.service_health[service_id] = {
            'status': 'healthy' if is_healthy else 'unhealthy',
            'last_check': datetime.now(),
            'response_time': response.elapsed.total_seconds()
        }
        
        service['last_heartbeat'] = datetime.now()
        service['status'] = 'healthy' if is_healthy else 'unhealthy'
        
        return is_healthy
    except Exception as e:
        st.session_state.service_health[service_id] = {
            'status': 'unhealthy',
            'last_check': datetime.now(),
            'error': str(e)
        }
        service['status'] = 'unhealthy'
        return False

def get_healthy_services(service_name=None):
    """Get list of healthy services, optionally filtered by service name"""
    healthy_services = []
    for service_id, service in st.session_state.registry.items():
        if service_name and service['name'] != service_name:
            continue
        if service.get('status') == 'healthy':
            healthy_services.append(service)
    return healthy_services

def main():
    st.set_page_config(
        page_title="Service Registry",
        page_icon="📋",
        layout="wide"
    )
    
    st.title("📋 Service Registry")
    st.markdown("Central service discovery and health monitoring")
    st.markdown("---")
    
    # Auto-register some demo services
    if not st.session_state.registry:
        register_service("user-service", "localhost", 5002)
        register_service("product-service", "localhost", 5003)
        register_service("order-service", "localhost", 5004)
        register_service("monitoring-dashboard", "localhost", 5005)
        register_service("load-balancer", "localhost", 5006)
    
    # Main dashboard
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.header("🗄️ Registered Services")
        
        if st.session_state.registry:
            # Services table
            service_data = []
            for service_id, service in st.session_state.registry.items():
                health_info = st.session_state.service_health.get(service_id, {})
                
                service_data.append({
                    'Service ID': service_id,
                    'Name': service['name'],
                    'Host': service['host'],
                    'Port': service['port'],
                    'Status': service.get('status', 'unknown'),
                    'Last Heartbeat': service['last_heartbeat'].strftime('%H:%M:%S'),
                    'Response Time': f"{health_info.get('response_time', 0):.3f}s" if 'response_time' in health_info else 'N/A'
                })
            
            st.dataframe(service_data, use_container_width=True)
            
            # Health check all services
            if st.button("🔍 Check All Services Health"):
                with st.spinner("Checking service health..."):
                    for service_id in st.session_state.registry.keys():
                        check_service_health(service_id)
                st.success("Health check completed!")
                st.rerun()
            
        else:
            st.info("No services registered yet")
    
    with col2:
        st.header("➕ Register New Service")
        
        with st.form("register_service"):
            service_name = st.text_input("Service Name", placeholder="my-service")
            host = st.text_input("Host", value="localhost")
            port = st.number_input("Port", min_value=1000, max_value=65535, value=8000)
            health_check_url = st.text_input("Health Check URL (optional)", placeholder="http://localhost:8000/health")
            
            if st.form_submit_button("Register Service"):
                if service_name and host and port:
                    service_id = register_service(service_name, host, port, health_check_url)
                    st.success(f"Service registered with ID: {service_id}")
                    st.rerun()
                else:
                    st.error("Please fill in all required fields")
        
        st.markdown("---")
        st.header("🗑️ Deregister Service")
        
        if st.session_state.registry:
            service_to_remove = st.selectbox(
                "Select service to remove:",
                options=list(st.session_state.registry.keys()),
                format_func=lambda x: f"{st.session_state.registry[x]['name']} ({x})"
            )
            
            if st.button("Remove Service"):
                if deregister_service(service_to_remove):
                    st.success("Service removed successfully!")
                    st.rerun()
                else:
                    st.error("Failed to remove service")
    
    # Service discovery API endpoints simulation
    st.markdown("---")
    st.header("🔌 Service Discovery API")
    
    # Simulate API endpoints
    api_col1, api_col2 = st.columns(2)
    
    with api_col1:
        st.subheader("Available Endpoints")
        st.code("""
GET /services - List all services
GET /services/{name} - Get services by name
POST /register - Register a service
DELETE /services/{id} - Deregister service
GET /health/{id} - Check service health
        """)
    
    with api_col2:
        st.subheader("Service Discovery Query")
        
        query_service = st.text_input("Query service by name:", placeholder="user-service")
        
        if st.button("Query Services"):
            if query_service:
                services = get_healthy_services(query_service)
                if services:
                    st.json(services)
                else:
                    st.warning(f"No healthy services found for: {query_service}")
            else:
                # Return all services
                st.json(list(st.session_state.registry.values()))
    
    # Health monitoring summary
    st.markdown("---")
    st.header("💓 Health Monitoring Summary")
    
    if st.session_state.registry:
        # Calculate metrics
        total_services = len(st.session_state.registry)
        healthy_services = len([s for s in st.session_state.registry.values() if s.get('status') == 'healthy'])
        unhealthy_services = len([s for s in st.session_state.registry.values() if s.get('status') == 'unhealthy'])
        unknown_services = total_services - healthy_services - unhealthy_services
        
        # Metrics display
        metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
        
        with metric_col1:
            st.metric("Total Services", total_services)
        
        with metric_col2:
            st.metric("Healthy", healthy_services, delta=None)
        
        with metric_col3:
            st.metric("Unhealthy", unhealthy_services, delta=None)
        
        with metric_col4:
            st.metric("Unknown", unknown_services, delta=None)
        
        # Health status chart
        if total_services > 0:
            health_data = {
                'Healthy': healthy_services,
                'Unhealthy': unhealthy_services,
                'Unknown': unknown_services
            }
            st.bar_chart(health_data)
    
    # Auto-refresh
    if st.checkbox("🔄 Auto-refresh (30 seconds)", value=False):
        time.sleep(30)
        st.rerun()

if __name__ == "__main__":
    main()
