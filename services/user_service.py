import streamlit as st
import json
import time
import requests
from datetime import datetime
import uuid
import hashlib

# User database simulation
if 'users' not in st.session_state:
    st.session_state.users = {
        'user1': {'id': 'user1', 'username': 'john_doe', 'email': 'john@example.com', 'created_at': '2024-01-01'},
        'user2': {'id': 'user2', 'username': 'jane_smith', 'email': 'jane@example.com', 'created_at': '2024-01-02'},
        'user3': {'id': 'user3', 'username': 'bob_wilson', 'email': 'bob@example.com', 'created_at': '2024-01-03'}
    }

if 'service_stats' not in st.session_state:
    st.session_state.service_stats = {
        'requests_count': 0,
        'last_request': None,
        'uptime_start': datetime.now(),
        'errors': 0
    }

def simulate_api_call(endpoint, method="GET", data=None, simulate_error=False):
    """Simulate API call processing with potential errors"""
    st.session_state.service_stats['requests_count'] += 1
    st.session_state.service_stats['last_request'] = datetime.now()
    
    if simulate_error:
        st.session_state.service_stats['errors'] += 1
        raise Exception(f"Simulated error in {method} {endpoint}")
    
    # Simulate processing time
    time.sleep(0.1)
    
    return True

def get_user_by_id(user_id):
    """Get user by ID with error handling"""
    try:
        simulate_api_call(f"/users/{user_id}")
        return st.session_state.users.get(user_id)
    except Exception as e:
        st.error(f"Error fetching user {user_id}: {str(e)}")
        return None

