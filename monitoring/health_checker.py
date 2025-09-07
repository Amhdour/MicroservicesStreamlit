import streamlit as st
import requests
import time
import json
import threading
from datetime import datetime, timedelta
import concurrent.futures
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Health checker state
if 'health_checker_state' not in st.session_state:
    st.session_state.health_checker_state = {
        'services': {},
        'check_history': [],
        'running': False,
        'last_check': None,
        'check_interval': 30,
        'timeout': 5,
        'retries': 3,
        'alerts': []
    }

# Service endpoints for health checking
HEALTH_ENDPOINTS = {
    'service-registry': 'http://localhost:5001/',
    'user-service': 'http://localhost:5002/',
    'product-service': 'http://localhost:5003/',
    'order-service': 'http://localhost:5004/',
    'monitoring-dashboard': 'http://localhost:5005/',
    'load-balancer': 'http://localhost:5006/'
}

class HealthChecker:
    def __init__(self):
        self.services = HEALTH_ENDPOINTS.copy()
        self.timeout = st.session_state.health_checker_state['timeout']
        self.retries = st.session_state.health_checker_state['retries']
    
    def check_service_health(self, service_name, url):
        """Perform health check on a single service with retry logic"""
        for attempt in range(self.retries):
            try:
                start_time = time.time()
                response = requests.get(url, timeout=self.timeout)
                response_time = (time.time() - start_time) * 1000  # Convert to milliseconds
                
                # Determine health based on status code and response time
                is_healthy = (response.status_code == 200 and response_time < 5000)
                
                return {
                    'service': service_name,
                    'status': 'healthy' if is_healthy else 'unhealthy',
                    'status_code': response.status_code,
                    'response_time': response_time,
                    'timestamp': datetime.now(),
                    'attempt': attempt + 1,
                    'error': None if is_healthy else f"Status: {response.status_code}, Response time: {response_time:.0f}ms"
                }
                
            except requests.exceptions.Timeout:
                if attempt == self.retries - 1:
                    return {
                        'service': service_name,
                        'status': 'unhealthy',
                        'status_code': None,
                        'response_time': self.timeout * 1000,
                        'timestamp': datetime.now(),
                        'attempt': attempt + 1,
                        'error': 'Request timeout'
                    }
                time.sleep(1)  # Wait before retry
                
            except requests.exceptions.ConnectionError:
                if attempt == self.retries - 1:
                    return {
                        'service': service_name,
                        'status': 'unhealthy',
                        'status_code': None,
                        'response_time': None,
                        'timestamp': datetime.now(),
                        'attempt': attempt + 1,
                        'error': 'Connection refused - service may be down'
                    }
                time.sleep(1)
                
            except Exception as e:
                if attempt == self.retries - 1:
                    return {
                        'service': service_name,
                        'status': 'unhealthy',
                        'status_code': None,
                        'response_time': None,
                        'timestamp': datetime.now(),
                        'attempt': attempt + 1,
                        'error': str(e)
                    }
                time.sleep(1)
        
        # Fallback (should not reach here)
        return {
            'service': service_name,
            'status': 'unknown',
            'status_code': None,
            'response_time': None,
            'timestamp': datetime.now(),
            'attempt': self.retries,
            'error': 'Health check failed after all retries'
        }
    
    def check_all_services(self):
        """Check health of all registered services concurrently"""
        results = []
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(self.services)) as executor:
            # Submit all health checks
            future_to_service = {
                executor.submit(self.check_service_health, service_name, url): service_name
                for service_name, url in self.services.items()
            }
            
            # Collect results
            for future in concurrent.futures.as_completed(future_to_service):
                service_name = future_to_service[future]
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    logger.error(f"Health check failed for {service_name}: {e}")
                    results.append({
                        'service': service_name,
                        'status': 'error',
                        'status_code': None,
                        'response_time': None,
                        'timestamp': datetime.now(),
                        'attempt': 1,
                        'error': f"Health check execution failed: {str(e)}"
                    })
        
        return results

