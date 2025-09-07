import streamlit as st
import json
import time
import requests
from datetime import datetime, timedelta
import uuid
import random

# Order database simulation
if 'orders' not in st.session_state:
    st.session_state.orders = {
        'order1': {
            'id': 'order1',
            'user_id': 'user1',
            'items': [{'product_id': 'prod1', 'quantity': 1, 'price': 999.99}],
            'total': 999.99,
            'status': 'completed',
            'created_at': '2024-01-01 10:30:00'
        },
        'order2': {
            'id': 'order2',
            'user_id': 'user2',
            'items': [{'product_id': 'prod2', 'quantity': 2, 'price': 699.99}],
            'total': 1399.98,
            'status': 'processing',
            'created_at': '2024-01-02 14:15:00'
        }
    }

if 'service_stats' not in st.session_state:
    st.session_state.service_stats = {
        'requests_count': 0,
        'last_request': None,
        'uptime_start': datetime.now(),
        'errors': 0,
        'orders_processed': 0,
        'total_revenue': 0.0
    }

# Order status workflow
ORDER_STATUSES = ['pending', 'processing', 'shipped', 'delivered', 'cancelled']

def simulate_api_call(endpoint, method="GET", data=None, simulate_error=False):
    """Simulate API call processing with potential errors"""
    st.session_state.service_stats['requests_count'] += 1
    st.session_state.service_stats['last_request'] = datetime.now()
    
    if simulate_error:
        st.session_state.service_stats['errors'] += 1
        raise Exception(f"Simulated error in {method} {endpoint}")
    
    # Simulate processing time
    time.sleep(0.2)  # Orders take a bit longer to process
    return True

def call_external_service(service_name, endpoint, data=None):
    """Simulate calling external microservices"""
    try:
        # Simulate service communication
        simulate_api_call(f"/external/{service_name}{endpoint}")
        
        # Mock responses from other services
        if service_name == "user-service" and "/users/" in endpoint:
            return {
                'id': 'user1',
                'username': 'john_doe',
                'email': 'john@example.com',
                'status': 'active'
            }
        elif service_name == "product-service" and "/products/" in endpoint:
            return {
                'id': 'prod1',
                'name': 'Laptop',
                'price': 999.99,
                'inventory': 50
            }
        elif service_name == "product-service" and "/availability" in endpoint:
            return {'available': True, 'inventory': 50}
        
        return {'status': 'success'}
    
    except Exception as e:
        st.error(f"Failed to communicate with {service_name}: {str(e)}")
        return None

