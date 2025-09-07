import streamlit as st
import json
import time
import requests
from datetime import datetime, timedelta
import random
import threading

# Monitoring data storage
if 'monitoring_data' not in st.session_state:
    st.session_state.monitoring_data = {
        'services': {},
        'alerts': [],
        'metrics': {
            'system_health': 95.0,
            'total_requests': 0,
            'error_rate': 0.05,
            'avg_response_time': 150
        },
        'last_update': datetime.now()
    }

# Service configuration
SERVICES_CONFIG = {
    'service-registry': {'port': 5001, 'name': 'Service Registry'},
    'user-service': {'port': 5002, 'name': 'User Service'},
    'product-service': {'port': 5003, 'name': 'Product Service'},
    'order-service': {'port': 5004, 'name': 'Order Service'},
    'load-balancer': {'port': 5006, 'name': 'Load Balancer'}
}

def check_service_health(service_name, port, timeout=2):
    """Check if a service is healthy"""
    try:
        # Simulate health check
        response_time = random.uniform(50, 300)  # Simulate response time
        is_healthy = random.random() > 0.1  # 90% uptime simulation
        
        status = 'healthy' if is_healthy else 'unhealthy'
        
        return {
            'status': status,
            'response_time': response_time,
            'timestamp': datetime.now(),
            'error': None if is_healthy else 'Service timeout or error'
        }
    except Exception as e:
        return {
            'status': 'unhealthy',
            'response_time': timeout * 1000,  # Convert to milliseconds
            'timestamp': datetime.now(),
            'error': str(e)
        }

def update_service_monitoring():
    """Update monitoring data for all services"""
    for service_id, config in SERVICES_CONFIG.items():
        health_data = check_service_health(service_id, config['port'])
        
        if service_id not in st.session_state.monitoring_data['services']:
            st.session_state.monitoring_data['services'][service_id] = {
                'name': config['name'],
                'port': config['port'],
                'health_history': [],
                'uptime_start': datetime.now(),
                'total_requests': 0,
                'error_count': 0
            }
        
        service_data = st.session_state.monitoring_data['services'][service_id]
        
        # Add health check to history
        service_data['health_history'].append(health_data)
        
        # Keep only last 50 health checks
        if len(service_data['health_history']) > 50:
            service_data['health_history'] = service_data['health_history'][-50:]
        
        # Update counters
        service_data['total_requests'] += 1
        if health_data['status'] != 'healthy':
            service_data['error_count'] += 1
    
    st.session_state.monitoring_data['last_update'] = datetime.now()

def generate_alert(service_name, alert_type, message, severity='warning'):
    """Generate a monitoring alert"""
    alert = {
        'id': f"alert_{len(st.session_state.monitoring_data['alerts'])}",
        'service': service_name,
        'type': alert_type,
        'message': message,
        'severity': severity,
        'timestamp': datetime.now(),
        'acknowledged': False
    }
    
    st.session_state.monitoring_data['alerts'].append(alert)
    
    # Keep only last 100 alerts
    if len(st.session_state.monitoring_data['alerts']) > 100:
        st.session_state.monitoring_data['alerts'] = st.session_state.monitoring_data['alerts'][-100:]

def check_for_alerts():
    """Check services and generate alerts for issues"""
    for service_id, service_data in st.session_state.monitoring_data['services'].items():
        if service_data['health_history']:
            latest_health = service_data['health_history'][-1]
            
            # High response time alert
            if latest_health['response_time'] > 1000:
                generate_alert(
                    service_id,
                    'performance',
                    f"High response time: {latest_health['response_time']:.1f}ms",
                    'warning'
                )
            
            # Service down alert
            if latest_health['status'] != 'healthy':
                generate_alert(
                    service_id,
                    'availability',
                    f"Service unhealthy: {latest_health.get('error', 'Unknown error')}",
                    'critical'
                )
            
            # Calculate error rate
            recent_checks = service_data['health_history'][-10:]  # Last 10 checks
            error_count = len([h for h in recent_checks if h['status'] != 'healthy'])
            error_rate = error_count / len(recent_checks)
            
            if error_rate > 0.3:  # 30% error rate
                generate_alert(
                    service_id,
                    'reliability',
                    f"High error rate: {error_rate*100:.1f}%",
                    'critical'
                )