def analyze_health_trends(service_name, history_limit=20):
    """Analyze health trends for a service"""
    if 'health_checker_state' not in st.session_state:
        return {}
    
    history = st.session_state.health_checker_state['check_history']
    service_history = [
        check for check in history[-history_limit:] 
        if check['service'] == service_name
    ]
    
    if not service_history:
        return {}
    
    total_checks = len(service_history)
    healthy_checks = len([c for c in service_history if c['status'] == 'healthy'])
    uptime_percentage = (healthy_checks / total_checks) * 100 if total_checks > 0 else 0
    
    response_times = [c['response_time'] for c in service_history if c['response_time'] is not None]
    avg_response_time = sum(response_times) / len(response_times) if response_times else 0
    
    # Recent trend (last 5 checks vs previous 5)
    recent_checks = service_history[-5:]
    previous_checks = service_history[-10:-5] if len(service_history) >= 10 else []
    
    recent_uptime = (len([c for c in recent_checks if c['status'] == 'healthy']) / len(recent_checks)) * 100 if recent_checks else 0
    previous_uptime = (len([c for c in previous_checks if c['status'] == 'healthy']) / len(previous_checks)) * 100 if previous_checks else 0
    
    trend = "improving" if recent_uptime > previous_uptime else "degrading" if recent_uptime < previous_uptime else "stable"
    
    return {
        'total_checks': total_checks,
        'healthy_checks': healthy_checks,
        'uptime_percentage': uptime_percentage,
        'avg_response_time': avg_response_time,
        'trend': trend,
        'recent_uptime': recent_uptime,
        'last_check': service_history[-1] if service_history else None
    }

def generate_health_alert(check_result):
    """Generate alerts based on health check results"""
    alerts = []
    
    if check_result['status'] == 'unhealthy':
        alerts.append({
            'type': 'service_down',
            'severity': 'critical',
            'service': check_result['service'],
            'message': f"Service {check_result['service']} is unhealthy: {check_result.get('error', 'Unknown error')}",
            'timestamp': check_result['timestamp']
        })
    
    if check_result['response_time'] and check_result['response_time'] > 2000:
        alerts.append({
            'type': 'high_response_time',
            'severity': 'warning',
            'service': check_result['service'],
            'message': f"High response time for {check_result['service']}: {check_result['response_time']:.0f}ms",
            'timestamp': check_result['timestamp']
        })
    
    return alerts

def perform_health_check():
    """Perform a complete health check cycle"""
    health_checker = HealthChecker()
    
    try:
        # Perform health checks
        check_results = health_checker.check_all_services()
        
        # Update session state
        st.session_state.health_checker_state['last_check'] = datetime.now()
        
        # Add to history
        for result in check_results:
            st.session_state.health_checker_state['check_history'].append(result)
            
            # Generate alerts
            alerts = generate_health_alert(result)
            st.session_state.health_checker_state['alerts'].extend(alerts)
        
        # Keep history manageable (last 1000 checks)
        if len(st.session_state.health_checker_state['check_history']) > 1000:
            st.session_state.health_checker_state['check_history'] = \
                st.session_state.health_checker_state['check_history'][-1000:]
        
        # Keep alerts manageable (last 100 alerts)
        if len(st.session_state.health_checker_state['alerts']) > 100:
            st.session_state.health_checker_state['alerts'] = \
                st.session_state.health_checker_state['alerts'][-100:]
        
        return check_results
        
    except Exception as e:
        logger.error(f"Health check cycle failed: {e}")
        return []