def create_user(username, email):
    """Create a new user"""
    try:
        user_id = str(uuid.uuid4())[:8]
        user_data = {
            'id': user_id,
            'username': username,
            'email': email,
            'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        simulate_api_call("/users", method="POST", data=user_data)
        st.session_state.users[user_id] = user_data
        return user_data
    except Exception as e:
        st.error(f"Error creating user: {str(e)}")
        return None

def update_user(user_id, username=None, email=None):
    """Update user information"""
    try:
        if user_id not in st.session_state.users:
            return None
        
        user = st.session_state.users[user_id]
        if username:
            user['username'] = username
        if email:
            user['email'] = email
        user['updated_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        simulate_api_call(f"/users/{user_id}", method="PUT", data=user)
        return user
    except Exception as e:
        st.error(f"Error updating user {user_id}: {str(e)}")
        return None

def delete_user(user_id):
    """Delete a user"""
    try:
        if user_id in st.session_state.users:
            simulate_api_call(f"/users/{user_id}", method="DELETE")
            del st.session_state.users[user_id]
            return True
        return False
    except Exception as e:
        st.error(f"Error deleting user {user_id}: {str(e)}")
        return False

def main():
    st.set_page_config(
        page_title="User Service",
        page_icon="👥",
        layout="wide"
    )
    
    st.title("👥 User Service")
    st.markdown("Microservice for user management and authentication")
    st.markdown("---")
    
    # Service health indicator
    uptime = datetime.now() - st.session_state.service_stats['uptime_start']
    
    # Top metrics
    metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
    
    with metric_col1:
        st.metric("Total Users", len(st.session_state.users))
    
    with metric_col2:
        st.metric("API Requests", st.session_state.service_stats['requests_count'])
    
    with metric_col3:
        st.metric("Errors", st.session_state.service_stats['errors'])
    
    with metric_col4:
        st.metric("Uptime", f"{uptime.seconds // 3600}h {(uptime.seconds // 60) % 60}m")
    
    # Main content
    tab1, tab2, tab3, tab4 = st.tabs(["👥 User Management", "🔍 User Lookup", "📊 Service Stats", "🛠️ API Testing"])
    
    with tab1:
        st.header("User Management")
        
        # User list
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.subheader("Current Users")
            
            if st.session_state.users:
                user_data = []
                for user_id, user in st.session_state.users.items():
                    user_data.append({
                        'ID': user['id'],
                        'Username': user['username'],
                        'Email': user['email'],
                        'Created': user['created_at']
                    })
                
                st.dataframe(user_data, use_container_width=True)
            else:
                st.info("No users found")
        
        with col2:
            st.subheader("Add New User")
            
            with st.form("create_user"):
                new_username = st.text_input("Username")
                new_email = st.text_input("Email")
                
                if st.form_submit_button("Create User"):
                    if new_username and new_email:
                        user = create_user(new_username, new_email)
                        if user:
                            st.success(f"User created: {user['id']}")
                            st.rerun()
                    else:
                        st.error("Please fill in all fields")
            
            st.markdown("---")
            st.subheader("Update User")
            
            if st.session_state.users:
                selected_user = st.selectbox(
                    "Select user to update:",
                    options=list(st.session_state.users.keys()),
                    format_func=lambda x: f"{st.session_state.users[x]['username']} ({x})"
                )
                
                if selected_user:
                    current_user = st.session_state.users[selected_user]
                    
                    with st.form("update_user"):
                        update_username = st.text_input("New Username", value=current_user['username'])
                        update_email = st.text_input("New Email", value=current_user['email'])
                        
                        if st.form_submit_button("Update User"):
                            user = update_user(selected_user, update_username, update_email)
                            if user:
                                st.success("User updated successfully!")
                                st.rerun()
                    
                    if st.button("Delete User", type="secondary"):
                        if delete_user(selected_user):
                            st.success("User deleted successfully!")
                            st.rerun()
    
    with tab2:
        st.header("User Lookup")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Single User Lookup")
            
            lookup_id = st.text_input("Enter User ID:")
            simulate_error_lookup = st.checkbox("Simulate error", key="lookup_error")
            
            if st.button("Lookup User"):
                if lookup_id:
                    try:
                        simulate_api_call(f"/users/{lookup_id}", simulate_error=simulate_error_lookup)
                        user = st.session_state.users.get(lookup_id)
                        if user:
                            st.json(user)
                        else:
                            st.warning("User not found")
                    except Exception as e:
                        st.error(f"Lookup failed: {str(e)}")
                else:
                    st.error("Please enter a User ID")
        
        with col2:
            st.subheader("Batch User Lookup")
            
            user_ids = st.text_area("Enter User IDs (one per line):")
            
            if st.button("Batch Lookup"):
                if user_ids:
                    ids = [uid.strip() for uid in user_ids.split('\n') if uid.strip()]
                    results = {}
                    
                    for uid in ids:
                        user = get_user_by_id(uid)
                        results[uid] = user if user else "Not found"
                    
                    st.json(results)
                else:
                    st.error("Please enter at least one User ID")
    
    with tab3:
        st.header("Service Statistics")
        
        # Detailed stats
        stats_col1, stats_col2 = st.columns(2)
        
        with stats_col1:
            st.subheader("Request Statistics")
            
            stats_data = {
                'Total Requests': st.session_state.service_stats['requests_count'],
                'Error Count': st.session_state.service_stats['errors'],
                'Success Rate': f"{((st.session_state.service_stats['requests_count'] - st.session_state.service_stats['errors']) / max(st.session_state.service_stats['requests_count'], 1) * 100):.1f}%",
                'Last Request': st.session_state.service_stats['last_request'].strftime('%Y-%m-%d %H:%M:%S') if st.session_state.service_stats['last_request'] else 'None'
            }
            
            for key, value in stats_data.items():
                st.metric(key, value)
        
        with stats_col2:
            st.subheader("Service Health")
            
            health_status = "🟢 Healthy" if st.session_state.service_stats['errors'] / max(st.session_state.service_stats['requests_count'], 1) < 0.1 else "🟡 Degraded"
            
            st.markdown(f"**Status:** {health_status}")
            st.markdown(f"**Uptime:** {uptime}")
            st.markdown(f"**Memory Usage:** Simulated - 45MB")
            st.markdown(f"**CPU Usage:** Simulated - 12%")
            
            # Reset stats button
            if st.button("Reset Statistics"):
                st.session_state.service_stats = {
                    'requests_count': 0,
                    'last_request': None,
                    'uptime_start': datetime.now(),
                    'errors': 0
                }
                st.success("Statistics reset!")
                st.rerun()
    
    with tab4:
        st.header("API Testing")
        
        st.subheader("Simulate API Endpoints")
        
        # Test different endpoints
        test_col1, test_col2 = st.columns(2)
        
        with test_col1:
            st.markdown("**Available Endpoints:**")
            endpoints = [
                "GET /users - List all users",
                "GET /users/{id} - Get user by ID",
                "POST /users - Create new user",
                "PUT /users/{id} - Update user",
                "DELETE /users/{id} - Delete user",
                "GET /health - Health check"
            ]
            
            for endpoint in endpoints:
                st.code(endpoint)
        
        with test_col2:
            st.markdown("**Test Endpoint:**")
            
            test_endpoint = st.selectbox(
                "Select endpoint to test:",
                ["GET /users", "GET /users/{id}", "POST /users", "GET /health"]
            )
            
            simulate_error_test = st.checkbox("Simulate error", key="test_error")
            
            if st.button("Test Endpoint"):
                try:
                    if test_endpoint == "GET /users":
                        simulate_api_call("/users", simulate_error=simulate_error_test)
                        st.json(list(st.session_state.users.values()))
                    elif test_endpoint == "GET /users/{id}":
                        simulate_api_call("/users/user1", simulate_error=simulate_error_test)
                        st.json(st.session_state.users.get('user1', {}))
                    elif test_endpoint == "POST /users":
                        simulate_api_call("/users", method="POST", simulate_error=simulate_error_test)
                        st.json({"message": "User creation endpoint tested successfully"})
                    elif test_endpoint == "GET /health":
                        simulate_api_call("/health", simulate_error=simulate_error_test)
                        st.json({
                            "status": "healthy",
                            "timestamp": datetime.now().isoformat(),
                            "version": "1.0.0"
                        })
                    
                    st.success("API call successful!")
                    
                except Exception as e:
                    st.error(f"API call failed: {str(e)}")
    
    # Service communication test
    st.markdown("---")
    st.header("🔗 Inter-Service Communication")
    
    comm_col1, comm_col2 = st.columns(2)
    
    with comm_col1:
        st.subheader("Communicate with Other Services")
        
        target_service = st.selectbox(
            "Target Service:",
            ["product-service", "order-service", "monitoring-dashboard"]
        )
        
        if st.button("Test Communication"):
            # Simulate inter-service call
            try:
                service_ports = {
                    "product-service": 5003,
                    "order-service": 5004,
                    "monitoring-dashboard": 5005
                }
                
                port = service_ports.get(target_service)
                if port:
                    # This would normally make an HTTP request
                    st.info(f"Would communicate with {target_service} on port {port}")
                    simulate_api_call(f"/communicate/{target_service}")
                    st.success(f"Successfully communicated with {target_service}")
                else:
                    st.error("Unknown service")
                    
            except Exception as e:
                st.error(f"Communication failed: {str(e)}")
    
    with comm_col2:
        st.subheader("Service Dependencies")
        
        dependencies = [
            "✅ Service Registry (5001) - Required",
            "🔄 Product Service (5003) - Optional",
            "🔄 Order Service (5004) - Optional",
            "📊 Monitoring (5005) - Optional"
        ]
        
        for dep in dependencies:
            st.markdown(dep)
    
    # Auto-refresh toggle
    if st.checkbox("🔄 Auto-refresh (10 seconds)", value=False):
        time.sleep(10)
        st.rerun()

if __name__ == "__main__":
    main()