def create_order(user_id, items):
    """Create a new order with external service validation"""
    try:
        order_id = str(uuid.uuid4())[:8]
        
        # Validate user exists
        user_response = call_external_service("user-service", f"/users/{user_id}")
        if not user_response:
            raise Exception("User validation failed")
        
        # Validate products and check inventory
        validated_items = []
        total_amount = 0.0
        
        for item in items:
            product_response = call_external_service("product-service", f"/products/{item['product_id']}")
            if not product_response:
                raise Exception(f"Product {item['product_id']} not found")
            
            # Check availability
            availability_response = call_external_service(
                "product-service", 
                f"/products/{item['product_id']}/availability?quantity={item['quantity']}"
            )
            if not availability_response or not availability_response.get('available'):
                raise Exception(f"Product {item['product_id']} not available in required quantity")
            
            validated_item = {
                'product_id': item['product_id'],
                'quantity': item['quantity'],
                'price': product_response['price'],
                'subtotal': product_response['price'] * item['quantity']
            }
            validated_items.append(validated_item)
            total_amount += validated_item['subtotal']
        
        # Create order
        order_data = {
            'id': order_id,
            'user_id': user_id,
            'items': validated_items,
            'total': total_amount,
            'status': 'pending',
            'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        simulate_api_call("/orders", method="POST", data=order_data)
        st.session_state.orders[order_id] = order_data
        st.session_state.service_stats['orders_processed'] += 1
        st.session_state.service_stats['total_revenue'] += total_amount
        
        return order_data
        
    except Exception as e:
        st.error(f"Error creating order: {str(e)}")
        return None

def update_order_status(order_id, new_status):
    """Update order status"""
    try:
        if order_id not in st.session_state.orders:
            return None
        
        order = st.session_state.orders[order_id]
        old_status = order['status']
        order['status'] = new_status
        order['updated_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        simulate_api_call(f"/orders/{order_id}/status", method="PUT", data={'status': new_status})
        
        # Simulate inventory updates for completed orders
        if new_status == 'completed' and old_status != 'completed':
            for item in order['items']:
                call_external_service(
                    "product-service", 
                    f"/products/{item['product_id']}/inventory",
                    {'quantity_change': -item['quantity']}
                )
        
        return order
        
    except Exception as e:
        st.error(f"Error updating order status: {str(e)}")
        return None

def get_order_analytics():
    """Calculate order analytics"""
    try:
        simulate_api_call("/orders/analytics")
        
        total_orders = len(st.session_state.orders)
        total_revenue = sum(order['total'] for order in st.session_state.orders.values())
        
        status_counts = {}
        for order in st.session_state.orders.values():
            status = order['status']
            status_counts[status] = status_counts.get(status, 0) + 1
        
        # Calculate trends (simulated)
        recent_orders = len([o for o in st.session_state.orders.values() 
                           if datetime.strptime(o['created_at'], '%Y-%m-%d %H:%M:%S') > datetime.now() - timedelta(days=7)])
        
        return {
            'total_orders': total_orders,
            'total_revenue': total_revenue,
            'status_distribution': status_counts,
            'recent_orders': recent_orders,
            'avg_order_value': total_revenue / max(total_orders, 1)
        }
        
    except Exception as e:
        st.error(f"Error calculating analytics: {str(e)}")
        return {}

def main():
    st.set_page_config(
        page_title="Order Service",
        page_icon="🛒",
        layout="wide"
    )
    
    st.title("🛒 Order Service")
    st.markdown("Microservice for order processing and management")
    st.markdown("---")
    
    # Service health indicator
    uptime = datetime.now() - st.session_state.service_stats['uptime_start']
    
    # Top metrics
    metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
    
    with metric_col1:
        st.metric("Total Orders", len(st.session_state.orders))
    
    with metric_col2:
        st.metric("Orders Processed", st.session_state.service_stats['orders_processed'])
    
    with metric_col3:
        st.metric("Total Revenue", f"${st.session_state.service_stats['total_revenue']:.2f}")
    
    with metric_col4:
        st.metric("API Requests", st.session_state.service_stats['requests_count'])
    
    # Main content
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "🛒 Order Management", 
        "📋 Create Order", 
        "📊 Order Analytics", 
        "🔄 Status Workflow", 
        "🔗 Service Integration",
        "🛠️ API Testing"
    ])
    
    with tab1:
        st.header("Order Management")
        
        if st.session_state.orders:
            st.subheader("Current Orders")
            
            # Orders table
            order_data = []
            for order_id, order in st.session_state.orders.items():
                status_emoji = {
                    'pending': '🟡',
                    'processing': '🔵', 
                    'shipped': '🟠',
                    'delivered': '🟢',
                    'cancelled': '🔴'
                }.get(order['status'], '⚪')
                
                order_data.append({
                    'Order ID': order['id'],
                    'User ID': order['user_id'],
                    'Items': len(order['items']),
                    'Total': f"${order['total']:.2f}",
                    'Status': f"{status_emoji} {order['status'].title()}",
                    'Created': order['created_at']
                })
            
            st.dataframe(order_data, use_container_width=True)
            
            # Order details viewer
            st.subheader("Order Details")
            
            selected_order = st.selectbox(
                "Select order to view details:",
                options=list(st.session_state.orders.keys()),
                format_func=lambda x: f"Order {x} - ${st.session_state.orders[x]['total']:.2f}"
            )
            
            if selected_order:
                order = st.session_state.orders[selected_order]
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.json({
                        'Order ID': order['id'],
                        'User ID': order['user_id'],
                        'Status': order['status'],
                        'Total': order['total'],
                        'Created': order['created_at']
                    })
                
                with col2:
                    st.subheader("Order Items")
                    for item in order['items']:
                        st.write(f"• Product: {item['product_id']}")
                        st.write(f"  Quantity: {item['quantity']}")
                        st.write(f"  Price: ${item['price']:.2f}")
                        if 'subtotal' in item:
                            st.write(f"  Subtotal: ${item['subtotal']:.2f}")
                        st.write("---")
        
        else:
            st.info("No orders found")
    
    with tab2:
        st.header("Create New Order")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Order Information")
            
            with st.form("create_order"):
                user_id = st.text_input("User ID", placeholder="user1")
                
                st.subheader("Order Items")
                
                # Simple item builder
                num_items = st.number_input("Number of items", min_value=1, max_value=10, value=1)
                
                items = []
                for i in range(num_items):
                    st.write(f"**Item {i+1}:**")
                    product_id = st.text_input(f"Product ID", key=f"prod_{i}", placeholder="prod1")
                    quantity = st.number_input(f"Quantity", key=f"qty_{i}", min_value=1, value=1)
                    
                    if product_id:
                        items.append({
                            'product_id': product_id,
                            'quantity': quantity
                        })
                
                simulate_order_error = st.checkbox("Simulate order processing error")
                
                if st.form_submit_button("Create Order"):
                    if user_id and items:
                        try:
                            if simulate_order_error:
                                simulate_api_call("/orders", simulate_error=True)
                            
                            order = create_order(user_id, items)
                            if order:
                                st.success(f"Order created successfully! Order ID: {order['id']}")
                                st.json(order)
                                st.rerun()
                        except Exception as e:
                            st.error(f"Failed to create order: {str(e)}")
                    else:
                        st.error("Please fill in all required fields")
        
        with col2:
            st.subheader("Quick Order Templates")
            
            templates = {
                "Single Laptop": [{"product_id": "prod1", "quantity": 1}],
                "Phone Bundle": [{"product_id": "prod2", "quantity": 1}, {"product_id": "prod4", "quantity": 1}],
                "Bulk Books": [{"product_id": "prod3", "quantity": 5}]
            }
            
            for template_name, template_items in templates.items():
                if st.button(f"Use {template_name} Template"):
                    # Auto-create order with template
                    order = create_order("user1", template_items)
                    if order:
                        st.success(f"Template order created: {order['id']}")
                        st.rerun()
            
            st.markdown("---")
            st.subheader("Order Validation")
            
            st.info("""
            **Order Creation Process:**
            1. ✅ Validate user exists (User Service)
            2. ✅ Validate products exist (Product Service)  
            3. ✅ Check inventory availability (Product Service)
            4. ✅ Calculate totals and create order
            5. ✅ Update service statistics
            """)
    
    with tab3:
        st.header("Order Analytics")
        
        analytics = get_order_analytics()
        
        if analytics:
            # Key metrics
            anal_col1, anal_col2, anal_col3, anal_col4 = st.columns(4)
            
            with anal_col1:
                st.metric("Total Orders", analytics['total_orders'])
            
            with anal_col2:
                st.metric("Total Revenue", f"${analytics['total_revenue']:.2f}")
            
            with anal_col3:
                st.metric("Avg Order Value", f"${analytics['avg_order_value']:.2f}")
            
            with anal_col4:
                st.metric("Recent Orders (7d)", analytics['recent_orders'])
            
            # Charts
            chart_col1, chart_col2 = st.columns(2)
            
            with chart_col1:
                st.subheader("Order Status Distribution")
                if analytics['status_distribution']:
                    st.bar_chart(analytics['status_distribution'])
            
            with chart_col2:
                st.subheader("Revenue Analysis")
                
                # Simulate daily revenue (for demo)
                daily_revenue = {}
                for order in st.session_state.orders.values():
                    date = order['created_at'][:10]  # Extract date
                    daily_revenue[date] = daily_revenue.get(date, 0) + order['total']
                
                if daily_revenue:
                    st.bar_chart(daily_revenue)
        
        else:
            st.error("Failed to load analytics data")
    
    with tab4:
        st.header("Order Status Workflow")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Update Order Status")
            
            if st.session_state.orders:
                status_order = st.selectbox(
                    "Select order:",
                    options=list(st.session_state.orders.keys()),
                    format_func=lambda x: f"{x} - {st.session_state.orders[x]['status'].title()}",
                    key="status_update_order"
                )
                
                if status_order:
                    current_status = st.session_state.orders[status_order]['status']
                    st.info(f"Current status: **{current_status.title()}**")
                    
                    new_status = st.selectbox(
                        "New status:",
                        options=ORDER_STATUSES,
                        index=ORDER_STATUSES.index(current_status) if current_status in ORDER_STATUSES else 0
                    )
                    
                    if st.button("Update Status"):
                        if new_status != current_status:
                            order = update_order_status(status_order, new_status)
                            if order:
                                st.success(f"Order status updated to: {new_status}")
                                st.rerun()
                        else:
                            st.warning("Please select a different status")
            else:
                st.info("No orders available")
        
        with col2:
            st.subheader("Status Workflow")
            
            workflow_steps = [
                "🟡 **Pending** - Order received, awaiting processing",
                "🔵 **Processing** - Order being prepared",
                "🟠 **Shipped** - Order dispatched for delivery", 
                "🟢 **Delivered** - Order completed successfully",
                "🔴 **Cancelled** - Order cancelled"
            ]
            
            for step in workflow_steps:
                st.markdown(step)
            
            st.markdown("---")
            st.subheader("Batch Operations")
            
            if st.button("Process All Pending Orders"):
                pending_orders = [oid for oid, order in st.session_state.orders.items() 
                                if order['status'] == 'pending']
                
                for order_id in pending_orders:
                    update_order_status(order_id, 'processing')
                
                if pending_orders:
                    st.success(f"Updated {len(pending_orders)} orders to processing")
                    st.rerun()
                else:
                    st.info("No pending orders to process")
            
            if st.button("Simulate Random Status Updates"):
                for order_id in list(st.session_state.orders.keys()):
                    current_status = st.session_state.orders[order_id]['status']
                    if current_status in ORDER_STATUSES:
                        current_index = ORDER_STATUSES.index(current_status)
                        if current_index < len(ORDER_STATUSES) - 1 and random.random() > 0.5:
                            next_status = ORDER_STATUSES[current_index + 1]
                            update_order_status(order_id, next_status)
                
                st.success("Simulated random status updates!")
                st.rerun()
    
    with tab5:
        st.header("Service Integration")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("External Service Calls")
            
            # Test service communication
            test_service = st.selectbox(
                "Test communication with:",
                ["user-service", "product-service", "service-registry"]
            )
            
            test_endpoint = st.text_input("Endpoint:", placeholder="/users/user1")
            
            if st.button("Test Service Call"):
                try:
                    response = call_external_service(test_service, test_endpoint)
                    if response:
                        st.json(response)
                        st.success(f"Successfully communicated with {test_service}")
                    else:
                        st.error("Service call failed")
                except Exception as e:
                    st.error(f"Communication error: {str(e)}")
        
        with col2:
            st.subheader("Service Dependencies")
            
            dependencies = [
                "🔗 **User Service** (Port 5002)",
                "  - User validation",
                "  - User profile lookup",
                "",
                "🔗 **Product Service** (Port 5003)",
                "  - Product validation", 
                "  - Inventory checks",
                "  - Price retrieval",
                "",
                "🔗 **Service Registry** (Port 5001)",
                "  - Service discovery",
                "  - Health registration"
            ]
            
            for dep in dependencies:
                if dep:
                    st.markdown(dep)
            
            # Circuit breaker simulation
            st.markdown("---")
            st.subheader("🔌 Circuit Breaker Status")
            
            circuit_states = {
                "user-service": "🟢 CLOSED",
                "product-service": "🟢 CLOSED", 
                "payment-service": "🟡 HALF-OPEN"
            }
            
            for service, state in circuit_states.items():
                st.markdown(f"**{service}**: {state}")
    
    with tab6:
        st.header("API Testing")
        
        st.subheader("Available API Endpoints")
        
        endpoints = [
            "GET /orders - List all orders",
            "GET /orders/{id} - Get order by ID",
            "POST /orders - Create new order",
            "PUT /orders/{id}/status - Update order status",
            "GET /orders/analytics - Get order analytics",
            "GET /orders/user/{user_id} - Get orders by user",
            "GET /health - Health check"
        ]
        
        for endpoint in endpoints:
            st.code(endpoint)
        
        # Test endpoint
        test_col1, test_col2 = st.columns(2)
        
        with test_col1:
            api_endpoint = st.selectbox(
                "Select endpoint to test:",
                ["GET /orders", "GET /orders/{id}", "GET /health", "POST /orders"]
            )
            
            simulate_api_error = st.checkbox("Simulate API error", key="api_error")
            
            if st.button("Test API Endpoint"):
                try:
                    if api_endpoint == "GET /orders":
                        simulate_api_call("/orders", simulate_error=simulate_api_error)
                        st.json(list(st.session_state.orders.values()))
                    elif api_endpoint == "GET /orders/{id}":
                        simulate_api_call("/orders/order1", simulate_error=simulate_api_error)
                        st.json(st.session_state.orders.get('order1', {}))
                    elif api_endpoint == "GET /health":
                        simulate_api_call("/health", simulate_error=simulate_api_error)
                        st.json({
                            "status": "healthy",
                            "timestamp": datetime.now().isoformat(),
                            "orders_count": len(st.session_state.orders),
                            "total_revenue": st.session_state.service_stats['total_revenue']
                        })
                    elif api_endpoint == "POST /orders":
                        simulate_api_call("/orders", method="POST", simulate_error=simulate_api_error)
                        st.json({"message": "Order creation endpoint tested successfully"})
                    
                    st.success("API call successful!")
                    
                except Exception as e:
                    st.error(f"API call failed: {str(e)}")
        
        with test_col2:
            st.subheader("Load Testing Simulation")
            
            load_requests = st.number_input("Number of requests to simulate:", min_value=1, max_value=100, value=10)
            
            if st.button("Simulate Load"):
                with st.spinner(f"Simulating {load_requests} requests..."):
                    success_count = 0
                    error_count = 0
                    
                    for i in range(load_requests):
                        try:
                            # Simulate random API calls
                            endpoints_to_test = ["/orders", f"/orders/order{i%2+1}", "/health"]
                            endpoint = random.choice(endpoints_to_test)
                            
                            # Simulate some failures
                            should_fail = random.random() < 0.1  # 10% failure rate
                            simulate_api_call(endpoint, simulate_error=should_fail)
                            
                            if should_fail:
                                error_count += 1
                            else:
                                success_count += 1
                                
                        except:
                            error_count += 1
                    
                    st.success(f"Load test completed!")
                    st.metric("Successful Requests", success_count)
                    st.metric("Failed Requests", error_count)
                    st.metric("Success Rate", f"{(success_count / load_requests * 100):.1f}%")
    
    # Auto-refresh toggle
    if st.checkbox("🔄 Auto-refresh (20 seconds)", value=False):
        time.sleep(20)
        st.rerun()

if __name__ == "__main__":
    main()