def main():
    st.set_page_config(
        page_title="Health Checker",
        page_icon="🏥",
        layout="wide"
    )
    
    st.title("🏥 Microservices Health Checker")
    st.markdown("Automated health monitoring and alerting system")
    st.markdown("---")
    
    # Control panel
    control_col1, control_col2, control_col3, control_col4 = st.columns(4)
    
    with control_col1:
        if st.button("🔍 Run Health Check Now"):
            with st.spinner("Checking all services..."):
                results = perform_health_check()
                if results:
                    st.success(f"Health check completed! Checked {len(results)} services")
                else:
                    st.error("Health check failed!")
            st.rerun()
    
    with control_col2:
        # Check interval configuration
        new_interval = st.selectbox(
            "Check Interval (seconds):",
            options=[10, 30, 60, 300],
            index=1,
            key="interval_select"
        )
        st.session_state.health_checker_state['check_interval'] = new_interval
    
    with control_col3:
        # Timeout configuration
        new_timeout = st.selectbox(
            "Request Timeout (seconds):",
            options=[2, 5, 10, 15],
            index=1,
            key="timeout_select"
        )
        st.session_state.health_checker_state['timeout'] = new_timeout
    
    with control_col4:
        # Auto-refresh toggle
        auto_check = st.checkbox("🔄 Auto Health Check", value=False)
    
    # Current status overview
    st.header("📊 Current Service Status")
    
    last_check = st.session_state.health_checker_state['last_check']
    if last_check:
        st.info(f"Last check: {last_check.strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Get latest results for each service
        latest_results = {}
        for check in reversed(st.session_state.health_checker_state['check_history']):
            if check['service'] not in latest_results:
                latest_results[check['service']] = check
        
        if latest_results:
            # Service status grid
            status_cols = st.columns(3)
            
            for idx, (service_name, result) in enumerate(latest_results.items()):
                col_idx = idx % 3
                
                with status_cols[col_idx]:
                    # Status indicator
                    if result['status'] == 'healthy':
                        status_color = "🟢"
                        status_text = "Healthy"
                    elif result['status'] == 'unhealthy':
                        status_color = "🔴"
                        status_text = "Unhealthy"
                    else:
                        status_color = "🟡"
                        status_text = "Unknown"
                    
                    st.markdown(f"**{status_color} {service_name.replace('-', ' ').title()}**")
                    st.write(f"Status: {status_text}")
                    
                    if result['response_time']:
                        st.write(f"Response: {result['response_time']:.0f}ms")
                    
                    if result['error']:
                        st.error(f"Error: {result['error']}")
                    
                    st.write(f"Last check: {result['timestamp'].strftime('%H:%M:%S')}")
                    st.markdown("---")
    else:
        st.warning("No health checks performed yet. Click 'Run Health Check Now' to start.")
    
    # Detailed analysis
    tab1, tab2, tab3, tab4 = st.tabs(["📈 Trends Analysis", "🚨 Alerts", "📋 Check History", "⚙️ Configuration"])
    
    with tab1:
        st.header("Health Trends Analysis")
        
        if st.session_state.health_checker_state['check_history']:
            # Service selector
            available_services = list(set(
                check['service'] for check in st.session_state.health_checker_state['check_history']
            ))
            
            selected_service = st.selectbox(
                "Select service for detailed analysis:",
                options=available_services
            )
            
            if selected_service:
                trends = analyze_health_trends(selected_service)
                
                if trends:
                    # Trend metrics
                    trend_col1, trend_col2, trend_col3, trend_col4 = st.columns(4)
                    
                    with trend_col1:
                        st.metric("Uptime", f"{trends['uptime_percentage']:.1f}%")
                    
                    with trend_col2:
                        st.metric("Total Checks", trends['total_checks'])
                    
                    with trend_col3:
                        st.metric("Avg Response Time", f"{trends['avg_response_time']:.0f}ms")
                    
                    with trend_col4:
                        trend_indicator = {
                            'improving': '📈 Improving',
                            'degrading': '📉 Degrading', 
                            'stable': '➡️ Stable'
                        }.get(trends['trend'], '❓ Unknown')
                        st.metric("Trend", trend_indicator)
                    
                    # Response time chart
                    st.subheader("Response Time History")
                    
                    service_history = [
                        check for check in st.session_state.health_checker_state['check_history'][-50:]
                        if check['service'] == selected_service and check['response_time'] is not None
                    ]
                    
                    if service_history:
                        chart_data = {
                            'Response Time (ms)': [check['response_time'] for check in service_history]
                        }
                        st.line_chart(chart_data)
                    
                    # Health status timeline
                    st.subheader("Health Status Timeline")
                    
                    timeline_data = []
                    for check in service_history[-20:]:
                        timeline_data.append({
                            'Time': check['timestamp'].strftime('%H:%M:%S'),
                            'Status': check['status'],
                            'Response Time': f"{check['response_time']:.0f}ms" if check['response_time'] else 'N/A',
                            'Error': check.get('error', '') or 'None'
                        })
                    
                    st.dataframe(timeline_data, use_container_width=True)
                else:
                    st.info("No trend data available for this service")
        else:
            st.info("No health check data available. Run some health checks first.")
    
    with tab2:
        st.header("Health Alerts")
        
        alerts = st.session_state.health_checker_state['alerts']
        
        if alerts:
            # Alert filters
            alert_col1, alert_col2 = st.columns(2)
            
            with alert_col1:
                severity_filter = st.multiselect(
                    "Filter by severity:",
                    options=['critical', 'warning', 'info'],
                    default=['critical', 'warning']
                )
            
            with alert_col2:
                time_filter = st.selectbox(
                    "Time range:",
                    options=['Last hour', 'Last 24 hours', 'Last week', 'All time'],
                    index=1
                )
            
            # Filter alerts
            filtered_alerts = alerts
            
            if severity_filter:
                filtered_alerts = [a for a in filtered_alerts if a['severity'] in severity_filter]
            
            # Time filtering
            now = datetime.now()
            if time_filter == 'Last hour':
                cutoff = now - timedelta(hours=1)
            elif time_filter == 'Last 24 hours':
                cutoff = now - timedelta(days=1)
            elif time_filter == 'Last week':
                cutoff = now - timedelta(weeks=1)
            else:
                cutoff = None
            
            if cutoff:
                filtered_alerts = [a for a in filtered_alerts if a['timestamp'] > cutoff]
            
            # Display alerts
            if filtered_alerts:
                st.write(f"Showing {len(filtered_alerts)} alerts")
                
                for alert in sorted(filtered_alerts, key=lambda x: x['timestamp'], reverse=True)[:20]:
                    severity_icons = {
                        'critical': '🔴',
                        'warning': '🟡',
                        'info': '🔵'
                    }
                    
                    icon = severity_icons.get(alert['severity'], '⚪')
                    
                    with st.container():
                        alert_header, alert_time = st.columns([3, 1])
                        
                        with alert_header:
                            st.markdown(f"**{icon} {alert['type'].replace('_', ' ').title()}**")
                            st.write(f"Service: {alert['service']}")
                            st.write(f"Message: {alert['message']}")
                        
                        with alert_time:
                            st.write(alert['timestamp'].strftime('%H:%M:%S'))
                            st.write(alert['timestamp'].strftime('%Y-%m-%d'))
                        
                        st.markdown("---")
            else:
                st.success("No alerts match the current filter criteria")
        else:
            st.success("🎉 No alerts! All services are healthy")
        
        # Clear alerts
        if st.button("🧹 Clear All Alerts"):
            st.session_state.health_checker_state['alerts'] = []
            st.success("All alerts cleared!")
            st.rerun()
    
    with tab3:
        st.header("Health Check History")
        
        history = st.session_state.health_checker_state['check_history']
        
        if history:
            # History filters
            hist_col1, hist_col2 = st.columns(2)
            
            with hist_col1:
                service_filter = st.multiselect(
                    "Filter by service:",
                    options=list(set(check['service'] for check in history)),
                    default=list(set(check['service'] for check in history))
                )
            
            with hist_col2:
                status_filter = st.multiselect(
                    "Filter by status:",
                    options=['healthy', 'unhealthy', 'unknown', 'error'],
                    default=['healthy', 'unhealthy', 'unknown', 'error']
                )
            
            # Filter and display history
            filtered_history = [
                check for check in history
                if check['service'] in service_filter and check['status'] in status_filter
            ]
            
            if filtered_history:
                # Convert to display format
                display_history = []
                for check in sorted(filtered_history, key=lambda x: x['timestamp'], reverse=True)[:100]:
                    display_history.append({
                        'Timestamp': check['timestamp'].strftime('%Y-%m-%d %H:%M:%S'),
                        'Service': check['service'],
                        'Status': check['status'],
                        'Response Time': f"{check['response_time']:.0f}ms" if check['response_time'] else 'N/A',
                        'Status Code': check.get('status_code', 'N/A'),
                        'Attempts': check.get('attempt', 1),
                        'Error': check.get('error', '') or 'None'
                    })
                
                st.dataframe(display_history, use_container_width=True)
                st.info(f"Showing {len(display_history)} most recent matching records")
            else:
                st.info("No history records match the current filter criteria")
        else:
            st.info("No health check history available")
    
    with tab4:
        st.header("Health Checker Configuration")
        
        config_col1, config_col2 = st.columns(2)
        
        with config_col1:
            st.subheader("Service Endpoints")
            
            # Display and allow editing of service endpoints
            for service_name, endpoint in HEALTH_ENDPOINTS.items():
                st.text_input(
                    f"{service_name}:",
                    value=endpoint,
                    disabled=True,  # Read-only for now
                    key=f"endpoint_{service_name}"
                )
            
            st.info("Service endpoints are currently read-only")
        
        with config_col2:
            st.subheader("Check Parameters")
            
            # Retry configuration
            new_retries = st.slider("Retry attempts:", 1, 5, st.session_state.health_checker_state['retries'])
            st.session_state.health_checker_state['retries'] = new_retries
            
            # Alert thresholds
            st.subheader("Alert Thresholds")
            
            response_time_threshold = st.number_input(
                "High response time threshold (ms):",
                min_value=100,
                max_value=10000,
                value=2000
            )
            
            # History retention
            history_retention = st.slider("History retention (checks):", 100, 5000, 1000)
            
            if st.button("Save Configuration"):
                st.success("Configuration saved!")
    
    # Auto health check implementation
    if auto_check:
        interval = st.session_state.health_checker_state['check_interval']
        st.info(f"Auto health check enabled - checking every {interval} seconds")
        
        # Check if enough time has passed since last check
        last_check = st.session_state.health_checker_state['last_check']
        if not last_check or (datetime.now() - last_check).total_seconds() >= interval:
            with st.spinner("Auto health check in progress..."):
                perform_health_check()
            st.rerun()
        else:
            # Show countdown
            time_remaining = interval - (datetime.now() - last_check).total_seconds()
            st.info(f"Next auto check in {time_remaining:.0f} seconds")
            
            time.sleep(5)  # Wait 5 seconds before next check
            st.rerun()

if __name__ == "__main__":
    main()
