import streamlit as st
import requests
import time
import json
import logging
from datetime import datetime, timedelta
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
import threading
import uuid

# Configure logging
logging.basicConfig(level=logging.INFO)

class ServiceBase(ABC):
    """Base class for all microservices with common functionality"""
    
    def __init__(self, service_name: str, port: int, version: str = "1.0.0"):
        self.service_name = service_name
        self.port = port
        self.version = version
        self.service_id = f"{service_name}-{uuid.uuid4().hex[:8]}"
        
        # Initialize service state in session
        self._init_service_state()
        
        # Service registry configuration
        self.registry_url = "http://localhost:5001"
        self.health_check_endpoint = "/"
        
        # Metrics and monitoring
        self.start_time = datetime.now()
        
    def _init_service_state(self):
        """Initialize service state in Streamlit session"""
        state_key = f"{self.service_name}_state"
        
        if state_key not in st.session_state:
            st.session_state[state_key] = {
                'metrics': {
                    'total_requests': 0,
                    'successful_requests': 0,
                    'failed_requests': 0,
                    'avg_response_time': 0.0,
                    'last_request_time': None,
                    'uptime_start': self.start_time,
                    'errors': []
                },
                'health': {
                    'status': 'starting',
                    'last_health_check': None,
                    'consecutive_failures': 0
                },
                'config': {
                    'circuit_breaker_threshold': 5,
                    'request_timeout': 30,
                    'retry_attempts': 3,
                    'rate_limit_per_minute': 1000
                },
                'dependencies': [],
                'registered': False
            }
    
    def get_state(self) -> Dict[str, Any]:
        """Get the current service state"""
        state_key = f"{self.service_name}_state"
        return st.session_state.get(state_key, {})
    
    def update_state(self, updates: Dict[str, Any]):
        """Update service state"""
        state_key = f"{self.service_name}_state"
        current_state = st.session_state.get(state_key, {})
        
        # Deep update
        for key, value in updates.items():
            if isinstance(value, dict) and key in current_state:
                current_state[key].update(value)
            else:
                current_state[key] = value
        
        st.session_state[state_key] = current_state
    
    def record_request(self, success: bool = True, response_time: float = 0.0, error: str = None):
        """Record metrics for a request"""
        state = self.get_state()
        metrics = state.get('metrics', {})
        
        metrics['total_requests'] = metrics.get('total_requests', 0) + 1
        metrics['last_request_time'] = datetime.now()
        
        if success:
            metrics['successful_requests'] = metrics.get('successful_requests', 0) + 1
        else:
            metrics['failed_requests'] = metrics.get('failed_requests', 0) + 1
            if error:
                errors = metrics.get('errors', [])
                errors.append({
                    'timestamp': datetime.now(),
                    'error': error
                })
                # Keep only last 100 errors
                metrics['errors'] = errors[-100:]
        
        # Update average response time
        total_requests = metrics['total_requests']
        if total_requests > 0:
            current_avg = metrics.get('avg_response_time', 0.0)
            metrics['avg_response_time'] = (
                (current_avg * (total_requests - 1) + response_time) / total_requests
            )
        
        self.update_state({'metrics': metrics})
    
    def check_health(self) -> Dict[str, Any]:
        """Perform health check"""
        try:
            # Basic health check logic
            state = self.get_state()
            metrics = state.get('metrics', {})
            
            # Check error rate
            total_requests = metrics.get('total_requests', 0)
            failed_requests = metrics.get('failed_requests', 0)
            error_rate = (failed_requests / max(total_requests, 1)) * 100
            
            # Check uptime
            uptime_start = metrics.get('uptime_start', self.start_time)
            uptime = datetime.now() - uptime_start
            
            # Determine health status
            is_healthy = error_rate < 10  # Less than 10% error rate
            
            health_data = {
                'status': 'healthy' if is_healthy else 'unhealthy',
                'timestamp': datetime.now(),
                'service_id': self.service_id,
                'version': self.version,
                'uptime_seconds': uptime.total_seconds(),
                'error_rate': error_rate,
                'total_requests': total_requests,
                'avg_response_time': metrics.get('avg_response_time', 0.0)
            }
            
            # Update health state
            consecutive_failures = 0 if is_healthy else state.get('health', {}).get('consecutive_failures', 0) + 1
            
            self.update_state({
                'health': {
                    'status': 'healthy' if is_healthy else 'unhealthy',
                    'last_health_check': datetime.now(),
                    'consecutive_failures': consecutive_failures
                }
            })
            
            return health_data
            
        except Exception as e:
            error_health = {
                'status': 'error',
                'timestamp': datetime.now(),
                'error': str(e)
            }
            
            self.update_state({
                'health': {
                    'status': 'error',
                    'last_health_check': datetime.now(),
                    'consecutive_failures': state.get('health', {}).get('consecutive_failures', 0) + 1
                }
            })
            
            return error_health
    
    def register_with_service_registry(self):
        """Register this service with the service registry"""
        try:
            registration_data = {
                'service_name': self.service_name,
                'service_id': self.service_id,
                'host': 'localhost',
                'port': self.port,
                'version': self.version,
                'health_check_url': f"http://localhost:{self.port}{self.health_check_endpoint}",
                'timestamp': datetime.now().isoformat()
            }
            
            # In a real implementation, this would make an HTTP POST to the service registry
            # For simulation, we'll update our state
            self.update_state({'registered': True})
            
            st.success(f"Service {self.service_name} registered successfully!")
            return True
            
        except Exception as e:
            st.error(f"Failed to register service: {str(e)}")
            return False
    
    def discover_service(self, service_name: str) -> Optional[Dict[str, Any]]:
        """Discover another service through the service registry"""
        try:
            # In a real implementation, this would query the service registry
            # For simulation, return mock data
            service_ports = {
                'user-service': 5002,
                'product-service': 5003,
                'order-service': 5004,
                'monitoring-dashboard': 5005,
                'load-balancer': 5006
            }
            
            if service_name in service_ports:
                return {
                    'service_name': service_name,
                    'host': 'localhost',
                    'port': service_ports[service_name],
                    'health_check_url': f"http://localhost:{service_ports[service_name]}/"
                }
            
            return None
            
        except Exception as e:
            st.error(f"Service discovery failed for {service_name}: {str(e)}")
            return None
    
    def call_service(self, service_name: str, endpoint: str = "/", 
                    method: str = "GET", data: Dict = None, timeout: int = 5) -> Optional[Dict[str, Any]]:
        """Make a call to another service with fault tolerance"""
        start_time = time.time()
        
        try:
            # Discover the service
            service_info = self.discover_service(service_name)
            if not service_info:
                raise Exception(f"Service {service_name} not found")
            
            # Construct URL
            base_url = f"http://{service_info['host']}:{service_info['port']}"
            url = f"{base_url}{endpoint}"
            
            # For simulation, we'll mock the response instead of making actual HTTP calls
            response_time = time.time() - start_time
            
            # Simulate response
            mock_response = {
                'status': 'success',
                'service': service_name,
                'endpoint': endpoint,
                'method': method,
                'response_time': response_time * 1000,  # Convert to milliseconds
                'timestamp': datetime.now().isoformat()
            }
            
            # Record successful request
            self.record_request(success=True, response_time=response_time * 1000)
            
            return mock_response
            
        except Exception as e:
            response_time = time.time() - start_time
            self.record_request(success=False, response_time=response_time * 1000, error=str(e))
            raise e
    
    def retry_with_backoff(self, func, max_retries: int = 3, base_delay: float = 1.0):
        """Retry a function with exponential backoff"""
        for attempt in range(max_retries + 1):
            try:
                return func()
            except Exception as e:
                if attempt == max_retries:
                    raise e
                
                delay = base_delay * (2 ** attempt)
                time.sleep(delay)
                st.warning(f"Retry attempt {attempt + 1} after {delay}s delay")
    
    def circuit_breaker(self, func, failure_threshold: int = 5):
        """Simple circuit breaker implementation"""
        state = self.get_state()
        health = state.get('health', {})
        consecutive_failures = health.get('consecutive_failures', 0)
        
        if consecutive_failures >= failure_threshold:
            raise Exception(f"Circuit breaker OPEN for {self.service_name}")
        
        try:
            result = func()
            # Reset failure count on success
            self.update_state({
                'health': {
                    **health,
                    'consecutive_failures': 0
                }
            })
            return result
        except Exception as e:
            # Increment failure count
            self.update_state({
                'health': {
                    **health,
                    'consecutive_failures': consecutive_failures + 1
                }
            })
            raise e
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get service metrics"""
        state = self.get_state()
        metrics = state.get('metrics', {})
        
        # Calculate additional metrics
        uptime = datetime.now() - metrics.get('uptime_start', self.start_time)
        total_requests = metrics.get('total_requests', 0)
        
        return {
            'service_name': self.service_name,
            'service_id': self.service_id,
            'version': self.version,
            'uptime_seconds': uptime.total_seconds(),
            'total_requests': total_requests,
            'successful_requests': metrics.get('successful_requests', 0),
            'failed_requests': metrics.get('failed_requests', 0),
            'success_rate': (metrics.get('successful_requests', 0) / max(total_requests, 1)) * 100,
            'avg_response_time': metrics.get('avg_response_time', 0.0),
            'last_request_time': metrics.get('last_request_time'),
            'error_count': len(metrics.get('errors', []))
        }
    
    def render_service_header(self):
        """Render common service header UI"""
        st.title(f"{self.get_display_name()} Service")
        st.markdown(f"**Service ID:** {self.service_id}")
        st.markdown(f"**Version:** {self.version}")
        st.markdown(f"**Port:** {self.port}")
        
        # Health status
        health = self.get_state().get('health', {})
        status = health.get('status', 'unknown')
        
        status_colors = {
            'healthy': '🟢',
            'unhealthy': '🟡',
            'error': '🔴',
            'starting': '🔵'
        }
        
        status_icon = status_colors.get(status, '⚪')
        st.markdown(f"**Status:** {status_icon} {status.title()}")
        
        st.markdown("---")
    
    def render_metrics_dashboard(self):
        """Render common metrics dashboard"""
        metrics = self.get_metrics()
        
        # Metrics row
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Requests", metrics['total_requests'])
        
        with col2:
            st.metric("Success Rate", f"{metrics['success_rate']:.1f}%")
        
        with col3:
            st.metric("Avg Response Time", f"{metrics['avg_response_time']:.0f}ms")
        
        with col4:
            uptime_hours = metrics['uptime_seconds'] / 3600
            st.metric("Uptime", f"{uptime_hours:.1f}h")
    
    def render_health_status(self):
        """Render health status section"""
        st.subheader("🏥 Health Status")
        
        health_data = self.check_health()
        
        health_col1, health_col2 = st.columns(2)
        
        with health_col1:
            st.json(health_data)
        
        with health_col2:
            if st.button("🔄 Refresh Health Check"):
                health_data = self.check_health()
                st.success("Health check completed!")
                st.rerun()
    
    def render_error_log(self):
        """Render error log section"""
        st.subheader("🚨 Error Log")
        
        state = self.get_state()
        errors = state.get('metrics', {}).get('errors', [])
        
        if errors:
            for error in sorted(errors, key=lambda x: x['timestamp'], reverse=True)[:10]:
                with st.expander(f"Error at {error['timestamp'].strftime('%H:%M:%S')}"):
                    st.error(error['error'])
        else:
            st.success("No errors recorded")
    
    @abstractmethod
    def get_display_name(self) -> str:
        """Get the display name for this service"""
        pass
    
    @abstractmethod
    def render_service_specific_ui(self):
        """Render service-specific UI components"""
        pass

class ServiceRegistry:
    """Simple in-memory service registry for microservices"""
    
    def __init__(self):
        if 'service_registry' not in st.session_state:
            st.session_state.service_registry = {
                'services': {},
                'last_cleanup': datetime.now()
            }
    
    def register_service(self, service_data: Dict[str, Any]):
        """Register a service"""
        service_id = service_data.get('service_id')
        service_data['registered_at'] = datetime.now()
        service_data['last_heartbeat'] = datetime.now()
        
        st.session_state.service_registry['services'][service_id] = service_data
    
    def heartbeat(self, service_id: str):
        """Update service heartbeat"""
        if service_id in st.session_state.service_registry['services']:
            st.session_state.service_registry['services'][service_id]['last_heartbeat'] = datetime.now()
            return True
        return False
    
    def discover_services(self, service_name: str = None) -> List[Dict[str, Any]]:
        """Discover services by name"""
        services = st.session_state.service_registry['services']
        
        if service_name:
            return [
                service for service in services.values()
                if service.get('service_name') == service_name
            ]
        
        return list(services.values())
    
    def cleanup_stale_services(self, timeout_minutes: int = 5):
        """Remove services that haven't sent heartbeat recently"""
        cutoff_time = datetime.now() - timedelta(minutes=timeout_minutes)
        services = st.session_state.service_registry['services']
        
        stale_services = [
            service_id for service_id, service_data in services.items()
            if service_data.get('last_heartbeat', datetime.min) < cutoff_time
        ]
        
        for service_id in stale_services:
            del services[service_id]
        
        st.session_state.service_registry['last_cleanup'] = datetime.now()
        return len(stale_services)