def get_system_overview():
    """Get overall system health overview"""
    services = st.session_state.monitoring_data['services']
    
    total_services = len(services)
    healthy_services = 0
    total_response_time = 0
    total_requests = 0
    total_errors = 0
    
    for service_data in services.values():
        if service_data['health_history']:
            latest = service_data['health_history'][-1]
            if latest['status'] == 'healthy':
                healthy_services += 1
            total_response_time += latest['response_time']
        
        total_requests += service_data.get('total_requests', 0)
        total_errors += service_data.get('error_count', 0)
    
    avg_response_time = total_response_time / max(total_services, 1)
    error_rate = total_errors / max(total_requests, 1)
    system_health = (healthy_services / max(total_services, 1)) * 100
    
    return {
        'total_services': total_services,
        'healthy_services': healthy_services,
        'unhealthy_services': total_services - healthy_services,
        'avg_response_time': avg_response_time,
        'total_requests': total_requests,
        'error_rate': error_rate,
        'system_health': system_health
    }

def main():
    st.set_page_config(
        page_title="Monitoring Dashboard",
        page_icon="📊",
        layout="wide"
    )
    
    st.title("📊 Microservices Monitoring Dashboard")
    st.markdown("Real-time monitoring and alerting for microservices architecture")
    st.markdown("---")
    
    # Update monitoring data
    update_service_monitoring()
    check_for_alerts()
    
    # System overview
    overview = get_system_overview()
    
    # Top-level metrics
    metric_col1, metric_col2, metric_col3, metric_col4, metric_col5 = st.columns(5)
    
    with metric_col1:
        st.metric(
            "System Health", 
            f"{overview['system_health']:.1f}%",
            delta=f"{random.uniform(-2, 2):.1f}%" if overview['system_health'] > 0 else None
        )
    
    with metric_col2:
        st.metric(
            "Services Up", 
            f"{overview['healthy_services']}/{overview['total_services']}",
            delta=None
        )
    
    with metric_col3:
        st.metric(
            "Avg Response Time", 
            f"{overview['avg_response_time']:.0f}ms",
            delta=f"{random.uniform(-20, 20):.0f}ms"
        )
    
    with metric_col4:
        st.metric(
            "Total Requests", 
            overview['total_requests'],
            delta=f"+{random.randint(5, 25)}"
        )
    
    with metric_col5:
        error_rate_percent = overview['error_rate'] * 100
        st.metric(
            "Error Rate", 
            f"{error_rate_percent:.2f}%",
            delta=f"{random.uniform(-0.5, 0.5):.2f}%"
        )
    
    # Main dashboard tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🏥 Service Health", 
        "🚨 Alerts & Incidents", 
        "📈 Performance Metrics", 
        "🔄 Real-time Logs",
        "⚙️ Configuration"
    ])
    
    with tab1:
        st.header("Service Health Status")
        
        # Service status grid
        service_col1, service_col2 = st.columns(2)
        
        with service_col1:
            st.subheader("🩺 Service Status Overview")
            
            for service_id, service_data in st.session_state.monitoring_data['services'].items():
                with st.container():
                    col_status, col_metrics = st.columns([1, 2])
                    
                    with col_status:
                        if service_data['health_history']:
                            latest = service_data['health_history'][-1]
                            
                            if latest['status'] == 'healthy':
                                status_icon = "🟢"
                                status_text = "Healthy"
                            else:
                                status_icon = "🔴"
                                status_text = "Unhealthy"
                            
                            st.markdown(f"**{status_icon} {service_data['name']}**")
                            st.caption(f"Status: {status_text}")
                            st.caption(f"Port: {service_data['port']}")
                    
                    with col_metrics:
                        if service_data['health_history']:
                            uptime_duration = datetime.now() - service_data['uptime_start']
                            uptime_hours = uptime_duration.total_seconds() / 3600
                            
                            st.metric("Response Time", f"{latest['response_time']:.0f}ms")
                            st.metric("Uptime", f"{uptime_hours:.1f}h")
                            
                            # Calculate availability
                            recent_checks = service_data['health_history'][-20:]
                            healthy_count = len([h for h in recent_checks if h['status'] == 'healthy'])
                            availability = (healthy_count / len(recent_checks)) * 100
                            st.metric("Availability", f"{availability:.1f}%")
                    
                    st.markdown("---")
        
        with service_col2:
            st.subheader("📊 Service Health Trends")
            
            # Health trend chart for selected service
            selected_service = st.selectbox(
                "Select service for detailed view:",
                options=list(st.session_state.monitoring_data['services'].keys()),
                format_func=lambda x: st.session_state.monitoring_data['services'][x]['name']
            )
            
            if selected_service:
                service_data = st.session_state.monitoring_data['services'][selected_service]
                
                if service_data['health_history']:
                    # Response time chart
                    st.subheader("Response Time Trend")
                    response_times = [h['response_time'] for h in service_data['health_history'][-20:]]
                    timestamps = [i for i in range(len(response_times))]
                    
                    chart_data = {f'Response Time (ms)': response_times}
                    st.line_chart(chart_data)
                    
                    # Health status history
                    st.subheader("Health Status History")
                    status_history = []
                    for h in service_data['health_history'][-20:]:
                        status_history.append({
                            'timestamp': h['timestamp'].strftime('%H:%M:%S'),
                            'status': h['status'],
                            'response_time': f"{h['response_time']:.0f}ms"
                        })
                    
                    st.dataframe(status_history, use_container_width=True)
                
                # Service actions
                st.subheader("Service Actions")
                
                action_col1, action_col2 = st.columns(2)
                
                with action_col1:
                    if st.button(f"Restart {service_data['name']}", type="secondary"):
                        st.info(f"Would restart {service_data['name']} service")
                        generate_alert(selected_service, 'action', f"Service restart initiated", 'info')
                
                with action_col2:
                    if st.button(f"Scale {service_data['name']}", type="secondary"):
                        st.info(f"Would scale {service_data['name']} service")
                        generate_alert(selected_service, 'action', f"Service scaling initiated", 'info')
    
    with tab2:
        st.header("Alerts & Incidents")
        
        alert_col1, alert_col2 = st.columns([2, 1])
        
        with alert_col1:
            st.subheader("🚨 Active Alerts")
            
            alerts = st.session_state.monitoring_data['alerts']
            
            if alerts:
                # Filter controls
                severity_filter = st.multiselect(
                    "Filter by severity:",
                    options=['critical', 'warning', 'info'],
                    default=['critical', 'warning', 'info']
                )
                
                # Show recent alerts
                recent_alerts = sorted(alerts, key=lambda x: x['timestamp'], reverse=True)[:20]
                filtered_alerts = [a for a in recent_alerts if a['severity'] in severity_filter]
                
                for alert in filtered_alerts:
                    severity_colors = {
                        'critical': '🔴',
                        'warning': '🟡', 
                        'info': '🔵'
                    }
                    
                    severity_icon = severity_colors.get(alert['severity'], '⚪')
                    
                    with st.container():
                        alert_header_col, alert_time_col = st.columns([3, 1])
                        
                        with alert_header_col:
                            st.markdown(f"**{severity_icon} {alert['type'].title()} Alert**")
                            st.write(f"Service: {alert['service']}")
                            st.write(f"Message: {alert['message']}")
                        
                        with alert_time_col:
                            st.write(alert['timestamp'].strftime('%H:%M:%S'))
                            if not alert['acknowledged']:
                                if st.button(f"Ack", key=f"ack_{alert['id']}"):
                                    alert['acknowledged'] = True
                                    st.success("Alert acknowledged")
                                    st.rerun()
                        
                        st.markdown("---")
            
            else:
                st.success("🎉 No active alerts! All systems operating normally.")
        
        with alert_col2:
            st.subheader("📈 Alert Statistics")
            
            if alerts:
                # Alert counts by severity
                severity_counts = {}
                for alert in alerts[-50:]:  # Last 50 alerts
                    severity = alert['severity']
                    severity_counts[severity] = severity_counts.get(severity, 0) + 1
                
                st.bar_chart(severity_counts)
                
                # Recent alert summary
                st.subheader("Recent Activity")
                
                for severity, count in severity_counts.items():
                    st.metric(f"{severity.title()} Alerts", count)
            
            # Alert configuration
            st.subheader("⚙️ Alert Configuration")
            
            st.write("**Thresholds:**")
            st.write("• Response Time: > 1000ms")
            st.write("• Error Rate: > 30%")
            st.write("• Availability: < 95%")
            
            if st.button("Test Alert"):
                generate_alert(
                    'monitoring-dashboard',
                    'test',
                    'This is a test alert',
                    'info'
                )
                st.success("Test alert generated!")
                st.rerun()
    
    with tab3:
        st.header("Performance Metrics")
        
        perf_col1, perf_col2 = st.columns(2)
        
        with perf_col1:
            st.subheader("📊 System Performance")
            
            # Generate sample performance data
            performance_metrics = {
                'CPU Usage': random.uniform(20, 80),
                'Memory Usage': random.uniform(30, 70),
                'Network I/O': random.uniform(10, 90),
                'Disk Usage': random.uniform(15, 60)
            }
            
            for metric, value in performance_metrics.items():
                st.progress(value / 100)
                st.write(f"{metric}: {value:.1f}%")
            
            # Request volume chart
            st.subheader("Request Volume Trend")
            
            # Simulate request volume data
            request_data = {}
            for i in range(24):  # 24 hours
                hour = f"{i:02d}:00"
                request_data[hour] = random.randint(100, 1000)
            
            st.line_chart(request_data)
        
        with perf_col2:
            st.subheader("🎯 SLA Metrics")
            
            # SLA tracking
            sla_metrics = {
                'Availability': {'current': 99.2, 'target': 99.9},
                'Response Time': {'current': 145, 'target': 200},
                'Error Rate': {'current': 0.8, 'target': 1.0},
                'Throughput': {'current': 850, 'target': 500}
            }
            
            for metric, data in sla_metrics.items():
                current = data['current']
                target = data['target']
                
                if metric == 'Error Rate':
                    status = "✅" if current <= target else "⚠️"
                else:
                    status = "✅" if current >= target else "⚠️"
                
                st.metric(
                    f"{status} {metric}",
                    f"{current}{' RPM' if metric == 'Throughput' else 'ms' if metric == 'Response Time' else '%'}",
                    delta=f"Target: {target}"
                )
            
            # Latency percentiles
            st.subheader("Response Time Percentiles")
            
            percentiles = {
                'P50': random.uniform(80, 120),
                'P90': random.uniform(150, 250),
                'P95': random.uniform(200, 350),
                'P99': random.uniform(300, 500)
            }
            
            st.bar_chart(percentiles)
    
    with tab4:
        st.header("Real-time Service Logs")
        
        # Log level filter
        log_levels = st.multiselect(
            "Filter log levels:",
            options=['INFO', 'WARNING', 'ERROR', 'CRITICAL'],
            default=['WARNING', 'ERROR', 'CRITICAL']
        )
        
        # Generate sample log entries
        log_entries = []
        log_messages = [
            "User authentication successful",
            "Database connection established",
            "Cache miss for key: user_profile_123",
            "Order processing completed",
            "High memory usage detected",
            "Service health check passed",
            "API rate limit exceeded",
            "Transaction rolled back due to error"
        ]
        
        services = list(SERVICES_CONFIG.keys())
        levels = ['INFO', 'WARNING', 'ERROR', 'CRITICAL']
        
        for i in range(50):
            timestamp = datetime.now() - timedelta(minutes=random.randint(0, 120))
            level = random.choice(levels)
            service = random.choice(services)
            message = random.choice(log_messages)
            
            if level in log_levels:
                log_entries.append({
                    'Timestamp': timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                    'Level': level,
                    'Service': service,
                    'Message': message
                })
        
        # Sort by timestamp (newest first)
        log_entries.sort(key=lambda x: x['Timestamp'], reverse=True)
        
        # Display logs
        if log_entries:
            st.dataframe(log_entries[:30], use_container_width=True)  # Show last 30 entries
        else:
            st.info("No logs match the current filter criteria")
        
        # Log streaming simulation
        if st.checkbox("🔴 Live Log Stream"):
            log_placeholder = st.empty()
            
            with log_placeholder.container():
                st.write("**Live Logs:**")
                
                # Simulate new log entry
                new_log = {
                    'timestamp': datetime.now().strftime('%H:%M:%S'),
                    'level': random.choice(['INFO', 'WARNING', 'ERROR']),
                    'service': random.choice(services),
                    'message': random.choice(log_messages)
                }
                
                level_colors = {
                    'INFO': '🔵',
                    'WARNING': '🟡',
                    'ERROR': '🔴',
                    'CRITICAL': '🚫'
                }
                
                icon = level_colors.get(new_log['level'], '⚪')
                st.write(f"{icon} [{new_log['timestamp']}] {new_log['level']} - {new_log['service']}: {new_log['message']}")
    
    with tab5:
        st.header("Monitoring Configuration")
        
        config_col1, config_col2 = st.columns(2)
        
        with config_col1:
            st.subheader("⚙️ Monitoring Settings")
            
            # Monitoring intervals
            health_check_interval = st.slider("Health check interval (seconds)", 5, 60, 10)
            alert_cooldown = st.slider("Alert cooldown (minutes)", 1, 30, 5)
            retention_days = st.slider("Data retention (days)", 7, 90, 30)
            
            # Thresholds
            st.subheader("Alert Thresholds")
            
            response_time_threshold = st.number_input("Response time threshold (ms)", 100, 5000, 1000)
            error_rate_threshold = st.slider("Error rate threshold (%)", 1, 50, 30)
            availability_threshold = st.slider("Availability threshold (%)", 90, 100, 95)
            
            if st.button("Save Configuration"):
                st.success("Monitoring configuration saved!")
        
        with config_col2:
            st.subheader("🔔 Notification Settings")
            
            # Notification channels
            email_notifications = st.checkbox("Email notifications", value=True)
            slack_notifications = st.checkbox("Slack notifications", value=False)
            webhook_notifications = st.checkbox("Webhook notifications", value=False)
            
            if email_notifications:
                email_address = st.text_input("Email address:", placeholder="admin@company.com")
            
            if slack_notifications:
                slack_webhook = st.text_input("Slack webhook URL:", placeholder="https://hooks.slack.com/...")
            
            # Service-specific settings
            st.subheader("Service-Specific Settings")
            
            selected_service_config = st.selectbox(
                "Configure service:",
                options=list(SERVICES_CONFIG.keys()),
                format_func=lambda x: SERVICES_CONFIG[x]['name']
            )
            
            if selected_service_config:
                st.write(f"**{SERVICES_CONFIG[selected_service_config]['name']} Settings:**")
                
                enable_monitoring = st.checkbox(f"Enable monitoring", value=True, key=f"enable_{selected_service_config}")
                custom_threshold = st.checkbox(f"Custom response time threshold", key=f"custom_{selected_service_config}")
                
                if custom_threshold:
                    service_threshold = st.number_input(
                        f"Custom threshold (ms):", 
                        100, 5000, 1000,
                        key=f"threshold_{selected_service_config}"
                    )
    
    # Auto-refresh controls
    st.markdown("---")
    
    refresh_col1, refresh_col2, refresh_col3 = st.columns(3)
    
    with refresh_col1:
        auto_refresh = st.checkbox("🔄 Auto-refresh dashboard", value=False)
        if auto_refresh:
            refresh_interval = st.selectbox("Refresh interval:", [5, 10, 30, 60], index=1)
    
    with refresh_col2:
        if st.button("🔄 Manual Refresh"):
            st.rerun()
    
    with refresh_col3:
        if st.button("🧹 Clear All Alerts"):
            st.session_state.monitoring_data['alerts'] = []
            st.success("All alerts cleared!")
            st.rerun()
    
    # Status bar
    st.markdown("---")
    last_update = st.session_state.monitoring_data['last_update']
    st.caption(f"Last updated: {last_update.strftime('%Y-%m-%d %H:%M:%S')} | Monitoring {len(SERVICES_CONFIG)} services")
    
    # Auto-refresh implementation
    if auto_refresh:
        time.sleep(refresh_interval)
        st.rerun()

if __name__ == "__main__":
    main()
