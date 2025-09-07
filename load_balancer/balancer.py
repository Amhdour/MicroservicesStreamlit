import streamlit as st
import requests
import time
import json
import random
from datetime import datetime, timedelta
from collections import deque
import threading
from concurrent.futures import ThreadPoolExecutor

# Load balancer state
if 'load_balancer_state' not in st.session_state:
    st.session_state.load_balancer_state = {
        'service_instances': {
            'user-service': [
                {'id': 'user-service-1', 'host': 'localhost', 'port': 5002, 'weight': 1, 'healthy': True},
                {'id': 'user-service-2', 'host': 'localhost', 'port': 5007, 'weight': 1, 'healthy': False},  # Simulated second instance
            ],
            'product-service': [
                {'id': 'product-service-1', 'host': 'localhost', 'port': 5003, 'weight': 1, 'healthy': True},
                {'id': 'product-service-2', 'host': 'localhost', 'port': 5008, 'weight': 2, 'healthy': False},  # Higher weight, simulated
            ],
            'order-service': [
                {'id': 'order-service-1', 'host': 'localhost', 'port': 5004, 'weight': 1, 'healthy': True},
                {'id': 'order-service-2', 'host': 'localhost', 'port': 5009, 'weight': 1, 'healthy': False},  # Simulated
            ]
        },
        'routing_strategy': 'round_robin',
        'request_history': deque(maxlen=1000),
        'instance_stats': {},
        'current_round_robin': {},
        'circuit_breakers': {},
        'health_check_interval': 30,
        'last_health_check': None
    }

# Load balancing strategies
class LoadBalancingStrategies:
    @staticmethod
    def round_robin(service_name, healthy_instances):
        """Round robin load balancing"""
        if not healthy_instances:
            return None
        
        current_index = st.session_state.load_balancer_state['current_round_robin'].get(service_name, 0)
        selected_instance = healthy_instances[current_index % len(healthy_instances)]
        
        # Update round robin counter
        st.session_state.load_balancer_state['current_round_robin'][service_name] = \
            (current_index + 1) % len(healthy_instances)
        
        return selected_instance
    
    @staticmethod
    def weighted_random(service_name, healthy_instances):
        """Weighted random load balancing"""
        if not healthy_instances:
            return None
        
        total_weight = sum(instance['weight'] for instance in healthy_instances)
        if total_weight == 0:
            return random.choice(healthy_instances)
        
        random_weight = random.uniform(0, total_weight)
        current_weight = 0
        
        for instance in healthy_instances:
            current_weight += instance['weight']
            if random_weight <= current_weight:
                return instance
        
        return healthy_instances[-1]  # Fallback
    
    @staticmethod
    def least_connections(service_name, healthy_instances):
        """Least connections load balancing"""
        if not healthy_instances:
            return None
        
        # Get connection counts from stats
        instance_connections = {}
        for instance in healthy_instances:
            instance_id = instance['id']
            stats = st.session_state.load_balancer_state['instance_stats'].get(instance_id, {})
            instance_connections[instance_id] = stats.get('active_connections', 0)
        
        # Find instance with least connections
        min_connections = min(instance_connections.values()) if instance_connections else 0
        candidates = [
            instance for instance in healthy_instances 
            if instance_connections.get(instance['id'], 0) == min_connections
        ]
        
        return random.choice(candidates) if candidates else healthy_instances[0]

def get_healthy_instances(service_name):
    """Get list of healthy instances for a service"""
    instances = st.session_state.load_balancer_state['service_instances'].get(service_name, [])
    return [instance for instance in instances if instance.get('healthy', False)]

def select_instance(service_name):
    """Select an instance using the configured load balancing strategy"""
    healthy_instances = get_healthy_instances(service_name)
    
    if not healthy_instances:
        return None
    
    strategy = st.session_state.load_balancer_state['routing_strategy']
    
    if strategy == 'round_robin':
        return LoadBalancingStrategies.round_robin(service_name, healthy_instances)
    elif strategy == 'weighted_random':
        return LoadBalancingStrategies.weighted_random(service_name, healthy_instances)
    elif strategy == 'least_connections':
        return LoadBalancingStrategies.least_connections(service_name, healthy_instances)
    else:
        return random.choice(healthy_instances)