def create_service_ui_wrapper(service_class):
    """Decorator to wrap a service class with common UI elements"""
    def wrapper(*args, **kwargs):
        service = service_class(*args, **kwargs)
        
        # Render common header
        service.render_service_header()
        
        # Render metrics
        service.render_metrics_dashboard()
        
        # Create tabs for service content
        tab1, tab2, tab3 = st.tabs(["🏢 Service", "📊 Metrics", "🛠️ Admin"])
        
        with tab1:
            # Render service-specific UI
            service.render_service_specific_ui()
        
        with tab2:
            service.render_health_status()
            service.render_error_log()
            
            # Additional metrics
            st.subheader("📈 Detailed Metrics")
            metrics = service.get_metrics()
            st.json(metrics)
        
        with tab3:
            st.subheader("⚙️ Service Administration")
            
            admin_col1, admin_col2 = st.columns(2)
            
            with admin_col1:
                if st.button("🔄 Restart Service"):
                    st.info("Service restart simulation")
                    service.update_state({
                        'health': {'status': 'starting'},
                        'metrics': {'uptime_start': datetime.now()}
                    })
                    st.success("Service restarted!")
                
                if st.button("📝 Register with Registry"):
                    service.register_with_service_registry()
            
            with admin_col2:
                if st.button("🧹 Clear Metrics"):
                    service.update_state({
                        'metrics': {
                            'total_requests': 0,
                            'successful_requests': 0,
                            'failed_requests': 0,
                            'avg_response_time': 0.0,
                            'errors': [],
                            'uptime_start': datetime.now()
                        }
                    })
                    st.success("Metrics cleared!")
                    st.rerun()
        
        return service
    
    return wrapper
