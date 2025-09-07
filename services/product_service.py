import streamlit as st
import json
import time
import requests
from datetime import datetime
import uuid
import random

# Product database simulation
if 'products' not in st.session_state:
    st.session_state.products = {
        'prod1': {'id': 'prod1', 'name': 'Laptop', 'price': 999.99, 'inventory': 50, 'category': 'Electronics'},
        'prod2': {'id': 'prod2', 'name': 'Phone', 'price': 699.99, 'inventory': 30, 'category': 'Electronics'},
        'prod3': {'id': 'prod3', 'name': 'Book', 'price': 19.99, 'inventory': 100, 'category': 'Books'},
        'prod4': {'id': 'prod4', 'name': 'Headphones', 'price': 149.99, 'inventory': 25, 'category': 'Electronics'}
    }

if 'service_stats' not in st.session_state:
    st.session_state.service_stats = {
        'requests_count': 0,
        'last_request': None,
        'uptime_start': datetime.now(),
        'errors': 0,
        'inventory_updates': 0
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

def get_product_by_id(product_id):
    """Get product by ID with error handling"""
    try:
        simulate_api_call(f"/products/{product_id}")
        return st.session_state.products.get(product_id)
    except Exception as e:
        st.error(f"Error fetching product {product_id}: {str(e)}")
        return None

def create_product(name, price, inventory, category):
    """Create a new product"""
    try:
        product_id = str(uuid.uuid4())[:8]
        product_data = {
            'id': product_id,
            'name': name,
            'price': float(price),
            'inventory': int(inventory),
            'category': category,
            'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        simulate_api_call("/products", method="POST", data=product_data)
        st.session_state.products[product_id] = product_data
        return product_data
    except Exception as e:
        st.error(f"Error creating product: {str(e)}")
        return None

def update_inventory(product_id, quantity_change):
    """Update product inventory"""
    try:
        if product_id not in st.session_state.products:
            return None
        
        product = st.session_state.products[product_id]
        new_inventory = max(0, product['inventory'] + quantity_change)
        product['inventory'] = new_inventory
        product['updated_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        simulate_api_call(f"/products/{product_id}/inventory", method="PUT")
        st.session_state.service_stats['inventory_updates'] += 1
        return product
    except Exception as e:
        st.error(f"Error updating inventory for {product_id}: {str(e)}")
        return None

def check_availability(product_id, quantity):
    """Check if product is available in required quantity"""
    try:
        simulate_api_call(f"/products/{product_id}/availability")
        product = st.session_state.products.get(product_id)
        if product:
            return product['inventory'] >= quantity
        return False
    except Exception as e:
        st.error(f"Error checking availability: {str(e)}")
        return False

def get_products_by_category(category):
    """Get products filtered by category"""
    try:
        simulate_api_call(f"/products?category={category}")
        return {pid: product for pid, product in st.session_state.products.items() 
                if product['category'].lower() == category.lower()}
    except Exception as e:
        st.error(f"Error fetching products by category: {str(e)}")
        return {}

def main():
    st.set_page_config(
        page_title="Product Service",
        page_icon="📦",
        layout="wide"
    )
    
    st.title("📦 Product Service")
    st.markdown("Microservice for product catalog and inventory management")
    st.markdown("---")
    
    # Service health indicator
    uptime = datetime.now() - st.session_state.service_stats['uptime_start']
    
    # Top metrics
    metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
    
    with metric_col1:
        st.metric("Total Products", len(st.session_state.products))
    
    with metric_col2:
        st.metric("API Requests", st.session_state.service_stats['requests_count'])
    
    with metric_col3:
        st.metric("Inventory Updates", st.session_state.service_stats['inventory_updates'])
    
    with metric_col4:
        total_inventory = sum(p['inventory'] for p in st.session_state.products.values())
        st.metric("Total Inventory", total_inventory)
    
    # Main content
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["📦 Product Catalog", "📊 Inventory Management", "🔍 Search & Filter", "📈 Analytics", "🛠️ API Testing"])
    
    with tab1:
        st.header("Product Catalog")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.subheader("Current Products")
            
            if st.session_state.products:
                product_data = []
                for product_id, product in st.session_state.products.items():
                    status = "🟢 In Stock" if product['inventory'] > 10 else "🟡 Low Stock" if product['inventory'] > 0 else "🔴 Out of Stock"
                    product_data.append({
                        'ID': product['id'],
                        'Name': product['name'],
                        'Price': f"${product['price']:.2f}",
                        'Inventory': product['inventory'],
                        'Category': product['category'],
                        'Status': status
                    })
                
                st.dataframe(product_data, use_container_width=True)
            else:
                st.info("No products found")
        
        with col2:
            st.subheader("Add New Product")
            
            with st.form("create_product"):
                new_name = st.text_input("Product Name")
                new_price = st.number_input("Price ($)", min_value=0.01, value=10.00)
                new_inventory = st.number_input("Initial Inventory", min_value=0, value=10)
                new_category = st.selectbox("Category", ["Electronics", "Books", "Clothing", "Home", "Sports"])
                
                if st.form_submit_button("Create Product"):
                    if new_name:
                        product = create_product(new_name, new_price, new_inventory, new_category)
                        if product:
                            st.success(f"Product created: {product['id']}")
                            st.rerun()
                    else:
                        st.error("Please enter a product name")
    
    with tab2:
        st.header("Inventory Management")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Update Inventory")
            
            if st.session_state.products:
                selected_product = st.selectbox(
                    "Select product:",
                    options=list(st.session_state.products.keys()),
                    format_func=lambda x: f"{st.session_state.products[x]['name']} (Current: {st.session_state.products[x]['inventory']})"
                )
                
                if selected_product:
                    current_inventory = st.session_state.products[selected_product]['inventory']
                    
                    quantity_change = st.number_input(
                        "Quantity Change (+/-):", 
                        value=0,
                        help="Positive to add inventory, negative to reduce"
                    )
                    
                    new_inventory = max(0, current_inventory + quantity_change)
                    st.info(f"New inventory will be: {new_inventory}")
                    
                    if st.button("Update Inventory"):
                        product = update_inventory(selected_product, quantity_change)
                        if product:
                            st.success(f"Inventory updated! New quantity: {product['inventory']}")
                            st.rerun()
            else:
                st.info("No products available")
        
        with col2:
            st.subheader("Bulk Inventory Operations")
            
            # Simulate random inventory changes
            if st.button("Simulate Random Sales"):
                for product_id in st.session_state.products.keys():
                    # Random sales between 1-5 items
                    sales = random.randint(1, 5)
                    update_inventory(product_id, -sales)
                
                st.success("Simulated random sales across all products!")
                st.rerun()
            
            if st.button("Restock All Products"):
                for product_id in st.session_state.products.keys():
                    # Add random restock between 10-50 items
                    restock = random.randint(10, 50)
                    update_inventory(product_id, restock)
                
                st.success("All products restocked!")
                st.rerun()
            
            # Low stock alerts
            st.subheader("⚠️ Low Stock Alerts")
            low_stock_products = {pid: product for pid, product in st.session_state.products.items() 
                                if product['inventory'] <= 10}
            
            if low_stock_products:
                for pid, product in low_stock_products.items():
                    st.warning(f"**{product['name']}** - Only {product['inventory']} left!")
            else:
                st.success("All products are well-stocked!")
    
    with tab3:
        st.header("Search & Filter")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Product Search")
            
            search_term = st.text_input("Search products by name:")
            simulate_search_error = st.checkbox("Simulate search error", key="search_error")
            
            if st.button("Search"):
                try:
                    simulate_api_call("/products/search", simulate_error=simulate_search_error)
                    
                    if search_term:
                        results = {pid: product for pid, product in st.session_state.products.items() 
                                 if search_term.lower() in product['name'].lower()}
                        
                        if results:
                            st.subheader("Search Results:")
                            for pid, product in results.items():
                                st.json(product)
                        else:
                            st.info("No products found matching your search")
                    else:
                        st.error("Please enter a search term")
                        
                except Exception as e:
                    st.error(f"Search failed: {str(e)}")
        
        with col2:
            st.subheader("Filter by Category")
            
            categories = list(set(product['category'] for product in st.session_state.products.values()))
            selected_category = st.selectbox("Select category:", categories)
            
            if st.button("Filter"):
                filtered_products = get_products_by_category(selected_category)
                
                if filtered_products:
                    st.subheader(f"Products in {selected_category}:")
                    
                    filtered_data = []
                    for pid, product in filtered_products.items():
                        filtered_data.append({
                            'Name': product['name'],
                            'Price': f"${product['price']:.2f}",
                            'Inventory': product['inventory']
                        })
                    
                    st.dataframe(filtered_data, use_container_width=True)
                else:
                    st.info(f"No products found in {selected_category}")
            
            # Availability checker
            st.subheader("Check Availability")
            
            if st.session_state.products:
                check_product = st.selectbox(
                    "Product to check:",
                    options=list(st.session_state.products.keys()),
                    format_func=lambda x: st.session_state.products[x]['name'],
                    key="availability_check"
                )
                
                check_quantity = st.number_input("Required quantity:", min_value=1, value=1)
                
                if st.button("Check Availability"):
                    is_available = check_availability(check_product, check_quantity)
                    
                    if is_available:
                        st.success(f"✅ Available! {check_quantity} units can be fulfilled")
                    else:
                        current_stock = st.session_state.products[check_product]['inventory']
                        st.error(f"❌ Not available! Only {current_stock} units in stock")
    
    with tab4:
        st.header("Product Analytics")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Category Distribution")
            
            category_counts = {}
            for product in st.session_state.products.values():
                category = product['category']
                category_counts[category] = category_counts.get(category, 0) + 1
            
            st.bar_chart(category_counts)
        
        with col2:
            st.subheader("Price Analysis")
            
            prices = [product['price'] for product in st.session_state.products.values()]
            if prices:
                avg_price = sum(prices) / len(prices)
                min_price = min(prices)
                max_price = max(prices)
                
                st.metric("Average Price", f"${avg_price:.2f}")
                st.metric("Price Range", f"${min_price:.2f} - ${max_price:.2f}")
                
                # Price distribution chart
                price_ranges = {
                    "$0-$50": len([p for p in prices if p <= 50]),
                    "$51-$200": len([p for p in prices if 50 < p <= 200]),
                    "$201-$500": len([p for p in prices if 200 < p <= 500]),
                    "$500+": len([p for p in prices if p > 500])
                }
                
                st.bar_chart(price_ranges)
        
        # Inventory analysis
        st.subheader("Inventory Health")
        
        total_value = sum(product['price'] * product['inventory'] for product in st.session_state.products.values())
        low_stock_count = len([p for p in st.session_state.products.values() if p['inventory'] <= 10])
        out_of_stock_count = len([p for p in st.session_state.products.values() if p['inventory'] == 0])
        
        analysis_col1, analysis_col2, analysis_col3 = st.columns(3)
        
        with analysis_col1:
            st.metric("Total Inventory Value", f"${total_value:.2f}")
        
        with analysis_col2:
            st.metric("Low Stock Items", low_stock_count)
        
        with analysis_col3:
            st.metric("Out of Stock Items", out_of_stock_count)
    
    with tab5:
        st.header("API Testing")
        
        st.subheader("Available API Endpoints")
        
        endpoints = [
            "GET /products - List all products",
            "GET /products/{id} - Get product by ID", 
            "POST /products - Create new product",
            "PUT /products/{id} - Update product",
            "PUT /products/{id}/inventory - Update inventory",
            "GET /products/search?q={term} - Search products",
            "GET /products?category={cat} - Filter by category",
            "GET /products/{id}/availability?quantity={qty} - Check availability",
            "GET /health - Health check"
        ]
        
        for endpoint in endpoints:
            st.code(endpoint)
        
        # Test endpoint
        test_col1, test_col2 = st.columns(2)
        
        with test_col1:
            test_endpoint = st.selectbox(
                "Select endpoint to test:",
                ["GET /products", "GET /products/{id}", "GET /health", "POST /products"]
            )
            
            simulate_test_error = st.checkbox("Simulate error", key="api_test_error")
            
            if st.button("Test Endpoint"):
                try:
                    if test_endpoint == "GET /products":
                        simulate_api_call("/products", simulate_error=simulate_test_error)
                        st.json(list(st.session_state.products.values()))
                    elif test_endpoint == "GET /products/{id}":
                        simulate_api_call("/products/prod1", simulate_error=simulate_test_error)
                        st.json(st.session_state.products.get('prod1', {}))
                    elif test_endpoint == "GET /health":
                        simulate_api_call("/health", simulate_error=simulate_test_error)
                        st.json({
                            "status": "healthy",
                            "timestamp": datetime.now().isoformat(),
                            "products_count": len(st.session_state.products),
                            "total_inventory": sum(p['inventory'] for p in st.session_state.products.values())
                        })
                    elif test_endpoint == "POST /products":
                        simulate_api_call("/products", method="POST", simulate_error=simulate_test_error)
                        st.json({"message": "Product creation endpoint tested successfully"})
                    
                    st.success("API call successful!")
                    
                except Exception as e:
                    st.error(f"API call failed: {str(e)}")
        
        with test_col2:
            st.subheader("Service Communication")
            
            # Test communication with other services
            target_service = st.selectbox(
                "Communicate with:",
                ["user-service", "order-service", "service-registry"]
            )
            
            if st.button("Test Inter-Service Call"):
                try:
                    service_ports = {
                        "user-service": 5002,
                        "order-service": 5004,
                        "service-registry": 5001
                    }
                    
                    port = service_ports.get(target_service)
                    if port:
                        st.info(f"Would communicate with {target_service} on port {port}")
                        simulate_api_call(f"/communicate/{target_service}")
                        st.success(f"Successfully communicated with {target_service}")
                    else:
                        st.error("Unknown service")
                        
                except Exception as e:
                    st.error(f"Communication failed: {str(e)}")
    
    # Auto-refresh toggle
    if st.checkbox("🔄 Auto-refresh (15 seconds)", value=False):
        time.sleep(15)
        st.rerun()

if __name__ == "__main__":
    main()