def simulate_request(service_name, endpoint="/", method="GET"):
    """Simulate a load-balanced request"""
    # Select instance
    selected_instance = select_instance(service_name)
    
    if not selected_instance:
        return {
            'success': False,
            'error': f'No healthy instances available for {service_name}',
            'instance': None,
            'response_time': None,
            'timestamp': datetime.now()
        }
    
    # Simulate request processing
    instance_id = selected_instance['id']
    
    # Update instance stats
    if instance_id not in st.session_state.load_balancer_state['instance_stats']:
        st.session_state.load_balancer_state['instance_stats'][instance_id] = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'active_connections': 0,
            'avg_response_time': 0,
            'last_request': None
        }
    
    stats = st.session_state.load_balancer_state['instance_stats'][instance_id]
    
    # Simulate connection
    stats['active_connections'] += 1
    stats['total_requests'] += 1
    stats['last_request'] = datetime.now()
    
    try:
        # Simulate network latency and processing time
        base_response_time = random.uniform(50, 200)
        
        # Add load-based latency
        load_factor = stats['active_connections'] * 10
        response_time = base_response_time + load_factor
        
        # Simulate occasional failures
        success = random.random() > 0.05  # 95% success rate
        
        if success:
            stats['successful_requests'] += 1
        else:
            stats['failed_requests'] += 1
            response_time *= 2  # Failed requests take longer
        
        # Update average response time
        if stats['total_requests'] > 0:
            stats['avg_response_time'] = (
                (stats['avg_response_time'] * (stats['total_requests'] - 1) + response_time) / 
                stats['total_requests']
            )
        
        # Simulate processing time
        time.sleep(0.1)
        
        result = {
            'success': success,
            'error': None if success else 'Simulated service error',
            'instance': selected_instance,
            'response_time': response_time,
            'timestamp': datetime.now(),
            'method': method,
            'endpoint': endpoint
        }
        
        # Add to request history
        st.session_state.load_balancer_state['request_history'].append(result)
        
        return result
        
    finally:
        # Release connection
        stats['active_connections'] = max(0, stats['active_connections'] - 1)

def check_instance_health():
    """Check health of all service instances"""
    for service_name, instances in st.session_state.load_balancer_state['service_instances'].items():
        for instance in instances:
            try:
                # For real instances, we would make HTTP health checks
                # For simulation, we'll randomly determine health with some persistence
                instance_id = instance['id']
                
                # Simulate health check with some stability (instances don't flip-flop constantly)
                if random.random() > 0.1:  # 90% chance to maintain current state
                    continue
                
                # Simulate the primary instances (port 5002, 5003, 5004) being more stable
                if instance['port'] in [5002, 5003, 5004]:
                    instance['healthy'] = random.random() > 0.05  # 95% uptime
                else:
                    instance['healthy'] = random.random() > 0.3   # 70% uptime for secondary instances
                
                # Update circuit breaker state
                circuit_breaker = st.session_state.load_balancer_state['circuit_breakers'].get(instance_id, {
                    'state': 'closed',
                    'failure_count': 0,
                    'last_failure': None,
                    'next_attempt': None
                })
                
                if not instance['healthy']:
                    circuit_breaker['failure_count'] += 1
                    circuit_breaker['last_failure'] = datetime.now()
                    
                    if circuit_breaker['failure_count'] >= 3:
                        circuit_breaker['state'] = 'open'
                        circuit_breaker['next_attempt'] = datetime.now() + timedelta(seconds=30)
                else:
                    if circuit_breaker['state'] == 'half_open':
                        circuit_breaker['state'] = 'closed'
                        circuit_breaker['failure_count'] = 0
                
                st.session_state.load_balancer_state['circuit_breakers'][instance_id] = circuit_breaker
                
            except Exception as e:
                instance['healthy'] = False
    
    st.session_state.load_balancer_state['last_health_check'] = datetime.now()

def get_load_balancer_stats():
    """Calculate load balancer statistics"""
    history = list(st.session_state.load_balancer_state['request_history'])
    
    if not history:
        return {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'avg_response_time': 0,
            'requests_per_minute': 0
        }
    
    total_requests = len(history)
    successful_requests = len([r for r in history if r['success']])
    failed_requests = total_requests - successful_requests
    
    response_times = [r['response_time'] for r in history if r['response_time']]
    avg_response_time = sum(response_times) / len(response_times) if response_times else 0
    
    # Calculate requests per minute (last 60 seconds)
    one_minute_ago = datetime.now() - timedelta(minutes=1)
    recent_requests = [r for r in history if r['timestamp'] > one_minute_ago]
    requests_per_minute = len(recent_requests)
    
    return {
        'total_requests': total_requests,
        'successful_requests': successful_requests,
        'failed_requests': failed_requests,
        'success_rate': (successful_requests / total_requests) * 100 if total_requests > 0 else 0,
        'avg_response_time': avg_response_time,
        'requests_per_minute': requests_per_minute
    }

def main():
    st.set_page_config(
        page_title="Load Balancer",
        page_icon="⚖️",
        layout="wide"
    )
    
    st.title("⚖️ Microservices Load Balancer")
    st.markdown("Intelligent traffic distribution and fault tolerance")
    st.markdown("---")
    
    # Perform health checks
    health_check_interval = st.session_state.load_balancer_state['health_check_interval']
    last_health_check = st.session_state.load_balancer_state['last_health_check']
    
    if not last_health_check or (datetime.now() - last_health_check).total_seconds() > health_check_interval:
        check_instance_health()
    
    # Get current stats
    stats = get_load_balancer_stats()
    
    # Top metrics
    metric_col1, metric_col2, metric_col3, metric_col4, metric_col5 = st.columns(5)
    
    with metric_col1:
        st.metric("Total Requests", stats['total_requests'])
    
    with metric_col2:
        st.metric("Success Rate", f"{stats['success_rate']:.1f}%")
    
    with metric_col3:
        st.metric("Avg Response Time", f"{stats['avg_response_time']:.0f}ms")
    
    with metric_col4:
        st.metric("Requests/Min", stats['requests_per_minute'])
    
    with metric_col5:
        strategy = st.session_state.load_balancer_state['routing_strategy']
        st.metric("Strategy", strategy.replace('_', ' ').title())
    
    # Main tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🎯 Load Balancing", 
        "🏥 Instance Health", 
        "📊 Traffic Analysis", 
        "🔧 Circuit Breakers",
        "⚙️ Configuration"
    ])
    
    with tab1:
        st.header("Load Balancing Control")
        
        control_col1, control_col2 = st.columns(2)
        
        with control_col1:
            st.subheader("🚀 Test Load Balancing")
            
            # Service selection
            available_services = list(st.session_state.load_balancer_state['service_instances'].keys())
            test_service = st.selectbox("Select service to test:", available_services)
            
            # Request configuration
            test_endpoint = st.text_input("Endpoint:", value="/")
            test_method = st.selectbox("HTTP Method:", ["GET", "POST", "PUT", "DELETE"])
            num_requests = st.slider("Number of requests:", 1, 50, 5)
            
            if st.button("🎯 Send Load Balanced Requests"):
                with st.spinner(f"Sending {num_requests} requests to {test_service}..."):
                    results = []
                    
                    for i in range(num_requests):
                        result = simulate_request(test_service, test_endpoint, test_method)
                        results.append(result)
                        
                        # Small delay between requests
                        time.sleep(0.1)
                    
                    # Display results summary
                    successful = len([r for r in results if r['success']])
                    failed = len(results) - successful
                    
                    result_col1, result_col2, result_col3 = st.columns(3)
                    
                    with result_col1:
                        st.metric("Successful", successful)
                    
                    with result_col2:
                        st.metric("Failed", failed)
                    
                    with result_col3:
                        avg_time = sum(r['response_time'] for r in results if r['response_time']) / len(results)
                        st.metric("Avg Response", f"{avg_time:.0f}ms")
                    
                    # Instance distribution
                    st.subheader("Request Distribution")
                    instance_counts = {}
                    for result in results:
                        if result['instance']:
                            instance_id = result['instance']['id']
                            instance_counts[instance_id] = instance_counts.get(instance_id, 0) + 1
                    
                    if instance_counts:
                        st.bar_chart(instance_counts)
                    
                st.success("Load balancing test completed!")
                st.rerun()
        
        with control_col2:
            st.subheader("⚖️ Load Balancing Strategy")
            
            # Strategy selection
            current_strategy = st.session_state.load_balancer_state['routing_strategy']
            
            new_strategy = st.radio(
                "Select load balancing strategy:",
                options=['round_robin', 'weighted_random', 'least_connections'],
                format_func=lambda x: {
                    'round_robin': 'Round Robin - Equal distribution',
                    'weighted_random': 'Weighted Random - Based on instance weight',
                    'least_connections': 'Least Connections - Route to least busy'
                }.get(x, x),
                index=['round_robin', 'weighted_random', 'least_connections'].index(current_strategy)
            )
            
            if new_strategy != current_strategy:
                st.session_state.load_balancer_state['routing_strategy'] = new_strategy
                st.success(f"Strategy changed to {new_strategy.replace('_', ' ').title()}")
                st.rerun()
            
            # Strategy explanation
            strategy_info = {
                'round_robin': "Requests are distributed evenly across healthy instances in sequence.",
                'weighted_random': "Instances are selected randomly based on their assigned weights.",
                'least_connections': "Requests go to the instance with the fewest active connections."
            }
            
            st.info(strategy_info.get(new_strategy, ""))
            
            # Quick load test
            st.subheader("🔥 Quick Load Test")
            
            if st.button("Generate Traffic Burst"):
                with st.spinner("Generating traffic..."):
                    # Generate traffic across all services
                    for service in available_services:
                        for _ in range(10):
                            simulate_request(service)
                
                st.success("Traffic burst completed!")
                st.rerun()
    
    with tab2:
        st.header("Service Instance Health")
        
        # Health overview
        for service_name, instances in st.session_state.load_balancer_state['service_instances'].items():
            st.subheader(f"🏢 {service_name.replace('-', ' ').title()}")
            
            # Instance status grid
            instance_cols = st.columns(min(len(instances), 3))
            
            for idx, instance in enumerate(instances):
                col_idx = idx % 3
                
                with instance_cols[col_idx]:
                    # Health status
                    health_icon = "🟢" if instance['healthy'] else "🔴"
                    st.markdown(f"**{health_icon} {instance['id']}**")
                    
                    # Instance details
                    st.write(f"Host: {instance['host']}")
                    st.write(f"Port: {instance['port']}")
                    st.write(f"Weight: {instance['weight']}")
                    st.write(f"Status: {'Healthy' if instance['healthy'] else 'Unhealthy'}")
                    
                    # Instance statistics
                    instance_stats = st.session_state.load_balancer_state['instance_stats'].get(instance['id'], {})
                    
                    if instance_stats:
                        st.write(f"Requests: {instance_stats.get('total_requests', 0)}")
                        st.write(f"Active Connections: {instance_stats.get('active_connections', 0)}")
                        
                        avg_time = instance_stats.get('avg_response_time', 0)
                        st.write(f"Avg Response: {avg_time:.0f}ms")
                    
                    # Manual health toggle (for testing)
                    health_key = f"health_{instance['id']}"
                    if st.button(f"Toggle Health", key=health_key):
                        instance['healthy'] = not instance['healthy']
                        st.rerun()
            
            st.markdown("---")
        
        # Health check controls
        st.subheader("🔍 Health Check Controls")
        
        health_col1, health_col2, health_col3 = st.columns(3)
        
        with health_col1:
            if st.button("🔄 Manual Health Check"):
                check_instance_health()
                st.success("Health check completed!")
                st.rerun()
        
        with health_col2:
            new_interval = st.selectbox(
                "Health check interval (seconds):",
                options=[10, 30, 60, 120],
                index=1
            )
            st.session_state.load_balancer_state['health_check_interval'] = new_interval
        
        with health_col3:
            last_check = st.session_state.load_balancer_state['last_health_check']
            if last_check:
                st.write(f"Last check: {last_check.strftime('%H:%M:%S')}")
            else:
                st.write("No health checks performed yet")
    
    with tab3:
        st.header("Traffic Analysis")
        
        # Request history analysis
        history = list(st.session_state.load_balancer_state['request_history'])
        
        if history:
            analysis_col1, analysis_col2 = st.columns(2)
            
            with analysis_col1:
                st.subheader("📈 Request Volume Over Time")
                
                # Group requests by minute
                request_timeline = {}
                for request in history[-100:]:  # Last 100 requests
                    minute_key = request['timestamp'].strftime('%H:%M')
                    request_timeline[minute_key] = request_timeline.get(minute_key, 0) + 1
                
                if request_timeline:
                    st.line_chart(request_timeline)
                
                # Response time distribution
                st.subheader("⏱️ Response Time Distribution")
                
                response_times = [r['response_time'] for r in history if r['response_time']]
                if response_times:
                    # Create buckets
                    time_buckets = {
                        '0-100ms': len([t for t in response_times if t <= 100]),
                        '101-200ms': len([t for t in response_times if 100 < t <= 200]),
                        '201-500ms': len([t for t in response_times if 200 < t <= 500]),
                        '500ms+': len([t for t in response_times if t > 500])
                    }
                    
                    st.bar_chart(time_buckets)
            
            with analysis_col2:
                st.subheader("🎯 Load Distribution")
                
                # Requests per instance
                instance_requests = {}
                for request in history:
                    if request['instance']:
                        instance_id = request['instance']['id']
                        instance_requests[instance_id] = instance_requests.get(instance_id, 0) + 1
                
                if instance_requests:
                    st.bar_chart(instance_requests)
                
                # Success/failure breakdown
                st.subheader("✅ Success vs Failure Rate")
                
                success_data = {
                    'Successful': len([r for r in history if r['success']]),
                    'Failed': len([r for r in history if not r['success']])
                }
                
                st.bar_chart(success_data)
            
            # Recent requests table
            st.subheader("📋 Recent Requests")
            
            recent_requests = []
            for request in sorted(history, key=lambda x: x['timestamp'], reverse=True)[:20]:
                recent_requests.append({
                    'Time': request['timestamp'].strftime('%H:%M:%S'),
                    'Instance': request['instance']['id'] if request['instance'] else 'None',
                    'Method': request.get('method', 'GET'),
                    'Endpoint': request.get('endpoint', '/'),
                    'Success': '✅' if request['success'] else '❌',
                    'Response Time': f"{request['response_time']:.0f}ms" if request['response_time'] else 'N/A',
                    'Error': request.get('error', '') or 'None'
                })
            
            st.dataframe(recent_requests, use_container_width=True)
        
        else:
            st.info("No request history available. Send some requests to see traffic analysis.")
    
    with tab4:
        st.header("Circuit Breakers")
        
        circuit_breakers = st.session_state.load_balancer_state['circuit_breakers']
        
        if circuit_breakers:
            st.subheader("🔌 Circuit Breaker Status")
            
            for instance_id, cb_state in circuit_breakers.items():
                state_icons = {
                    'closed': '🟢',
                    'open': '🔴', 
                    'half_open': '🟡'
                }
                
                icon = state_icons.get(cb_state['state'], '⚪')
                
                cb_col1, cb_col2, cb_col3 = st.columns(3)
                
                with cb_col1:
                    st.markdown(f"**{icon} {instance_id}**")
                    st.write(f"State: {cb_state['state'].replace('_', ' ').title()}")
                
                with cb_col2:
                    st.write(f"Failure Count: {cb_state['failure_count']}")
                    if cb_state['last_failure']:
                        st.write(f"Last Failure: {cb_state['last_failure'].strftime('%H:%M:%S')}")
                
                with cb_col3:
                    if cb_state['state'] == 'open' and cb_state['next_attempt']:
                        next_attempt = cb_state['next_attempt']
                        if datetime.now() > next_attempt:
                            if st.button(f"Try {instance_id}", key=f"try_{instance_id}"):
                                cb_state['state'] = 'half_open'
                                st.success(f"Circuit breaker for {instance_id} moved to half-open state")
                                st.rerun()
                        else:
                            time_remaining = (next_attempt - datetime.now()).total_seconds()
                            st.write(f"Next attempt in: {time_remaining:.0f}s")
                    
                    elif cb_state['state'] == 'open':
                        if st.button(f"Reset {instance_id}", key=f"reset_{instance_id}"):
                            cb_state['state'] = 'closed'
                            cb_state['failure_count'] = 0
                            st.success(f"Circuit breaker for {instance_id} reset")
                            st.rerun()
                
                st.markdown("---")
        else:
            st.info("No circuit breaker data available")
        
        # Circuit breaker configuration
        st.subheader("⚙️ Circuit Breaker Configuration")
        
        cb_config_col1, cb_config_col2 = st.columns(2)
        
        with cb_config_col1:
            failure_threshold = st.slider("Failure threshold:", 1, 10, 3)
            timeout_duration = st.slider("Timeout duration (seconds):", 10, 300, 30)
        
        with cb_config_col2:
            st.write("**Circuit Breaker States:**")
            st.write("🟢 **Closed** - Normal operation")
            st.write("🔴 **Open** - Failing, requests blocked")
            st.write("🟡 **Half-Open** - Testing recovery")
            
            if st.button("Reset All Circuit Breakers"):
                for cb_state in circuit_breakers.values():
                    cb_state['state'] = 'closed'
                    cb_state['failure_count'] = 0
                st.success("All circuit breakers reset!")
                st.rerun()
    
    with tab5:
        st.header("Load Balancer Configuration")
        
        config_col1, config_col2 = st.columns(2)
        
        with config_col1:
            st.subheader("🏗️ Service Instance Management")
            
            # Add new instance
            with st.expander("➕ Add Service Instance"):
                new_service = st.selectbox(
                    "Service:",
                    options=list(st.session_state.load_balancer_state['service_instances'].keys())
                )
                
                new_host = st.text_input("Host:", value="localhost")
                new_port = st.number_input("Port:", min_value=1000, max_value=65535, value=8000)
                new_weight = st.slider("Weight:", 1, 10, 1)
                
                if st.button("Add Instance"):
                    new_instance = {
                        'id': f"{new_service}-{len(st.session_state.load_balancer_state['service_instances'][new_service]) + 1}",
                        'host': new_host,
                        'port': new_port,
                        'weight': new_weight,
                        'healthy': False  # Start as unhealthy until health check
                    }
                    
                    st.session_state.load_balancer_state['service_instances'][new_service].append(new_instance)
                    st.success(f"Instance added: {new_instance['id']}")
                    st.rerun()
            
            # Remove instance
            with st.expander("➖ Remove Service Instance"):
                all_instances = []
                for service_name, instances in st.session_state.load_balancer_state['service_instances'].items():
                    for instance in instances:
                        all_instances.append((service_name, instance))
                
                if all_instances:
                    instance_to_remove = st.selectbox(
                        "Select instance to remove:",
                        options=range(len(all_instances)),
                        format_func=lambda x: f"{all_instances[x][1]['id']} ({all_instances[x][0]})"
                    )
                    
                    if st.button("Remove Instance"):
                        service_name, instance = all_instances[instance_to_remove]
                        st.session_state.load_balancer_state['service_instances'][service_name].remove(instance)
                        st.success(f"Instance removed: {instance['id']}")
                        st.rerun()
        
        with config_col2:
            st.subheader("⚙️ Advanced Settings")
            
            # Sticky sessions (simulated)
            sticky_sessions = st.checkbox("Enable Sticky Sessions", value=False)
            
            # Request timeout
            request_timeout = st.slider("Request Timeout (seconds):", 1, 30, 5)
            
            # Max retries
            max_retries = st.slider("Max Retries per Request:", 0, 5, 2)
            
            # Load balancing algorithm weights
            st.subheader("Algorithm Weights")
            
            for service_name, instances in st.session_state.load_balancer_state['service_instances'].items():
                st.write(f"**{service_name.replace('-', ' ').title()}:**")
                
                for instance in instances:
                    new_weight = st.slider(
                        f"{instance['id']} weight:",
                        min_value=0,
                        max_value=10,
                        value=instance['weight'],
                        key=f"weight_{instance['id']}"
                    )
                    instance['weight'] = new_weight
            
            if st.button("Save Configuration"):
                st.success("Load balancer configuration saved!")
        
        # Statistics reset
        st.subheader("🧹 Maintenance")
        
        maintenance_col1, maintenance_col2 = st.columns(2)
        
        with maintenance_col1:
            if st.button("Clear Request History"):
                st.session_state.load_balancer_state['request_history'].clear()
                st.success("Request history cleared!")
                st.rerun()
        
        with maintenance_col2:
            if st.button("Reset All Statistics"):
                st.session_state.load_balancer_state['instance_stats'] = {}
                st.session_state.load_balancer_state['request_history'].clear()
                st.success("All statistics reset!")
                st.rerun()
    
    # Auto-refresh option
    st.markdown("---")
    
    if st.checkbox("🔄 Auto-refresh (30 seconds)", value=False):
        time.sleep(30)
        st.rerun()

if __name__ == "__main__":
    main()
