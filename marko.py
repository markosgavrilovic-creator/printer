# functional_shop.py
from flask import Flask, jsonify, request, render_template_string, session, redirect, url_for
import sqlite3
import json
from datetime import datetime, timedelta
import random
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import io
import base64
import uuid
import os
from functools import wraps

app = Flask(__name__)
app.secret_key = 'your-secret-key-here-change-this-in-production'

# Admin credentials (in production, use proper authentication)
ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = 'admin123'

# Initialize database with more realistic data
def init_db():
    conn = sqlite3.connect('functional_shop.db')
    cursor = conn.cursor()
    
    # Drop tables if they exist to start fresh
    cursor.execute('DROP TABLE IF EXISTS products')
    cursor.execute('DROP TABLE IF EXISTS orders')
    cursor.execute('DROP TABLE IF EXISTS customers')
    
    # Products table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            brand TEXT NOT NULL,
            price REAL NOT NULL,
            cost REAL NOT NULL,
            stock INTEGER DEFAULT 0,
            category TEXT,
            description TEXT,
            image_url TEXT,
            sales_count INTEGER DEFAULT 0,
            profit_margin REAL DEFAULT 0.3,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Orders table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_number TEXT UNIQUE NOT NULL,
            customer_name TEXT NOT NULL,
            customer_email TEXT NOT NULL,
            order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            total_amount REAL NOT NULL,
            profit REAL NOT NULL,
            items_count INTEGER DEFAULT 0,
            items_json TEXT,
            status TEXT DEFAULT 'Completed',
            payment_method TEXT,
            shipping_address TEXT
        )
    ''')
    
    # Customers table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            total_orders INTEGER DEFAULT 0,
            total_spent REAL DEFAULT 0,
            avg_order_value REAL DEFAULT 0,
            last_order_date TIMESTAMP,
            customer_since TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Add sample products
    printers = [
        ('OfficeJet Pro 9025e', 'HP', 299.99, 180.00, 25, 'Office', 
         'All-in-one wireless printer with mobile printing', 
         'https://images.unsplash.com/photo-1551650975-87deedd944c3?ixlib=rb-1.2.1&w=400&h=300&fit=crop'),
        
        ('EcoTank ET-4760', 'Epson', 399.99, 240.00, 15, 'Professional',
         'Professional EcoTank with massive ink supply',
         'https://images.unsplash.com/photo-1560472354-b33ff0c44a43?ixlib=rb-1.2.1&w=400&h=300&fit=crop'),
        
        ('Color LaserJet Pro', 'HP', 599.99, 350.00, 8, 'Enterprise',
         'Color laser printer for business use',
         'https://images.unsplash.com/photo-1581094794329-c8112a89af12?ixlib=rb-1.2.1&w=400&h=300&fit=crop'),
        
        ('PIXMA TS9520', 'Canon', 349.99, 210.00, 30, 'Home',
         'Photo printer with 5-color system',
         'https://images.unsplash.com/photo-1496181133206-80ce9b88a853?ixlib=rb-1.2.1&w=400&h=300&fit=crop'),
        
        ('WorkForce Pro', 'Epson', 449.99, 270.00, 12, 'Business',
         'High-volume business printer',
         'https://images.unsplash.com/photo-1555791890-54d8976aa2c4?ixlib=rb-1.2.1&w=400&h=300&fit=crop'),
        
        ('LaserJet Pro M404dn', 'HP', 349.99, 210.00, 20, 'Small Office',
         'Monochrome laser printer for small offices',
         'https://images.unsplash.com/photo-1545235617-9465d2a55698?ixlib=rb-1.2.1&w=400&h=300&fit=crop'),
        
        ('Photo Printer Pro', 'Canon', 899.99, 540.00, 6, 'Photography',
         'Professional photo printer with 8-color system',
         'https://images.unsplash.com/photo-1517077304055-6e89abbf09b0?ixlib=rb-1.2.1&w=400&h=300&fit=crop'),
        
        ('EcoTank Pro', 'Epson', 649.99, 390.00, 10, 'Professional',
         'Professional EcoTank with 2-year ink supply',
         'https://images.unsplash.com/photo-1512428559087-560fa5ceab42?ixlib=rb-1.2.1&w=400&h=300&fit=crop'),
        
        ('OfficeJet 250', 'HP', 199.99, 120.00, 40, 'Budget',
         'Budget-friendly all-in-one printer',
         'https://images.unsplash.com/photo-1537724326059-2ea20251b9c8?ixlib=rb-1.2.1&w=400&h=300&fit=crop'),
        
        ('Color Laser 150', 'Brother', 449.99, 270.00, 18, 'Office',
         'Color laser printer for office use',
         'https://images.unsplash.com/photo-1581094795795-3c3c5f4727dc?ixlib=rb-1.2.1&w=400&h=300&fit=crop')
    ]
    
    for printer in printers:
        profit_margin = (printer[2] - printer[3]) / printer[2]
        cursor.execute('''
            INSERT INTO products (name, brand, price, cost, stock, category, description, image_url, profit_margin)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', printer + (profit_margin,))
    
    # Add some sample orders for initial data
    cities = ['New York', 'Los Angeles', 'Chicago', 'Houston', 'Phoenix', 
             'Philadelphia', 'San Antonio', 'San Diego', 'Dallas', 'San Jose']
    payment_methods = ['Credit Card', 'PayPal', 'Bank Transfer']
    first_names = ['John', 'Jane', 'Robert', 'Emily', 'Michael', 'Sarah', 'David', 'Lisa', 'James', 'Mary']
    last_names = ['Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller', 'Davis', 'Rodriguez', 'Martinez']
    
    for i in range(30):  # Add 30 sample orders
        days_ago = random.randint(0, 90)
        order_date = datetime.now() - timedelta(days=days_ago)
        order_number = f"ORD{order_date.strftime('%Y%m%d')}{i:04d}"
        
        # Generate order data
        customer_name = f"{random.choice(first_names)} {random.choice(last_names)}"
        customer_email = f"{customer_name.lower().replace(' ', '.')}@example.com"
        
        # Get random products for this order
        cursor.execute('SELECT id, name, price, cost FROM products ORDER BY RANDOM() LIMIT ?', (random.randint(1, 3),))
        order_items = cursor.fetchall()
        
        total_amount = sum(item[2] for item in order_items)
        profit = sum(item[2] - item[3] for item in order_items)
        
        # Prepare items JSON
        items_json = json.dumps([
            {
                'product_id': item[0],
                'name': item[1],
                'price': item[2],
                'quantity': 1
            } for item in order_items
        ])
        
        cursor.execute('''
            INSERT INTO orders (order_number, customer_name, customer_email, 
                              order_date, total_amount, profit, items_count, 
                              items_json, payment_method, shipping_address)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            order_number,
            customer_name,
            customer_email,
            order_date.isoformat(),
            round(total_amount, 2),
            round(profit, 2),
            len(order_items),
            items_json,
            random.choice(payment_methods),
            f"123 Main St, {random.choice(cities)}"
        ))
        
        # Update product sales counts
        for item in order_items:
            cursor.execute('''
                UPDATE products 
                SET sales_count = sales_count + 1
                WHERE id = ?
            ''', (item[0],))
        
        # Update or create customer
        cursor.execute('''
            INSERT INTO customers (name, email, total_orders, total_spent, avg_order_value, last_order_date)
            VALUES (?, ?, 1, ?, ?, ?)
            ON CONFLICT(email) DO UPDATE SET
                total_orders = total_orders + 1,
                total_spent = total_spent + ?,
                avg_order_value = total_spent / total_orders,
                last_order_date = ?
        ''', (
            customer_name,
            customer_email,
            total_amount,
            total_amount,
            order_date.isoformat(),
            total_amount,
            order_date.isoformat()
        ))
    
    conn.commit()
    conn.close()

def get_db():
    conn = sqlite3.connect('functional_shop.db')
    conn.row_factory = sqlite3.Row
    return conn

# ========== ADMIN FUNCTIONS ==========
def is_admin_logged_in():
    """Check if admin is logged in"""
    return session.get('admin_logged_in') == True

def admin_login_required(f):
    """Decorator for admin-only routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not is_admin_logged_in():
            return redirect('/admin/login')
        return f(*args, **kwargs)
    return decorated_function

def add_product(name, brand, price, cost, stock, category, description, image_url):
    """Add a new product to the database"""
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        profit_margin = (price - cost) / price if price > 0 else 0
        
        cursor.execute('''
            INSERT INTO products (name, brand, price, cost, stock, category, description, image_url, profit_margin)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (name, brand, price, cost, stock, category, description, image_url, profit_margin))
        
        conn.commit()
        return True, "Product added successfully"
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()

def update_product(product_id, name=None, brand=None, price=None, cost=None, stock=None, 
                   category=None, description=None, image_url=None):
    """Update an existing product"""
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        # Build update query dynamically based on provided fields
        updates = []
        params = []
        
        if name is not None:
            updates.append("name = ?")
            params.append(name)
        if brand is not None:
            updates.append("brand = ?")
            params.append(brand)
        if price is not None:
            updates.append("price = ?")
            params.append(price)
        if cost is not None:
            updates.append("cost = ?")
            params.append(cost)
        if stock is not None:
            updates.append("stock = ?")
            params.append(stock)
        if category is not None:
            updates.append("category = ?")
            params.append(category)
        if description is not None:
            updates.append("description = ?")
            params.append(description)
        if image_url is not None:
            updates.append("image_url = ?")
            params.append(image_url)
        
        # Recalculate profit margin if price or cost changed
        if price is not None or cost is not None:
            # Get current values to calculate new margin
            cursor.execute('SELECT price, cost FROM products WHERE id = ?', (product_id,))
            current = cursor.fetchone()
            if current:
                current_price = price if price is not None else current['price']
                current_cost = cost if cost is not None else current['cost']
                profit_margin = (current_price - current_cost) / current_price if current_price > 0 else 0
                updates.append("profit_margin = ?")
                params.append(profit_margin)
        
        updates.append("updated_at = CURRENT_TIMESTAMP")
        
        if not updates:
            return False, "No fields to update"
        
        params.append(product_id)
        query = f"UPDATE products SET {', '.join(updates)} WHERE id = ?"
        
        cursor.execute(query, params)
        conn.commit()
        
        return True, "Product updated successfully"
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()

def delete_product(product_id):
    """Delete a product from the database"""
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        # Check if product exists in any orders
        cursor.execute('SELECT COUNT(*) FROM orders WHERE items_json LIKE ?', (f'%"product_id":{product_id}%',))
        order_count = cursor.fetchone()[0]
        
        if order_count > 0:
            return False, "Cannot delete product that has been ordered. Consider setting stock to 0 instead."
        
        cursor.execute('DELETE FROM products WHERE id = ?', (product_id,))
        conn.commit()
        
        return True, "Product deleted successfully"
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()

def restock_product(product_id, quantity):
    """Add stock to an existing product"""
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            UPDATE products 
            SET stock = stock + ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (quantity, product_id))
        
        conn.commit()
        return True, f"Added {quantity} units to stock"
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()

def get_all_products():
    """Get all products with detailed information"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT *, 
               (price - cost) as profit_per_unit,
               stock * price as stock_value,
               stock * (price - cost) as potential_profit
        FROM products 
        ORDER BY created_at DESC
    ''')
    products = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return products

# ========== SHOPPING CART FUNCTIONS ==========
def get_cart():
    """Get current cart from session"""
    if 'cart' not in session:
        session['cart'] = []
    return session['cart']

def update_cart(product_id, quantity=1, action='add'):
    """Update shopping cart"""
    cart = get_cart()
    
    # Check if product exists and has stock
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT id, name, price, stock FROM products WHERE id = ?', (product_id,))
    product = cursor.fetchone()
    conn.close()
    
    if not product:
        return False, "Product not found"
    
    # Find product in cart
    cart_item = next((item for item in cart if item['product_id'] == product_id), None)
    
    if action == 'add':
        if product['stock'] <= 0:
            return False, "Product out of stock"
        
        if cart_item:
            if cart_item['quantity'] >= product['stock']:
                return False, f"Only {product['stock']} units available"
            cart_item['quantity'] += quantity
        else:
            cart.append({
                'product_id': product_id,
                'name': product['name'],
                'price': product['price'],
                'quantity': quantity
            })
    
    elif action == 'update':
        if quantity <= 0:
            return remove_from_cart(product_id)
        
        if quantity > product['stock']:
            return False, f"Only {product['stock']} units available"
        
        if cart_item:
            cart_item['quantity'] = quantity
    
    elif action == 'remove':
        if cart_item:
            cart.remove(cart_item)
    
    session['cart'] = cart
    session.modified = True
    return True, "Cart updated"

def remove_from_cart(product_id):
    """Remove item from cart"""
    cart = get_cart()
    cart = [item for item in cart if item['product_id'] != product_id]
    session['cart'] = cart
    session.modified = True
    return True, "Item removed"

def clear_cart():
    """Clear shopping cart"""
    session['cart'] = []
    session.modified = True

def get_cart_total():
    """Calculate cart total"""
    cart = get_cart()
    return sum(item['price'] * item['quantity'] for item in cart)

def get_cart_count():
    """Get total items in cart"""
    cart = get_cart()
    return sum(item['quantity'] for item in cart)

# ========== ORDER PROCESSING FUNCTIONS ==========
def process_order(customer_name, customer_email, payment_method, shipping_address):
    """Process order and update database"""
    cart = get_cart()
    if not cart:
        return False, "Cart is empty"
    
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        # Check stock availability
        for item in cart:
            cursor.execute('SELECT stock FROM products WHERE id = ?', (item['product_id'],))
            product = cursor.fetchone()
            if not product or product['stock'] < item['quantity']:
                return False, f"Insufficient stock for {item['name']}"
        
        # Generate order number
        order_number = f"ORD{datetime.now().strftime('%Y%m%d')}{uuid.uuid4().hex[:6].upper()}"
        
        # Calculate totals
        total_amount = get_cart_total()
        profit = 0
        
        # Prepare items for order
        order_items = []
        for item in cart:
            # Get product cost to calculate profit
            cursor.execute('SELECT cost FROM products WHERE id = ?', (item['product_id'],))
            product_row = cursor.fetchone()
            if product_row:
                product_cost = product_row['cost']
                item_profit = (item['price'] - product_cost) * item['quantity']
                profit += item_profit
                
                order_items.append({
                    'product_id': item['product_id'],
                    'name': item['name'],
                    'price': item['price'],
                    'quantity': item['quantity'],
                    'cost': product_cost
                })
        
        items_json = json.dumps(order_items)
        
        # Create order record
        cursor.execute('''
            INSERT INTO orders (order_number, customer_name, customer_email, 
                              order_date, total_amount, profit, items_count, 
                              items_json, status, payment_method, shipping_address)
            VALUES (?, ?, ?, datetime('now'), ?, ?, ?, ?, 'Completed', ?, ?)
        ''', (
            order_number,
            customer_name,
            customer_email,
            round(total_amount, 2),
            round(profit, 2),
            len(cart),
            items_json,
            payment_method,
            shipping_address
        ))
        
        # Update product stock and sales count
        for item in cart:
            cursor.execute('''
                UPDATE products 
                SET stock = stock - ?, 
                    sales_count = sales_count + ?
                WHERE id = ?
            ''', (item['quantity'], item['quantity'], item['product_id']))
        
        # Update or create customer
        cursor.execute('''
            INSERT INTO customers (name, email, total_orders, total_spent, avg_order_value, last_order_date)
            VALUES (?, ?, 1, ?, ?, datetime('now'))
            ON CONFLICT(email) DO UPDATE SET
                total_orders = total_orders + 1,
                total_spent = total_spent + ?,
                avg_order_value = total_spent / total_orders,
                last_order_date = datetime('now')
        ''', (
            customer_name,
            customer_email,
            total_amount,
            total_amount,
            total_amount
        ))
        
        conn.commit()
        
        # Clear cart
        clear_cart()
        
        return True, order_number
    
    except Exception as e:
        conn.rollback()
        return False, str(e)
    
    finally:
        conn.close()

# ========== DATA ANALYSIS FUNCTIONS ==========
def generate_sales_report():
    """Generate comprehensive sales report"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Get sales data for last 30 days
    cursor.execute('''
        SELECT 
            DATE(order_date) as date,
            SUM(total_amount) as revenue,
            COUNT(*) as orders,
            SUM(profit) as profit,
            AVG(total_amount) as avg_order_value
        FROM orders 
        WHERE order_date >= DATE('now', '-30 days')
        GROUP BY DATE(order_date)
        ORDER BY date DESC
    ''')
    
    sales_data = []
    for row in cursor.fetchall():
        sales_data.append(dict(row))
    
    # Get total metrics
    cursor.execute('''
        SELECT 
            COUNT(*) as total_orders,
            SUM(total_amount) as total_revenue,
            SUM(profit) as total_profit,
            AVG(total_amount) as overall_avg_order
        FROM orders
        WHERE order_date >= DATE('now', '-30 days')
    ''')
    
    totals_row = cursor.fetchone()
    totals = dict(totals_row) if totals_row else {}
    
    # Get today's metrics
    cursor.execute('''
        SELECT 
            COUNT(*) as today_orders,
            SUM(total_amount) as today_revenue,
            SUM(profit) as today_profit
        FROM orders
        WHERE DATE(order_date) = DATE('now')
    ''')
    
    today_row = cursor.fetchone()
    today = dict(today_row) if today_row else {}
    
    # Get top products
    cursor.execute('''
        SELECT 
            p.name,
            p.brand,
            p.sales_count,
            p.price,
            p.cost,
            ROUND((p.price - p.cost) / p.price * 100, 1) as margin_percent
        FROM products p
        WHERE p.sales_count > 0
        ORDER BY p.sales_count DESC
        LIMIT 10
    ''')
    
    top_products = []
    for row in cursor.fetchall():
        row_dict = dict(row)
        row_dict['revenue'] = row_dict['sales_count'] * row_dict['price']
        row_dict['profit'] = row_dict['sales_count'] * (row_dict['price'] - row_dict['cost'])
        top_products.append(row_dict)
    
    # Get recent orders
    cursor.execute('''
        SELECT 
            order_number,
            customer_name,
            order_date,
            total_amount,
            profit,
            items_count,
            status
        FROM orders
        ORDER BY order_date DESC
        LIMIT 10
    ''')
    
    recent_orders = [dict(row) for row in cursor.fetchall()]
    
    conn.close()
    
    # Calculate growth (compare last 7 days vs previous 7 days)
    revenue_growth = 0
    if len(sales_data) >= 14:
        recent_week = sum(item.get('revenue', 0) for item in sales_data[:7])
        previous_week = sum(item.get('revenue', 0) for item in sales_data[7:14])
        if previous_week > 0:
            revenue_growth = ((recent_week - previous_week) / previous_week) * 100
    
    return {
        'sales_data': sales_data,
        'top_products': top_products,
        'recent_orders': recent_orders,
        'totals': totals,
        'today': today,
        'metrics': {
            'total_revenue': totals.get('total_revenue') or 0,
            'total_orders': totals.get('total_orders') or 0,
            'total_profit': totals.get('total_profit') or 0,
            'avg_order_value': totals.get('overall_avg_order') or 0,
            'revenue_growth': round(revenue_growth, 1),
            'today_revenue': today.get('today_revenue') or 0,
            'today_orders': today.get('today_orders') or 0,
            'today_profit': today.get('today_profit') or 0
        }
    }

def generate_charts():
    """Generate charts for dashboard"""
    conn = get_db()
    cursor = conn.cursor()
    
    charts = {}
    
    # Sales trend chart - last 7 days
    cursor.execute('''
        SELECT 
            DATE(order_date) as date,
            SUM(total_amount) as revenue
        FROM orders 
        WHERE order_date >= DATE('now', '-7 days')
        GROUP BY DATE(order_date)
        ORDER BY date
    ''')
    
    sales_rows = cursor.fetchall()
    if sales_rows and any(row['revenue'] for row in sales_rows):
        dates = []
        revenues = []
        
        # Generate dates for last 7 days
        for i in range(6, -1, -1):
            date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
            dates.append(date)
            # Find revenue for this date
            revenue = 0
            for row in sales_rows:
                if row['date'] == date:
                    revenue = row['revenue'] or 0
                    break
            revenues.append(revenue)
        
        # Create chart with better styling
        plt.figure(figsize=(10, 4))
        plt.style.use('seaborn-v0_8-whitegrid')
        
        # Create gradient fill
        plt.fill_between(range(len(dates)), revenues, alpha=0.2, color='#4f46e5', linewidth=0)
        plt.plot(range(len(dates)), revenues, marker='o', linewidth=2.5, color='#4f46e5', 
                markersize=8, markerfacecolor='white', markeredgewidth=2, markeredgecolor='#4f46e5')
        
        # Formatting
        plt.title('7-Day Revenue Trend', fontsize=16, fontweight='bold', pad=20, color='#1f2937')
        plt.xlabel('Date', fontsize=12, color='#6b7280', labelpad=10)
        plt.ylabel('Revenue ($)', fontsize=12, color='#6b7280', labelpad=10)
        
        # Format x-axis with short dates
        short_dates = [datetime.strptime(d, '%Y-%m-%d').strftime('%b %d') for d in dates]
        plt.xticks(range(len(dates)), short_dates, rotation=0, fontsize=10, color='#6b7280')
        plt.yticks(fontsize=10, color='#6b7280')
        
        # Add grid
        plt.grid(True, alpha=0.3, linestyle='--', linewidth=0.5)
        
        # Remove spines
        for spine in plt.gca().spines.values():
            spine.set_edgecolor('#e5e7eb')
            spine.set_linewidth(0.5)
        
        plt.tight_layout()
        
        img = io.BytesIO()
        plt.savefig(img, format='png', dpi=100, bbox_inches='tight', facecolor='white')
        img.seek(0)
        charts['sales_trend'] = base64.b64encode(img.getvalue()).decode()
        plt.close()
    
    # Payment method pie chart
    cursor.execute('''
        SELECT 
            payment_method,
            COUNT(*) as count,
            SUM(total_amount) as amount
        FROM orders
        GROUP BY payment_method
        HAVING amount > 0
    ''')
    
    payment_rows = cursor.fetchall()
    if payment_rows and any(row['amount'] for row in payment_rows):
        methods = [row['payment_method'] for row in payment_rows if row['amount']]
        amounts = [row['amount'] for row in payment_rows if row['amount']]
        
        # Modern color palette
        colors = ['#4f46e5', '#8b5cf6', '#10b981', '#f59e0b', '#ef4444']
        
        plt.figure(figsize=(7, 7))
        plt.style.use('default')
        
        # Create pie chart with better styling
        wedges, texts, autotexts = plt.pie(
            amounts, 
            labels=methods, 
            autopct='%1.1f%%',
            startangle=90,
            colors=colors[:len(methods)],
            textprops={'fontsize': 11, 'color': '#1f2937'},
            wedgeprops={'linewidth': 2, 'edgecolor': 'white'},
            pctdistance=0.85
        )
        
        # Style the percentage texts
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontsize(10)
            autotext.set_fontweight('bold')
        
        # Add a circle in the center for donut effect
        centre_circle = plt.Circle((0, 0), 0.70, fc='white', linewidth=2, edgecolor='#e5e7eb')
        plt.gca().add_artist(centre_circle)
        
        plt.title('Revenue by Payment Method', fontsize=16, fontweight='bold', pad=20, color='#1f2937')
        plt.tight_layout()
        
        img = io.BytesIO()
        plt.savefig(img, format='png', dpi=100, bbox_inches='tight', facecolor='white')
        img.seek(0)
        charts['payment_methods'] = base64.b64encode(img.getvalue()).decode()
        plt.close()
    
    # Top products bar chart
    cursor.execute('''
        SELECT name, sales_count
        FROM products
        WHERE sales_count > 0
        ORDER BY sales_count DESC
        LIMIT 5
    ''')
    
    product_rows = cursor.fetchall()
    if product_rows:
        names = []
        sales = []
        
        for row in product_rows:
            name = row['name']
            if len(name) > 15:
                name = name[:15] + '...'
            names.append(name)
            sales.append(row['sales_count'])
        
        # Create horizontal bar chart for better readability
        plt.figure(figsize=(9, 5))
        plt.style.use('seaborn-v0_8-whitegrid')
        
        # Create gradient bars
        bars = plt.barh(names, sales, color='#4f46e5', alpha=0.9, height=0.6)
        
        # Add value labels
        for bar in bars:
            width = bar.get_width()
            plt.text(width + max(sales)*0.01, bar.get_y() + bar.get_height()/2,
                    f'{int(width)}', ha='left', va='center', fontsize=10, fontweight='medium')
        
        plt.title('Top Selling Products', fontsize=16, fontweight='bold', pad=20, color='#1f2937')
        plt.xlabel('Units Sold', fontsize=12, color='#6b7280', labelpad=10)
        
        # Remove y-axis label
        plt.ylabel('')
        
        # Formatting
        plt.gca().invert_yaxis()  # Highest on top
        plt.grid(True, alpha=0.3, axis='x', linestyle='--', linewidth=0.5)
        
        # Remove spines
        for spine in plt.gca().spines.values():
            spine.set_edgecolor('#e5e7eb')
            spine.set_linewidth(0.5)
        
        plt.tight_layout()
        
        img = io.BytesIO()
        plt.savefig(img, format='png', dpi=100, bbox_inches='tight', facecolor='white')
        img.seek(0)
        charts['top_products'] = base64.b64encode(img.getvalue()).decode()
        plt.close()
    
    conn.close()
    return charts

# ========== ADMIN ROUTES ==========
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    """Admin login page"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            return redirect('/admin/dashboard')
        else:
            error = "Invalid credentials"
            return render_template_string('''
            <!DOCTYPE html>
            <html>
            <head>
                <title>Admin Login | PrinterShop Pro</title>
                <style>
                    :root {
                        --primary: #4f46e5;
                        --danger: #ef4444;
                        --light: #f8fafc;
                        --dark: #1f2937;
                        --gray: #6b7280;
                    }
                    body {
                        background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
                        min-height: 100vh;
                        display: flex;
                        align-items: center;
                        justify-content: center;
                        font-family: 'Inter', sans-serif;
                    }
                    .login-box {
                        background: white;
                        padding: 40px;
                        border-radius: 16px;
                        box-shadow: 0 10px 25px rgba(0,0,0,0.1);
                        width: 100%;
                        max-width: 400px;
                    }
                    .login-title {
                        text-align: center;
                        font-size: 24px;
                        font-weight: 700;
                        color: var(--dark);
                        margin-bottom: 30px;
                    }
                    .form-group {
                        margin-bottom: 20px;
                    }
                    .form-label {
                        display: block;
                        margin-bottom: 8px;
                        font-weight: 500;
                        color: var(--dark);
                    }
                    .form-input {
                        width: 100%;
                        padding: 12px 16px;
                        border: 1px solid #e5e7eb;
                        border-radius: 8px;
                        font-size: 14px;
                        transition: all 0.2s;
                    }
                    .form-input:focus {
                        outline: none;
                        border-color: var(--primary);
                        box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.1);
                    }
                    .btn {
                        width: 100%;
                        padding: 14px;
                        background: var(--primary);
                        color: white;
                        border: none;
                        border-radius: 8px;
                        font-weight: 600;
                        font-size: 16px;
                        cursor: pointer;
                        transition: all 0.2s;
                    }
                    .btn:hover {
                        background: #4338ca;
                    }
                    .error {
                        background: #fee2e2;
                        color: #991b1b;
                        padding: 12px;
                        border-radius: 8px;
                        margin-bottom: 20px;
                        font-size: 14px;
                    }
                </style>
            </head>
            <body>
                <div class="login-box">
                    <h1 class="login-title">🔐 Admin Login</h1>
                    {% if error %}
                    <div class="error">{{ error }}</div>
                    {% endif %}
                    <form method="POST">
                        <div class="form-group">
                            <label class="form-label">Username</label>
                            <input type="text" name="username" class="form-input" required>
                        </div>
                        <div class="form-group">
                            <label class="form-label">Password</label>
                            <input type="password" name="password" class="form-input" required>
                        </div>
                        <button type="submit" class="btn">Login</button>
                    </form>
                </div>
            </body>
            </html>
            ''', error=error)
    
    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Admin Login | PrinterShop Pro</title>
        <style>
            :root {
                --primary: #4f46e5;
                --light: #f8fafc;
                --dark: #1f2937;
            }
            body {
                background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
                min-height: 100vh;
                display: flex;
                align-items: center;
                justify-content: center;
                font-family: 'Inter', sans-serif;
            }
            .login-box {
                background: white;
                padding: 40px;
                border-radius: 16px;
                box-shadow: 0 10px 25px rgba(0,0,0,0.1);
                width: 100%;
                max-width: 400px;
            }
            .login-title {
                text-align: center;
                font-size: 24px;
                font-weight: 700;
                color: var(--dark);
                margin-bottom: 30px;
            }
            .form-group {
                margin-bottom: 20px;
            }
            .form-label {
                display: block;
                margin-bottom: 8px;
                font-weight: 500;
                color: var(--dark);
            }
            .form-input {
                width: 100%;
                padding: 12px 16px;
                border: 1px solid #e5e7eb;
                border-radius: 8px;
                font-size: 14px;
                transition: all 0.2s;
            }
            .form-input:focus {
                outline: none;
                border-color: var(--primary);
                box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.1);
            }
            .btn {
                width: 100%;
                padding: 14px;
                background: var(--primary);
                color: white;
                border: none;
                border-radius: 8px;
                font-weight: 600;
                font-size: 16px;
                cursor: pointer;
                transition: all 0.2s;
            }
            .btn:hover {
                background: #4338ca;
            }
        </style>
    </head>
    <body>
        <div class="login-box">
            <h1 class="login-title">🔐 Admin Login</h1>
            <form method="POST">
                <div class="form-group">
                    <label class="form-label">Username</label>
                    <input type="text" name="username" class="form-input" required>
                </div>
                <div class="form-group">
                    <label class="form-label">Password</label>
                    <input type="password" name="password" class="form-input" required>
                </div>
                <button type="submit" class="btn">Login</button>
            </form>
        </div>
    </body>
    </html>
    ''')

@app.route('/admin/logout')
def admin_logout():
    """Admin logout"""
    session.pop('admin_logged_in', None)
    return redirect('/admin/login')

@app.route('/admin/dashboard')
@admin_login_required
def admin_dashboard():
    """Admin dashboard"""
    products = get_all_products()
    
    # Calculate inventory stats
    total_products = len(products)
    out_of_stock = sum(1 for p in products if p['stock'] == 0)
    low_stock = sum(1 for p in products if 0 < p['stock'] <= 5)
    in_stock = sum(1 for p in products if p['stock'] > 5)
    
    # Calculate inventory value
    total_value = sum(p.get('stock', 0) * p.get('price', 0) for p in products)
    potential_profit = sum(p.get('stock', 0) * (p.get('price', 0) - p.get('cost', 0)) for p in products)
    
    return render_template_string('''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Admin Dashboard | PrinterShop Pro</title>
    <style>
        :root {
            --primary: #4f46e5;
            --primary-light: #818cf8;
            --primary-dark: #4338ca;
            --secondary: #10b981;
            --secondary-dark: #0da271;
            --danger: #ef4444;
            --warning: #f59e0b;
            --light: #f8fafc;
            --dark: #1f2937;
            --gray: #6b7280;
            --gray-light: #e5e7eb;
            --gray-dark: #4b5563;
            --card-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
            --card-shadow-hover: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
        }
        
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
        }
        
        body {
            background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
            min-height: 100vh;
            color: var(--dark);
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 0 20px;
        }
        
        /* Admin Header */
        .admin-header {
            background: white;
            padding: 0 30px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
            position: sticky;
            top: 0;
            z-index: 100;
            backdrop-filter: blur(10px);
            background: rgba(255, 255, 255, 0.95);
        }
        
        .admin-header-content {
            display: flex;
            justify-content: space-between;
            align-items: center;
            height: 70px;
            max-width: 1400px;
            margin: 0 auto;
        }
        
        .admin-nav {
            display: flex;
            align-items: center;
            gap: 20px;
        }
        
        .admin-link {
            color: var(--gray-dark);
            text-decoration: none;
            font-weight: 500;
            padding: 8px 16px;
            border-radius: 8px;
            transition: all 0.2s;
            font-size: 14px;
            display: flex;
            align-items: center;
            gap: 6px;
        }
        
        .admin-link:hover {
            background: var(--light);
            color: var(--primary);
        }
        
        .admin-link.active {
            background: var(--primary);
            color: white;
        }
        
        .logout-btn {
            background: var(--danger);
            color: white;
            padding: 8px 16px;
            border-radius: 8px;
            text-decoration: none;
            font-weight: 500;
            border: none;
            cursor: pointer;
            font-size: 14px;
            display: flex;
            align-items: center;
            gap: 6px;
            transition: all 0.2s;
        }
        
        .logout-btn:hover {
            background: #dc2626;
        }
        
        /* Main Content */
        .admin-content {
            padding: 30px 0;
        }
        
        .page-header {
            margin-bottom: 30px;
        }
        
        .page-title {
            font-size: 32px;
            font-weight: 700;
            color: var(--dark);
            margin-bottom: 8px;
        }
        
        .page-subtitle {
            color: var(--gray);
            font-size: 16px;
        }
        
        /* Stats Grid */
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .stat-card {
            background: white;
            padding: 24px;
            border-radius: 16px;
            box-shadow: var(--card-shadow);
            border: 1px solid rgba(229, 231, 235, 0.5);
        }
        
        .stat-header {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            margin-bottom: 16px;
        }
        
        .stat-title {
            color: var(--gray);
            font-size: 14px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        
        .stat-icon {
            width: 44px;
            height: 44px;
            border-radius: 12px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 20px;
            color: white;
        }
        
        .stat-value {
            font-size: 32px;
            font-weight: 800;
            color: var(--dark);
            margin-bottom: 8px;
            line-height: 1;
        }
        
        .stat-trend {
            font-size: 14px;
            color: var(--gray);
        }
        
        /* Action Buttons */
        .action-buttons {
            display: flex;
            gap: 12px;
            margin-bottom: 30px;
            flex-wrap: wrap;
        }
        
        .action-btn {
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 12px 20px;
            border-radius: 8px;
            font-weight: 600;
            font-size: 14px;
            cursor: pointer;
            transition: all 0.2s;
            border: none;
            text-decoration: none;
        }
        
        .btn-primary {
            background: var(--primary);
            color: white;
        }
        
        .btn-primary:hover {
            background: var(--primary-dark);
            transform: translateY(-1px);
        }
        
        .btn-success {
            background: var(--secondary);
            color: white;
        }
        
        .btn-success:hover {
            background: var(--secondary-dark);
            transform: translateY(-1px);
        }
        
        .btn-warning {
            background: var(--warning);
            color: white;
        }
        
        .btn-warning:hover {
            background: #d97706;
            transform: translateY(-1px);
        }
        
        /* Products Table */
        .products-table {
            background: white;
            border-radius: 16px;
            box-shadow: var(--card-shadow);
            overflow: hidden;
            border: 1px solid rgba(229, 231, 235, 0.5);
        }
        
        .table-header {
            padding: 24px;
            border-bottom: 1px solid var(--gray-light);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .table-title {
            font-size: 18px;
            font-weight: 700;
            color: var(--dark);
        }
        
        .table-container {
            overflow-x: auto;
        }
        
        .table {
            width: 100%;
            border-collapse: collapse;
        }
        
        .table thead {
            background: var(--light);
        }
        
        .table th {
            padding: 16px 24px;
            text-align: left;
            font-size: 12px;
            font-weight: 600;
            color: var(--gray);
            text-transform: uppercase;
            letter-spacing: 0.5px;
            border-bottom: 2px solid var(--gray-light);
            white-space: nowrap;
        }
        
        .table td {
            padding: 16px 24px;
            border-bottom: 1px solid var(--gray-light);
            color: var(--dark);
            font-size: 14px;
            vertical-align: middle;
        }
        
        .table tbody tr:hover {
            background: var(--light);
        }
        
        .stock-badge {
            display: inline-block;
            padding: 6px 12px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 600;
            text-align: center;
            min-width: 80px;
        }
        
        .stock-high {
            background: #d1fae5;
            color: #065f46;
        }
        
        .stock-low {
            background: #fef3c7;
            color: #92400e;
        }
        
        .stock-out {
            background: #fee2e2;
            color: #991b1b;
        }
        
        .action-btns {
            display: flex;
            gap: 8px;
        }
        
        .btn-sm {
            padding: 6px 12px;
            border-radius: 6px;
            font-size: 12px;
            font-weight: 500;
            cursor: pointer;
            border: none;
            transition: all 0.2s;
            text-decoration: none;
            display: inline-flex;
            align-items: center;
            gap: 4px;
        }
        
        .btn-edit {
            background: #dbeafe;
            color: var(--primary);
        }
        
        .btn-edit:hover {
            background: #bfdbfe;
        }
        
        .btn-restock {
            background: #d1fae5;
            color: var(--secondary);
        }
        
        .btn-restock:hover {
            background: #a7f3d0;
        }
        
        .btn-delete {
            background: #fee2e2;
            color: var(--danger);
        }
        
        .btn-delete:hover {
            background: #fecaca;
        }
        
        /* Modal */
        .modal-overlay {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.5);
            z-index: 1000;
            display: none;
            backdrop-filter: blur(4px);
        }
        
        .modal-overlay.active {
            display: flex;
            align-items: center;
            justify-content: center;
        }
        
        .modal {
            background: white;
            border-radius: 16px;
            padding: 30px;
            width: 90%;
            max-width: 500px;
            max-height: 90vh;
            overflow-y: auto;
            box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1);
        }
        
        .modal-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 24px;
        }
        
        .modal-title {
            font-size: 20px;
            font-weight: 700;
            color: var(--dark);
        }
        
        .close-modal {
            background: none;
            border: none;
            font-size: 24px;
            color: var(--gray);
            cursor: pointer;
            padding: 4px;
            border-radius: 6px;
            transition: all 0.2s;
            line-height: 1;
        }
        
        .close-modal:hover {
            background: var(--light);
            color: var(--danger);
        }
        
        .form-group {
            margin-bottom: 20px;
        }
        
        .form-label {
            display: block;
            margin-bottom: 8px;
            font-weight: 500;
            color: var(--dark);
        }
        
        .form-input {
            width: 100%;
            padding: 12px 16px;
            border: 1px solid var(--gray-light);
            border-radius: 8px;
            font-size: 14px;
            transition: all 0.2s;
            background: white;
        }
        
        .form-input:focus {
            outline: none;
            border-color: var(--primary);
            box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.1);
        }
        
        .form-textarea {
            width: 100%;
            padding: 12px 16px;
            border: 1px solid var(--gray-light);
            border-radius: 8px;
            font-size: 14px;
            transition: all 0.2s;
            background: white;
            min-height: 100px;
            resize: vertical;
        }
        
        .form-textarea:focus {
            outline: none;
            border-color: var(--primary);
            box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.1);
        }
        
        .form-actions {
            display: flex;
            gap: 12px;
            margin-top: 24px;
        }
        
        /* Notification */
        .notification {
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 16px 24px;
            border-radius: 12px;
            color: white;
            font-weight: 600;
            z-index: 1100;
            display: none;
            animation: slideIn 0.3s cubic-bezier(0.4, 0, 0.2, 1);
            max-width: 400px;
            backdrop-filter: blur(10px);
            box-shadow: 0 10px 25px rgba(0,0,0,0.1);
        }
        
        .notification.success {
            background: rgba(16, 185, 129, 0.95);
            border-left: 4px solid #0da271;
        }
        
        .notification.error {
            background: rgba(239, 68, 68, 0.95);
            border-left: 4px solid #dc2626;
        }
        
        @keyframes slideIn {
            from {
                transform: translateX(100%);
                opacity: 0;
            }
            to {
                transform: translateX(0);
                opacity: 1;
            }
        }
        
        /* Footer */
        .footer {
            text-align: center;
            color: var(--gray);
            padding: 30px 20px;
            font-size: 14px;
            border-top: 1px solid var(--gray-light);
            margin-top: 40px;
            background: white;
        }
        
        /* Empty State */
        .empty-state {
            text-align: center;
            padding: 60px 20px;
            color: var(--gray);
        }
        
        .empty-state i {
            font-size: 48px;
            color: var(--gray-light);
            margin-bottom: 16px;
        }
    </style>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
</head>
<body>
    <!-- Admin Header -->
    <div class="admin-header">
        <div class="admin-header-content">
            <div>
                <span style="font-size: 20px; font-weight: 700; color: var(--primary);">Admin Panel</span>
                <span style="font-size: 12px; color: var(--gray); margin-left: 8px;">PrinterShop Pro</span>
            </div>
            
            <div class="admin-nav">
                <a href="/admin/dashboard" class="admin-link active">
                    <i class="fas fa-tachometer-alt"></i> Dashboard
                </a>
                <a href="/" class="admin-link">
                    <i class="fas fa-store"></i> View Shop
                </a>
                <button class="logout-btn" onclick="window.location.href='/admin/logout'">
                    <i class="fas fa-sign-out-alt"></i> Logout
                </button>
            </div>
        </div>
    </div>

    <div class="container">
        <div class="admin-content">
            <!-- Page Header -->
            <div class="page-header">
                <h1 class="page-title">Inventory Management</h1>
                <p class="page-subtitle">Manage products, stock levels, and inventory</p>
            </div>

            <!-- Stats -->
            <div class="stats-grid">
                <div class="stat-card">
                    <div class="stat-header">
                        <div class="stat-title">Total Products</div>
                        <div class="stat-icon" style="background: var(--primary);">
                            <i class="fas fa-boxes"></i>
                        </div>
                    </div>
                    <div class="stat-value">{{ total_products }}</div>
                    <div class="stat-trend">{{ in_stock }} in stock</div>
                </div>
                
                <div class="stat-card">
                    <div class="stat-header">
                        <div class="stat-title">Out of Stock</div>
                        <div class="stat-icon" style="background: var(--danger);">
                            <i class="fas fa-exclamation-triangle"></i>
                        </div>
                    </div>
                    <div class="stat-value">{{ out_of_stock }}</div>
                    <div class="stat-trend">Need restocking</div>
                </div>
                
                <div class="stat-card">
                    <div class="stat-header">
                        <div class="stat-title">Low Stock</div>
                        <div class="stat-icon" style="background: var(--warning);">
                            <i class="fas fa-exclamation-circle"></i>
                        </div>
                    </div>
                    <div class="stat-value">{{ low_stock }}</div>
                    <div class="stat-trend">&lt; 5 units remaining</div>
                </div>
                
                <div class="stat-card">
                    <div class="stat-header">
                        <div class="stat-title">Inventory Value</div>
                        <div class="stat-icon" style="background: var(--secondary);">
                            <i class="fas fa-dollar-sign"></i>
                        </div>
                    </div>
                    <div class="stat-value">${{ "%.2f"|format(total_value) }}</div>
                    <div class="stat-trend">${{ "%.2f"|format(potential_profit) }} potential profit</div>
                </div>
            </div>

            <!-- Action Buttons -->
            <div class="action-buttons">
                <button class="action-btn btn-primary" onclick="showAddProductModal()">
                    <i class="fas fa-plus-circle"></i> Add New Product
                </button>
                <button class="action-btn btn-success" onclick="showBulkRestockModal()">
                    <i class="fas fa-truck-loading"></i> Bulk Restock
                </button>
                <a href="/admin/export" class="action-btn btn-warning">
                    <i class="fas fa-file-export"></i> Export Inventory
                </a>
            </div>

            <!-- Products Table -->
            <div class="products-table">
                <div class="table-header">
                    <h3 class="table-title">All Products</h3>
                    <div style="color: var(--gray); font-size: 14px;">
                        {{ products|length }} products • Sorted by latest
                    </div>
                </div>
                
                <div class="table-container">
                    {% if products %}
                    <table class="table">
                        <thead>
                            <tr>
                                <th>ID</th>
                                <th>Product</th>
                                <th>Brand</th>
                                <th>Category</th>
                                <th>Price</th>
                                <th>Cost</th>
                                <th>Stock</th>
                                <th>Margin</th>
                                <th>Sales</th>
                                <th>Status</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for product in products %}
                            <tr>
                                <td style="font-family: 'SF Mono', monospace; font-weight: 600; color: var(--gray);">
                                    #{{ product.id }}
                                </td>
                                <td>
                                    <div style="font-weight: 600; color: var(--dark);">{{ product.name }}</div>
                                    <div style="font-size: 12px; color: var(--gray); margin-top: 4px;">
                                        {{ product.description[:50] }}...
                                    </div>
                                </td>
                                <td>{{ product.brand }}</td>
                                <td>{{ product.category }}</td>
                                <td style="font-weight: 700; color: var(--primary);">
                                    ${{ "%.2f"|format(product.price) }}
                                </td>
                                <td style="color: var(--gray);">
                                    ${{ "%.2f"|format(product.cost) }}
                                </td>
                                <td style="font-weight: 600;">
                                    {{ product.stock }} units
                                </td>
                                <td>
                                    <span style="background: {% if product.profit_margin > 0.3 %}#d1fae5{% elif product.profit_margin > 0.2 %}#fef3c7{% else %}#fee2e2{% endif %}; 
                                          color: {% if product.profit_margin > 0.3 %}#065f46{% elif product.profit_margin > 0.2 %}#92400e{% else %}#991b1b{% endif %};
                                          padding: 4px 8px; border-radius: 6px; font-size: 12px; font-weight: 600;">
                                        {{ "%.1f"|format(product.profit_margin * 100) }}%
                                    </span>
                                </td>
                                <td style="font-weight: 600; color: var(--secondary);">
                                    {{ product.sales_count }} sold
                                </td>
                                <td>
                                    <span class="stock-badge {% if product.stock > 10 %}stock-high{% elif product.stock > 0 %}stock-low{% else %}stock-out{% endif %}">
                                        {% if product.stock > 10 %}
                                            In Stock
                                        {% elif product.stock > 0 %}
                                            Low Stock
                                        {% else %}
                                            Out of Stock
                                        {% endif %}
                                    </span>
                                </td>
                                <td>
                                    <div class="action-btns">
                                        <button class="btn-sm btn-edit" onclick="showEditProductModal({{ product.id }})">
                                            <i class="fas fa-edit"></i> Edit
                                        </button>
                                        <button class="btn-sm btn-restock" onclick="showRestockModal({{ product.id }}, '{{ product.name }}')">
                                            <i class="fas fa-box"></i> Restock
                                        </button>
                                        <button class="btn-sm btn-delete" onclick="showDeleteModal({{ product.id }}, '{{ product.name }}')">
                                            <i class="fas fa-trash"></i> Delete
                                        </button>
                                    </div>
                                </td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                    {% else %}
                    <div class="empty-state">
                        <i class="fas fa-box-open"></i>
                        <h3>No Products Found</h3>
                        <p>Add your first product to get started</p>
                        <button class="action-btn btn-primary" onclick="showAddProductModal()" style="margin-top: 16px;">
                            <i class="fas fa-plus-circle"></i> Add First Product
                        </button>
                    </div>
                    {% endif %}
                </div>
            </div>
        </div>
    </div>

    <!-- Footer -->
    <div class="footer">
        <p>PrinterShop Pro Admin Panel • Secure inventory management system</p>
        <p style="margin-top: 10px; font-size: 12px; color: var(--gray);">
            <i class="fas fa-shield-alt"></i> Admin session active
        </p>
    </div>

    <!-- Add Product Modal -->
    <div class="modal-overlay" id="addProductModal">
        <div class="modal">
            <div class="modal-header">
                <h3 class="modal-title">Add New Product</h3>
                <button class="close-modal" onclick="hideAddProductModal()">×</button>
            </div>
            <form id="addProductForm" onsubmit="return addProduct(event)">
                <div class="form-group">
                    <label class="form-label">Product Name *</label>
                    <input type="text" class="form-input" name="name" required>
                </div>
                
                <div class="form-group">
                    <label class="form-label">Brand *</label>
                    <input type="text" class="form-input" name="brand" required>
                </div>
                
                <div class="form-group">
                    <label class="form-label">Category *</label>
                    <select class="form-input" name="category" required>
                        <option value="">Select Category</option>
                        <option value="Office">Office</option>
                        <option value="Professional">Professional</option>
                        <option value="Enterprise">Enterprise</option>
                        <option value="Home">Home</option>
                        <option value="Business">Business</option>
                        <option value="Small Office">Small Office</option>
                        <option value="Photography">Photography</option>
                        <option value="Budget">Budget</option>
                    </select>
                </div>
                
                <div class="form-group">
                    <label class="form-label">Description *</label>
                    <textarea class="form-textarea" name="description" required></textarea>
                </div>
                
                <div class="form-group">
                    <label class="form-label">Image URL *</label>
                    <input type="url" class="form-input" name="image_url" required 
                           placeholder="https://images.unsplash.com/photo-...">
                </div>
                
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px;">
                    <div class="form-group">
                        <label class="form-label">Price ($) *</label>
                        <input type="number" class="form-input" name="price" step="0.01" min="0" required>
                    </div>
                    
                    <div class="form-group">
                        <label class="form-label">Cost ($) *</label>
                        <input type="number" class="form-input" name="cost" step="0.01" min="0" required>
                    </div>
                </div>
                
                <div class="form-group">
                    <label class="form-label">Initial Stock *</label>
                    <input type="number" class="form-input" name="stock" min="0" required value="10">
                </div>
                
                <div class="form-actions">
                    <button type="button" class="action-btn" style="background: var(--gray-light); color: var(--gray-dark);" 
                            onclick="hideAddProductModal()">
                        Cancel
                    </button>
                    <button type="submit" class="action-btn btn-primary">
                        <i class="fas fa-plus-circle"></i> Add Product
                    </button>
                </div>
            </form>
        </div>
    </div>

    <!-- Edit Product Modal -->
    <div class="modal-overlay" id="editProductModal">
        <div class="modal">
            <div class="modal-header">
                <h3 class="modal-title">Edit Product</h3>
                <button class="close-modal" onclick="hideEditProductModal()">×</button>
            </div>
            <form id="editProductForm" onsubmit="return updateProduct(event)">
                <input type="hidden" id="editProductId" name="product_id">
                <div class="form-group">
                    <label class="form-label">Product Name *</label>
                    <input type="text" class="form-input" id="editProductName" name="name" required>
                </div>
                
                <div class="form-group">
                    <label class="form-label">Brand *</label>
                    <input type="text" class="form-input" id="editProductBrand" name="brand" required>
                </div>
                
                <div class="form-group">
                    <label class="form-label">Category *</label>
                    <select class="form-input" id="editProductCategory" name="category" required>
                        <option value="">Select Category</option>
                        <option value="Office">Office</option>
                        <option value="Professional">Professional</option>
                        <option value="Enterprise">Enterprise</option>
                        <option value="Home">Home</option>
                        <option value="Business">Business</option>
                        <option value="Small Office">Small Office</option>
                        <option value="Photography">Photography</option>
                        <option value="Budget">Budget</option>
                    </select>
                </div>
                
                <div class="form-group">
                    <label class="form-label">Description *</label>
                    <textarea class="form-textarea" id="editProductDescription" name="description" required></textarea>
                </div>
                
                <div class="form-group">
                    <label class="form-label">Image URL *</label>
                    <input type="url" class="form-input" id="editProductImageUrl" name="image_url" required>
                </div>
                
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px;">
                    <div class="form-group">
                        <label class="form-label">Price ($) *</label>
                        <input type="number" class="form-input" id="editProductPrice" name="price" step="0.01" min="0" required>
                    </div>
                    
                    <div class="form-group">
                        <label class="form-label">Cost ($) *</label>
                        <input type="number" class="form-input" id="editProductCost" name="cost" step="0.01" min="0" required>
                    </div>
                </div>
                
                <div class="form-group">
                    <label class="form-label">Current Stock</label>
                    <input type="number" class="form-input" id="editProductStock" name="stock" min="0" readonly 
                           style="background: var(--light);">
                </div>
                
                <div class="form-actions">
                    <button type="button" class="action-btn" style="background: var(--gray-light); color: var(--gray-dark);" 
                            onclick="hideEditProductModal()">
                        Cancel
                    </button>
                    <button type="submit" class="action-btn btn-primary">
                        <i class="fas fa-save"></i> Save Changes
                    </button>
                </div>
            </form>
        </div>
    </div>

    <!-- Restock Modal -->
    <div class="modal-overlay" id="restockModal">
        <div class="modal">
            <div class="modal-header">
                <h3 class="modal-title">Restock Product</h3>
                <button class="close-modal" onclick="hideRestockModal()">×</button>
            </div>
            <form id="restockForm" onsubmit="return restockProduct(event)">
                <input type="hidden" id="restockProductId" name="product_id">
                <div class="form-group">
                    <label class="form-label">Product</label>
                    <input type="text" class="form-input" id="restockProductName" readonly 
                           style="background: var(--light);">
                </div>
                
                <div class="form-group">
                    <label class="form-label">Current Stock</label>
                    <input type="number" class="form-input" id="restockCurrentStock" readonly 
                           style="background: var(--light);">
                </div>
                
                <div class="form-group">
                    <label class="form-label">Quantity to Add *</label>
                    <input type="number" class="form-input" name="quantity" min="1" required value="10">
                    <div style="font-size: 12px; color: var(--gray); margin-top: 4px;">
                        Enter the number of units to add to current stock
                    </div>
                </div>
                
                <div class="form-actions">
                    <button type="button" class="action-btn" style="background: var(--gray-light); color: var(--gray-dark);" 
                            onclick="hideRestockModal()">
                        Cancel
                    </button>
                    <button type="submit" class="action-btn btn-success">
                        <i class="fas fa-box"></i> Add to Stock
                    </button>
                </div>
            </form>
        </div>
    </div>

    <!-- Delete Modal -->
    <div class="modal-overlay" id="deleteModal">
        <div class="modal">
            <div class="modal-header">
                <h3 class="modal-title">Delete Product</h3>
                <button class="close-modal" onclick="hideDeleteModal()">×</button>
            </div>
            <div class="form-group">
                <p style="color: var(--gray); line-height: 1.6;">
                    Are you sure you want to delete <strong id="deleteProductName"></strong>?
                </p>
                <div style="background: #fee2e2; color: #991b1b; padding: 12px; border-radius: 8px; margin-top: 16px;">
                    <i class="fas fa-exclamation-triangle"></i>
                    <strong>Warning:</strong> This action cannot be undone. If the product has been ordered, 
                    you cannot delete it. Consider setting stock to 0 instead.
                </div>
            </div>
            
            <div class="form-actions">
                <button type="button" class="action-btn" style="background: var(--gray-light); color: var(--gray-dark);" 
                        onclick="hideDeleteModal()">
                    Cancel
                </button>
                <button type="button" class="action-btn btn-danger" onclick="deleteProduct()" 
                        style="background: var(--danger);">
                    <i class="fas fa-trash"></i> Delete Permanently
                </button>
            </div>
        </div>
    </div>

    <!-- Bulk Restock Modal -->
    <div class="modal-overlay" id="bulkRestockModal">
        <div class="modal">
            <div class="modal-header">
                <h3 class="modal-title">Bulk Restock</h3>
                <button class="close-modal" onclick="hideBulkRestockModal()">×</button>
            </div>
            <form id="bulkRestockForm" onsubmit="return bulkRestock(event)">
                <div class="form-group">
                    <label class="form-label">Select Products to Restock</label>
                    <div style="max-height: 300px; overflow-y: auto; border: 1px solid var(--gray-light); border-radius: 8px; padding: 12px;">
                        {% for product in products %}
                        <div style="display: flex; align-items: center; padding: 8px 0; border-bottom: 1px solid var(--gray-light);">
                            <input type="checkbox" id="product-{{ product.id }}" value="{{ product.id }}" 
                                   style="margin-right: 12px;">
                            <label for="product-{{ product.id }}" style="flex: 1; cursor: pointer;">
                                <div style="font-weight: 500;">{{ product.name }}</div>
                                <div style="font-size: 12px; color: var(--gray);">
                                    Current: {{ product.stock }} units • {{ product.category }}
                                </div>
                            </label>
                        </div>
                        {% endfor %}
                    </div>
                </div>
                
                <div class="form-group">
                    <label class="form-label">Quantity to Add *</label>
                    <input type="number" class="form-input" name="quantity" min="1" required value="10">
                    <div style="font-size: 12px; color: var(--gray); margin-top: 4px;">
                        Same quantity will be added to all selected products
                    </div>
                </div>
                
                <div class="form-actions">
                    <button type="button" class="action-btn" style="background: var(--gray-light); color: var(--gray-dark);" 
                            onclick="hideBulkRestockModal()">
                        Cancel
                    </button>
                    <button type="submit" class="action-btn btn-success">
                        <i class="fas fa-truck-loading"></i> Restock Selected
                    </button>
                </div>
            </form>
        </div>
    </div>

    <!-- Notification -->
    <div class="notification" id="notification"></div>

    <script>
        // Modal functions
        function showAddProductModal() {
            document.getElementById('addProductModal').classList.add('active');
        }
        
        function hideAddProductModal() {
            document.getElementById('addProductModal').classList.remove('active');
        }
        
        function showEditProductModal(productId) {
            // Fetch product data
            fetch(`/admin/api/product/${productId}`)
                .then(response => response.json())
                .then(product => {
                    if (product.error) {
                        showNotification(product.error, 'error');
                        return;
                    }
                    
                    document.getElementById('editProductId').value = product.id;
                    document.getElementById('editProductName').value = product.name;
                    document.getElementById('editProductBrand').value = product.brand;
                    document.getElementById('editProductCategory').value = product.category;
                    document.getElementById('editProductDescription').value = product.description;
                    document.getElementById('editProductImageUrl').value = product.image_url;
                    document.getElementById('editProductPrice').value = product.price;
                    document.getElementById('editProductCost').value = product.cost;
                    document.getElementById('editProductStock').value = product.stock;
                    
                    document.getElementById('editProductModal').classList.add('active');
                })
                .catch(error => {
                    showNotification('Error loading product data', 'error');
                });
        }
        
        function hideEditProductModal() {
            document.getElementById('editProductModal').classList.remove('active');
        }
        
        function showRestockModal(productId, productName) {
            // Get current stock
            fetch(`/admin/api/product/${productId}`)
                .then(response => response.json())
                .then(product => {
                    if (product.error) {
                        showNotification(product.error, 'error');
                        return;
                    }
                    
                    document.getElementById('restockProductId').value = product.id;
                    document.getElementById('restockProductName').value = product.name;
                    document.getElementById('restockCurrentStock').value = product.stock;
                    
                    document.getElementById('restockModal').classList.add('active');
                })
                .catch(error => {
                    showNotification('Error loading product data', 'error');
                });
        }
        
        function hideRestockModal() {
            document.getElementById('restockModal').classList.remove('active');
        }
        
        function showDeleteModal(productId, productName) {
            document.getElementById('deleteProductName').textContent = productName;
            document.getElementById('deleteModal').classList.add('active');
            // Store product ID in modal for deletion
            document.getElementById('deleteModal').dataset.productId = productId;
        }
        
        function hideDeleteModal() {
            document.getElementById('deleteModal').classList.remove('active');
        }
        
        function showBulkRestockModal() {
            document.getElementById('bulkRestockModal').classList.add('active');
        }
        
        function hideBulkRestockModal() {
            document.getElementById('bulkRestockModal').classList.remove('active');
        }
        
        // Close modals with Escape key
        document.addEventListener('keydown', (event) => {
            if (event.key === 'Escape') {
                hideAddProductModal();
                hideEditProductModal();
                hideRestockModal();
                hideDeleteModal();
                hideBulkRestockModal();
            }
        });
        
        // Close modals when clicking outside
        document.querySelectorAll('.modal-overlay').forEach(overlay => {
            overlay.addEventListener('click', (event) => {
                if (event.target === overlay) {
                    overlay.classList.remove('active');
                }
            });
        });
        
        // Form submissions
        function addProduct(event) {
            event.preventDefault();
            const form = event.target;
            const formData = new FormData(form);
            const data = Object.fromEntries(formData.entries());
            
            // Convert numbers
            data.price = parseFloat(data.price);
            data.cost = parseFloat(data.cost);
            data.stock = parseInt(data.stock);
            
            fetch('/admin/api/products/add', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data)
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    showNotification(data.message, 'success');
                    hideAddProductModal();
                    form.reset();
                    setTimeout(() => location.reload(), 1000);
                } else {
                    showNotification(data.message, 'error');
                }
            })
            .catch(error => {
                showNotification('Error adding product', 'error');
            });
        }
        
        function updateProduct(event) {
            event.preventDefault();
            const form = event.target;
            const formData = new FormData(form);
            const data = Object.fromEntries(formData.entries());
            
            // Convert numbers
            data.price = parseFloat(data.price);
            data.cost = parseFloat(data.cost);
            data.product_id = parseInt(data.product_id);
            
            fetch('/admin/api/products/update', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data)
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    showNotification(data.message, 'success');
                    hideEditProductModal();
                    setTimeout(() => location.reload(), 1000);
                } else {
                    showNotification(data.message, 'error');
                }
            })
            .catch(error => {
                showNotification('Error updating product', 'error');
            });
        }
        
        function restockProduct(event) {
            event.preventDefault();
            const form = event.target;
            const formData = new FormData(form);
            const data = Object.fromEntries(formData.entries());
            
            data.quantity = parseInt(data.quantity);
            data.product_id = parseInt(data.product_id);
            
            fetch('/admin/api/products/restock', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data)
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    showNotification(data.message, 'success');
                    hideRestockModal();
                    setTimeout(() => location.reload(), 1000);
                } else {
                    showNotification(data.message, 'error');
                }
            })
            .catch(error => {
                showNotification('Error restocking product', 'error');
            });
        }
        
        function deleteProduct() {
            const productId = document.getElementById('deleteModal').dataset.productId;
            
            fetch(`/admin/api/products/delete/${productId}`, {
                method: 'DELETE'
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    showNotification(data.message, 'success');
                    hideDeleteModal();
                    setTimeout(() => location.reload(), 1000);
                } else {
                    showNotification(data.message, 'error');
                }
            })
            .catch(error => {
                showNotification('Error deleting product', 'error');
            });
        }
        
        function bulkRestock(event) {
            event.preventDefault();
            const form = event.target;
            const formData = new FormData(form);
            const quantity = parseInt(formData.get('quantity'));
            
            // Get selected product IDs
            const selectedProducts = [];
            document.querySelectorAll('#bulkRestockModal input[type="checkbox"]:checked').forEach(checkbox => {
                selectedProducts.push(parseInt(checkbox.value));
            });
            
            if (selectedProducts.length === 0) {
                showNotification('Please select at least one product', 'error');
                return;
            }
            
            const data = {
                product_ids: selectedProducts,
                quantity: quantity
            };
            
            fetch('/admin/api/products/bulk-restock', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data)
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    showNotification(data.message, 'success');
                    hideBulkRestockModal();
                    setTimeout(() => location.reload(), 1000);
                } else {
                    showNotification(data.message, 'error');
                }
            })
            .catch(error => {
                showNotification('Error bulk restocking', 'error');
            });
        }
        
        function showNotification(message, type = 'success') {
            const notification = document.getElementById('notification');
            notification.textContent = message;
            notification.className = `notification ${type}`;
            notification.style.display = 'block';
            
            setTimeout(() => {
                notification.style.display = 'none';
            }, 3000);
        }
    </script>
</body>
</html>
''', products=products, total_products=total_products, out_of_stock=out_of_stock, 
    low_stock=low_stock, in_stock=in_stock, total_value=total_value, potential_profit=potential_profit)

@app.route('/admin/export')
@admin_login_required
def admin_export():
    """Export inventory data"""
    products = get_all_products()
    
    # Create CSV content
    import csv
    import io
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow(['ID', 'Name', 'Brand', 'Category', 'Price', 'Cost', 'Stock', 
                     'Margin %', 'Sales Count', 'Stock Value', 'Created At'])
    
    # Write data
    for product in products:
        writer.writerow([
            product['id'],
            product['name'],
            product['brand'],
            product['category'],
            product['price'],
            product['cost'],
            product['stock'],
            round(product.get('profit_margin', 0) * 100, 1),
            product.get('sales_count', 0),
            product.get('stock_value', 0),
            product['created_at']
        ])
    
    # Create response
    response = app.response_class(
        response=output.getvalue(),
        status=200,
        mimetype='text/csv'
    )
    response.headers.set('Content-Disposition', 'attachment', filename='inventory_export.csv')
    return response

# ========== ADMIN API ROUTES ==========
@app.route('/admin/api/products/add', methods=['POST'])
@admin_login_required
def api_add_product():
    """API endpoint to add new product"""
    data = request.get_json()
    
    required_fields = ['name', 'brand', 'price', 'cost', 'stock', 'category', 'description', 'image_url']
    for field in required_fields:
        if field not in data:
            return jsonify({'success': False, 'message': f'Missing required field: {field}'})
    
    success, message = add_product(
        name=data['name'],
        brand=data['brand'],
        price=float(data['price']),
        cost=float(data['cost']),
        stock=int(data['stock']),
        category=data['category'],
        description=data['description'],
        image_url=data['image_url']
    )
    
    return jsonify({'success': success, 'message': message})

@app.route('/admin/api/products/update', methods=['POST'])
@admin_login_required
def api_update_product():
    """API endpoint to update product"""
    data = request.get_json()
    
    if 'product_id' not in data:
        return jsonify({'success': False, 'message': 'Missing product_id'})
    
    product_id = data['product_id']
    update_data = {}
    
    # Only include fields that are provided
    if 'name' in data:
        update_data['name'] = data['name']
    if 'brand' in data:
        update_data['brand'] = data['brand']
    if 'price' in data:
        update_data['price'] = float(data['price'])
    if 'cost' in data:
        update_data['cost'] = float(data['cost'])
    if 'category' in data:
        update_data['category'] = data['category']
    if 'description' in data:
        update_data['description'] = data['description']
    if 'image_url' in data:
        update_data['image_url'] = data['image_url']
    
    success, message = update_product(product_id, **update_data)
    return jsonify({'success': success, 'message': message})

@app.route('/admin/api/products/restock', methods=['POST'])
@admin_login_required
def api_restock_product():
    """API endpoint to restock product"""
    data = request.get_json()
    
    if 'product_id' not in data or 'quantity' not in data:
        return jsonify({'success': False, 'message': 'Missing required fields'})
    
    success, message = restock_product(
        product_id=data['product_id'],
        quantity=int(data['quantity'])
    )
    
    return jsonify({'success': success, 'message': message})

@app.route('/admin/api/products/bulk-restock', methods=['POST'])
@admin_login_required
def api_bulk_restock():
    """API endpoint for bulk restocking"""
    data = request.get_json()
    
    if 'product_ids' not in data or 'quantity' not in data:
        return jsonify({'success': False, 'message': 'Missing required fields'})
    
    product_ids = data['product_ids']
    quantity = int(data['quantity'])
    results = []
    
    for product_id in product_ids:
        success, message = restock_product(product_id, quantity)
        results.append({'product_id': product_id, 'success': success, 'message': message})
    
    # Count successes
    success_count = sum(1 for r in results if r['success'])
    
    if success_count == len(product_ids):
        return jsonify({'success': True, 'message': f'Successfully restocked {success_count} products'})
    elif success_count > 0:
        return jsonify({'success': True, 'message': f'Partially restocked {success_count} of {len(product_ids)} products'})
    else:
        return jsonify({'success': False, 'message': 'Failed to restock any products'})

@app.route('/admin/api/products/delete/<int:product_id>', methods=['DELETE'])
@admin_login_required
def api_delete_product(product_id):
    """API endpoint to delete product"""
    success, message = delete_product(product_id)
    return jsonify({'success': success, 'message': message})

@app.route('/admin/api/product/<int:product_id>')
@admin_login_required
def api_get_product(product_id):
    """API endpoint to get product details"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM products WHERE id = ?', (product_id,))
    product = cursor.fetchone()
    conn.close()
    
    if product:
        return jsonify(dict(product))
    else:
        return jsonify({'error': 'Product not found'}), 404

# ========== ORIGINAL ROUTES ==========
@app.route('/')
def dashboard():
    """Main dashboard with analytics"""
    report = generate_sales_report()
    charts = generate_charts()
    cart_count = get_cart_count()
    cart_total = get_cart_total()
    
    return render_template_string('''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>PrinterShop Pro | Dashboard</title>
    <style>
        :root {
            --primary: #4f46e5;
            --primary-light: #818cf8;
            --primary-dark: #4338ca;
            --secondary: #10b981;
            --secondary-dark: #0da271;
            --danger: #ef4444;
            --warning: #f59e0b;
            --light: #f8fafc;
            --dark: #1f2937;
            --gray: #6b7280;
            --gray-light: #e5e7eb;
            --gray-dark: #4b5563;
            --card-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
            --card-shadow-hover: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
        }
        
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
        }
        
        body {
            background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
            min-height: 100vh;
            color: var(--dark);
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 0 20px;
        }
        
        /* Header */
        .header {
            background: white;
            padding: 0 30px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
            position: sticky;
            top: 0;
            z-index: 100;
            backdrop-filter: blur(10px);
            background: rgba(255, 255, 255, 0.95);
        }
        
        .header-content {
            display: flex;
            justify-content: space-between;
            align-items: center;
            height: 70px;
            max-width: 1400px;
            margin: 0 auto;
        }
        
        .logo {
            display: flex;
            align-items: center;
            gap: 12px;
            text-decoration: none;
            color: var(--dark);
        }
        
        .logo-icon {
            font-size: 28px;
        }
        
        .logo-text {
            font-size: 20px;
            font-weight: 700;
            color: var(--primary);
        }
        
        .logo-subtext {
            font-size: 10px;
            color: var(--gray);
            letter-spacing: 1px;
            text-transform: uppercase;
        }
        
        .nav-links {
            display: flex;
            align-items: center;
            gap: 20px;
        }
        
        .nav-link {
            color: var(--gray-dark);
            text-decoration: none;
            font-weight: 500;
            padding: 8px 16px;
            border-radius: 8px;
            transition: all 0.2s;
            font-size: 14px;
            display: flex;
            align-items: center;
            gap: 6px;
        }
        
        .nav-link:hover {
            background: var(--light);
            color: var(--primary);
        }
        
        .nav-link.active {
            background: var(--primary);
            color: white;
        }
        
        .cart-btn {
            background: var(--primary);
            color: white;
            padding: 8px 16px;
            border-radius: 8px;
            text-decoration: none;
            font-weight: 500;
            border: none;
            cursor: pointer;
            font-size: 14px;
            display: flex;
            align-items: center;
            gap: 6px;
            transition: all 0.2s;
        }
        
        .cart-btn:hover {
            background: var(--primary-dark);
        }
        
        .cart-count {
            background: var(--danger);
            color: white;
            padding: 2px 8px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: 600;
        }
        
        /* Dashboard Content */
        .dashboard-content {
            padding: 30px 0;
        }
        
        .page-header {
            margin-bottom: 30px;
        }
        
        .page-title {
            font-size: 32px;
            font-weight: 700;
            color: var(--dark);
            margin-bottom: 8px;
        }
        
        .page-subtitle {
            color: var(--gray);
            font-size: 16px;
        }
        
        /* Stats Grid */
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .stat-card {
            background: white;
            padding: 24px;
            border-radius: 16px;
            box-shadow: var(--card-shadow);
            border: 1px solid rgba(229, 231, 235, 0.5);
        }
        
        .stat-header {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            margin-bottom: 16px;
        }
        
        .stat-title {
            color: var(--gray);
            font-size: 14px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        
        .stat-icon {
            width: 44px;
            height: 44px;
            border-radius: 12px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 20px;
            color: white;
        }
        
        .stat-value {
            font-size: 32px;
            font-weight: 800;
            color: var(--dark);
            margin-bottom: 8px;
            line-height: 1;
        }
        
        .stat-trend {
            font-size: 14px;
            color: var(--gray);
        }
        
        .trend-up {
            color: var(--secondary);
        }
        
        .trend-down {
            color: var(--danger);
        }
        
        /* Charts Section */
        .charts-section {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin-bottom: 30px;
        }
        
        @media (max-width: 1024px) {
            .charts-section {
                grid-template-columns: 1fr;
            }
        }
        
        .chart-card {
            background: white;
            padding: 24px;
            border-radius: 16px;
            box-shadow: var(--card-shadow);
            border: 1px solid rgba(229, 231, 235, 0.5);
        }
        
        .chart-title {
            font-size: 18px;
            font-weight: 700;
            color: var(--dark);
            margin-bottom: 20px;
        }
        
        .chart-container {
            width: 100%;
            height: 300px;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        
        .chart-container img {
            max-width: 100%;
            max-height: 100%;
            object-fit: contain;
        }
        
        /* Tables Section */
        .tables-section {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin-bottom: 30px;
        }
        
        @media (max-width: 1024px) {
            .tables-section {
                grid-template-columns: 1fr;
            }
        }
        
        .table-card {
            background: white;
            border-radius: 16px;
            box-shadow: var(--card-shadow);
            overflow: hidden;
            border: 1px solid rgba(229, 231, 235, 0.5);
        }
        
        .table-header {
            padding: 24px;
            border-bottom: 1px solid var(--gray-light);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .table-title {
            font-size: 18px;
            font-weight: 700;
            color: var(--dark);
        }
        
        .table-container {
            overflow-x: auto;
        }
        
        .table {
            width: 100%;
            border-collapse: collapse;
        }
        
        .table thead {
            background: var(--light);
        }
        
        .table th {
            padding: 16px 24px;
            text-align: left;
            font-size: 12px;
            font-weight: 600;
            color: var(--gray);
            text-transform: uppercase;
            letter-spacing: 0.5px;
            border-bottom: 2px solid var(--gray-light);
            white-space: nowrap;
        }
        
        .table td {
            padding: 16px 24px;
            border-bottom: 1px solid var(--gray-light);
            color: var(--dark);
            font-size: 14px;
        }
        
        .table tbody tr:hover {
            background: var(--light);
        }
        
        /* Quick Actions */
        .quick-actions {
            display: flex;
            gap: 12px;
            margin-bottom: 30px;
            flex-wrap: wrap;
        }
        
        .action-btn {
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 12px 20px;
            border-radius: 8px;
            font-weight: 600;
            font-size: 14px;
            cursor: pointer;
            transition: all 0.2s;
            border: none;
            text-decoration: none;
        }
        
        .btn-primary {
            background: var(--primary);
            color: white;
        }
        
        .btn-primary:hover {
            background: var(--primary-dark);
            transform: translateY(-1px);
        }
        
        .btn-secondary {
            background: var(--gray-light);
            color: var(--gray-dark);
        }
        
        .btn-secondary:hover {
            background: var(--gray);
            color: white;
            transform: translateY(-1px);
        }
        
        /* Footer */
        .footer {
            text-align: center;
            color: var(--gray);
            padding: 30px 20px;
            font-size: 14px;
            border-top: 1px solid var(--gray-light);
            margin-top: 40px;
            background: white;
        }
    </style>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
</head>
<body>
    <!-- Header -->
    <div class="header">
        <div class="header-content">
            <a href="/" class="logo">
                <div class="logo-icon">🖨️</div>
                <div>
                    <div class="logo-text">PrinterShop Pro</div>
                    <div class="logo-subtext">ENTERPRISE</div>
                </div>
            </a>
            
            <div class="nav-links">
                <a href="/" class="nav-link active">
                    <i class="fas fa-chart-line"></i>
                    Dashboard
                </a>
                <a href="/shop" class="nav-link">
                    <i class="fas fa-store"></i>
                    Shop
                </a>
                <a href="/orders" class="nav-link">
                    <i class="fas fa-clipboard-list"></i>
                    Orders
                </a>
                <a href="/admin/dashboard" class="nav-link">
                    <i class="fas fa-cog"></i>
                    Admin
                </a>
                <button class="cart-btn" onclick="window.location.href='/shop'">
                    <i class="fas fa-shopping-cart"></i>
                    Cart
                    <span class="cart-count">{{ cart_count }}</span>
                </button>
            </div>
        </div>
    </div>

    <div class="container">
        <div class="dashboard-content">
            <!-- Page Header -->
            <div class="page-header">
                <h1 class="page-title">Business Dashboard</h1>
                <p class="page-subtitle">Real-time analytics and performance metrics</p>
            </div>

            <!-- Stats -->
            <div class="stats-grid">
                <div class="stat-card">
                    <div class="stat-header">
                        <div class="stat-title">Total Revenue</div>
                        <div class="stat-icon" style="background: var(--primary);">
                            <i class="fas fa-dollar-sign"></i>
                        </div>
                    </div>
                    <div class="stat-value">${{ "%.2f"|format(report.metrics.total_revenue) }}</div>
                    <div class="stat-trend">
                        <span class="{% if report.metrics.revenue_growth > 0 %}trend-up{% else %}trend-down{% endif %}">
                            <i class="fas fa-arrow-{% if report.metrics.revenue_growth > 0 %}up{% else %}down{% endif %}"></i>
                            {{ report.metrics.revenue_growth }}%
                        </span> from last week
                    </div>
                </div>
                
                <div class="stat-card">
                    <div class="stat-header">
                        <div class="stat-title">Total Orders</div>
                        <div class="stat-icon" style="background: var(--secondary);">
                            <i class="fas fa-shopping-bag"></i>
                        </div>
                    </div>
                    <div class="stat-value">{{ report.metrics.total_orders }}</div>
                    <div class="stat-trend">{{ report.metrics.today_orders }} orders today</div>
                </div>
                
                <div class="stat-card">
                    <div class="stat-header">
                        <div class="stat-title">Total Profit</div>
                        <div class="stat-icon" style="background: var(--warning);">
                            <i class="fas fa-chart-bar"></i>
                        </div>
                    </div>
                    <div class="stat-value">${{ "%.2f"|format(report.metrics.total_profit) }}</div>
                    <div class="stat-trend">{{ report.metrics.today_profit }} profit today</div>
                </div>
                
                <div class="stat-card">
                    <div class="stat-header">
                        <div class="stat-title">Avg Order Value</div>
                        <div class="stat-icon" style="background: var(--danger);">
                            <i class="fas fa-tag"></i>
                        </div>
                    </div>
                    <div class="stat-value">${{ "%.2f"|format(report.metrics.avg_order_value) }}</div>
                    <div class="stat-trend">{{ report.totals.orders or 0 }} orders processed</div>
                </div>
            </div>

            <!-- Charts -->
            <div class="charts-section">
                <div class="chart-card">
                    <h3 class="chart-title">Sales Trend</h3>
                    <div class="chart-container">
                        {% if charts.sales_trend %}
                        <img src="data:image/png;base64,{{ charts.sales_trend }}" alt="Sales Trend Chart">
                        {% else %}
                        <div style="color: var(--gray); text-align: center;">
                            <i class="fas fa-chart-line" style="font-size: 48px; margin-bottom: 16px;"></i>
                            <p>No sales data available</p>
                        </div>
                        {% endif %}
                    </div>
                </div>
                
                <div class="chart-card">
                    <h3 class="chart-title">Top Products</h3>
                    <div class="chart-container">
                        {% if charts.top_products %}
                        <img src="data:image/png;base64,{{ charts.top_products }}" alt="Top Products Chart">
                        {% else %}
                        <div style="color: var(--gray); text-align: center;">
                            <i class="fas fa-boxes" style="font-size: 48px; margin-bottom: 16px;"></i>
                            <p>No product sales data</p>
                        </div>
                        {% endif %}
                    </div>
                </div>
            </div>

            <!-- Quick Actions -->
            <div class="quick-actions">
                <a href="/shop" class="action-btn btn-primary">
                    <i class="fas fa-store"></i> Browse Products
                </a>
                <a href="/orders" class="action-btn btn-secondary">
                    <i class="fas fa-clipboard-list"></i> View Orders
                </a>
                <a href="/admin/dashboard" class="action-btn btn-secondary">
                    <i class="fas fa-cog"></i> Manage Inventory
                </a>
                <a href="/reset-demo" class="action-btn btn-secondary">
                    <i class="fas fa-redo"></i> Reset Demo Data
                </a>
            </div>

            <!-- Tables -->
            <div class="tables-section">
                <div class="table-card">
                    <div class="table-header">
                        <h3 class="table-title">Recent Orders</h3>
                        <a href="/orders" style="color: var(--primary); font-size: 14px; text-decoration: none;">
                            View All <i class="fas fa-arrow-right"></i>
                        </a>
                    </div>
                    <div class="table-container">
                        <table class="table">
                            <thead>
                                <tr>
                                    <th>Order #</th>
                                    <th>Customer</th>
                                    <th>Date</th>
                                    <th>Amount</th>
                                    <th>Profit</th>
                                </tr>
                            </thead>
                            <tbody>
                                {% for order in report.recent_orders %}
                                <tr>
                                    <td style="font-family: 'SF Mono', monospace; font-weight: 600; color: var(--primary);">
                                        {{ order.order_number }}
                                    </td>
                                    <td>{{ order.customer_name }}</td>
                                    <td>{{ order.order_date[:10] }}</td>
                                    <td style="font-weight: 700;">${{ "%.2f"|format(order.total_amount) }}</td>
                                    <td style="color: var(--secondary); font-weight: 600;">${{ "%.2f"|format(order.profit) }}</td>
                                </tr>
                                {% else %}
                                <tr>
                                    <td colspan="5" style="text-align: center; color: var(--gray); padding: 40px;">
                                        No recent orders
                                    </td>
                                </tr>
                                {% endfor %}
                            </tbody>
                        </table>
                    </div>
                </div>
                
                <div class="table-card">
                    <div class="table-header">
                        <h3 class="table-title">Top Products</h3>
                        <a href="/shop" style="color: var(--primary); font-size: 14px; text-decoration: none;">
                            View All <i class="fas fa-arrow-right"></i>
                        </a>
                    </div>
                    <div class="table-container">
                        <table class="table">
                            <thead>
                                <tr>
                                    <th>Product</th>
                                    <th>Brand</th>
                                    <th>Sales</th>
                                    <th>Revenue</th>
                                    <th>Margin</th>
                                </tr>
                            </thead>
                            <tbody>
                                {% for product in report.top_products[:5] %}
                                <tr>
                                    <td>
                                        <div style="font-weight: 600;">{{ product.name }}</div>
                                        <div style="font-size: 12px; color: var(--gray);">{{ product.category }}</div>
                                    </td>
                                    <td>{{ product.brand }}</td>
                                    <td style="font-weight: 600; color: var(--primary);">{{ product.sales_count }}</td>
                                    <td>${{ "%.2f"|format(product.revenue) }}</td>
                                    <td>
                                        <span style="background: {% if product.margin_percent > 30 %}#d1fae5{% elif product.margin_percent > 20 %}#fef3c7{% else %}#fee2e2{% endif %}; 
                                              color: {% if product.margin_percent > 30 %}#065f46{% elif product.margin_percent > 20 %}#92400e{% else %}#991b1b{% endif %};
                                              padding: 4px 8px; border-radius: 6px; font-size: 12px; font-weight: 600;">
                                            {{ product.margin_percent }}%
                                        </span>
                                    </td>
                                </tr>
                                {% else %}
                                <tr>
                                    <td colspan="5" style="text-align: center; color: var(--gray); padding: 40px;">
                                        No product sales data
                                    </td>
                                </tr>
                                {% endfor %}
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <!-- Footer -->
    <div class="footer">
        <p>PrinterShop Pro Business Intelligence Dashboard • Real-time analytics system</p>
        <p style="margin-top: 10px; font-size: 12px; color: var(--gray);">
            <i class="fas fa-sync-alt"></i> Data updates automatically
        </p>
    </div>
</body>
</html>
''', report=report, charts=charts, cart_count=cart_count, cart_total=cart_total)

@app.route('/shop')
def shop():
    """Product listing page"""
    products = get_all_products()
    cart_count = get_cart_count()
    cart = get_cart()
    
    return render_template_string('''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Shop | PrinterShop Pro</title>
    <style>
        :root {
            --primary: #4f46e5;
            --primary-light: #818cf8;
            --primary-dark: #4338ca;
            --secondary: #10b981;
            --secondary-dark: #0da271;
            --danger: #ef4444;
            --warning: #f59e0b;
            --light: #f8fafc;
            --dark: #1f2937;
            --gray: #6b7280;
            --gray-light: #e5e7eb;
            --gray-dark: #4b5563;
            --card-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
            --card-shadow-hover: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
        }
        
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
        }
        
        body {
            background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
            min-height: 100vh;
            color: var(--dark);
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 0 20px;
        }
        
        /* Header */
        .header {
            background: white;
            padding: 0 30px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
            position: sticky;
            top: 0;
            z-index: 100;
            backdrop-filter: blur(10px);
            background: rgba(255, 255, 255, 0.95);
        }
        
        .header-content {
            display: flex;
            justify-content: space-between;
            align-items: center;
            height: 70px;
            max-width: 1400px;
            margin: 0 auto;
        }
        
        .logo {
            display: flex;
            align-items: center;
            gap: 12px;
            text-decoration: none;
            color: var(--dark);
        }
        
        .logo-icon {
            font-size: 28px;
        }
        
        .logo-text {
            font-size: 20px;
            font-weight: 700;
            color: var(--primary);
        }
        
        .logo-subtext {
            font-size: 10px;
            color: var(--gray);
            letter-spacing: 1px;
            text-transform: uppercase;
        }
        
        .nav-links {
            display: flex;
            align-items: center;
            gap: 20px;
        }
        
        .nav-link {
            color: var(--gray-dark);
            text-decoration: none;
            font-weight: 500;
            padding: 8px 16px;
            border-radius: 8px;
            transition: all 0.2s;
            font-size: 14px;
            display: flex;
            align-items: center;
            gap: 6px;
        }
        
        .nav-link:hover {
            background: var(--light);
            color: var(--primary);
        }
        
        .nav-link.active {
            background: var(--primary);
            color: white;
        }
        
        .cart-btn {
            background: var(--primary);
            color: white;
            padding: 8px 16px;
            border-radius: 8px;
            text-decoration: none;
            font-weight: 500;
            border: none;
            cursor: pointer;
            font-size: 14px;
            display: flex;
            align-items: center;
            gap: 6px;
            transition: all 0.2s;
        }
        
        .cart-btn:hover {
            background: var(--primary-dark);
        }
        
        .cart-count {
            background: var(--danger);
            color: white;
            padding: 2px 8px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: 600;
        }
        
        /* Shop Content */
        .shop-content {
            padding: 30px 0;
        }
        
        .page-header {
            margin-bottom: 30px;
        }
        
        .page-title {
            font-size: 32px;
            font-weight: 700;
            color: var(--dark);
            margin-bottom: 8px;
        }
        
        .page-subtitle {
            color: var(--gray);
            font-size: 16px;
        }
        
        /* Filters */
        .filters {
            display: flex;
            gap: 12px;
            margin-bottom: 30px;
            flex-wrap: wrap;
        }
        
        .filter-select {
            padding: 10px 16px;
            border: 1px solid var(--gray-light);
            border-radius: 8px;
            font-size: 14px;
            background: white;
            color: var(--dark);
            min-width: 150px;
        }
        
        .filter-select:focus {
            outline: none;
            border-color: var(--primary);
        }
        
        /* Products Grid */
        .products-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
            gap: 24px;
            margin-bottom: 40px;
        }
        
        .product-card {
            background: white;
            border-radius: 16px;
            overflow: hidden;
            box-shadow: var(--card-shadow);
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
            border: 1px solid rgba(229, 231, 235, 0.5);
        }
        
        .product-card:hover {
            transform: translateY(-4px);
            box-shadow: var(--card-shadow-hover);
        }
        
        .product-image {
            width: 100%;
            height: 200px;
            object-fit: cover;
            background: var(--light);
        }
        
        .product-content {
            padding: 24px;
        }
        
        .product-brand {
            color: var(--primary);
            font-size: 12px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 8px;
        }
        
        .product-title {
            font-size: 18px;
            font-weight: 700;
            color: var(--dark);
            margin-bottom: 12px;
            line-height: 1.4;
        }
        
        .product-description {
            color: var(--gray);
            font-size: 14px;
            line-height: 1.5;
            margin-bottom: 20px;
        }
        
        .product-details {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 20px;
            padding-bottom: 20px;
            border-bottom: 1px solid var(--gray-light);
        }
        
        .product-price {
            font-size: 24px;
            font-weight: 800;
            color: var(--primary);
        }
        
        .product-stock {
            font-size: 12px;
            font-weight: 600;
            padding: 6px 12px;
            border-radius: 20px;
        }
        
        .stock-in {
            background: #d1fae5;
            color: #065f46;
        }
        
        .stock-low {
            background: #fef3c7;
            color: #92400e;
        }
        
        .stock-out {
            background: #fee2e2;
            color: #991b1b;
        }
        
        .product-actions {
            display: flex;
            gap: 8px;
        }
        
        .btn {
            flex: 1;
            padding: 12px;
            border-radius: 8px;
            font-weight: 600;
            font-size: 14px;
            cursor: pointer;
            transition: all 0.2s;
            border: none;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 6px;
        }
        
        .btn-primary {
            background: var(--primary);
            color: white;
        }
        
        .btn-primary:hover {
            background: var(--primary-dark);
        }
        
        .btn-secondary {
            background: var(--light);
            color: var(--dark);
        }
        
        .btn-secondary:hover {
            background: var(--gray-light);
        }
        
        .btn:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        
        /* Cart Sidebar */
        .cart-sidebar {
            position: fixed;
            top: 0;
            right: -400px;
            width: 400px;
            height: 100vh;
            background: white;
            box-shadow: -4px 0 20px rgba(0,0,0,0.1);
            transition: right 0.3s cubic-bezier(0.4, 0, 0.2, 1);
            z-index: 1000;
            display: flex;
            flex-direction: column;
        }
        
        .cart-sidebar.active {
            right: 0;
        }
        
        .cart-overlay {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0,0,0,0.5);
            z-index: 999;
            display: none;
            backdrop-filter: blur(4px);
        }
        
        .cart-overlay.active {
            display: block;
        }
        
        .cart-header {
            padding: 24px;
            border-bottom: 1px solid var(--gray-light);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .cart-title {
            font-size: 20px;
            font-weight: 700;
            color: var(--dark);
        }
        
        .close-cart {
            background: none;
            border: none;
            font-size: 24px;
            color: var(--gray);
            cursor: pointer;
            padding: 4px;
            border-radius: 6px;
            transition: all 0.2s;
        }
        
        .close-cart:hover {
            background: var(--light);
            color: var(--danger);
        }
        
        .cart-items {
            flex: 1;
            overflow-y: auto;
            padding: 20px;
        }
        
        .cart-item {
            display: flex;
            gap: 16px;
            padding: 16px;
            border-bottom: 1px solid var(--gray-light);
        }
        
        .cart-item:last-child {
            border-bottom: none;
        }
        
        .cart-item-image {
            width: 80px;
            height: 80px;
            object-fit: cover;
            border-radius: 8px;
            background: var(--light);
        }
        
        .cart-item-details {
            flex: 1;
        }
        
        .cart-item-title {
            font-size: 16px;
            font-weight: 600;
            color: var(--dark);
            margin-bottom: 8px;
        }
        
        .cart-item-price {
            font-size: 18px;
            font-weight: 700;
            color: var(--primary);
            margin-bottom: 8px;
        }
        
        .cart-item-controls {
            display: flex;
            align-items: center;
            gap: 12px;
        }
        
        .quantity-btn {
            width: 32px;
            height: 32px;
            border-radius: 6px;
            border: 1px solid var(--gray-light);
            background: white;
            color: var(--dark);
            font-size: 16px;
            cursor: pointer;
            transition: all 0.2s;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        
        .quantity-btn:hover {
            background: var(--light);
            border-color: var(--primary);
        }
        
        .cart-item-quantity {
            font-weight: 600;
            min-width: 30px;
            text-align: center;
        }
        
        .remove-item {
            background: none;
            border: none;
            color: var(--danger);
            cursor: pointer;
            padding: 4px;
            border-radius: 4px;
            transition: all 0.2s;
        }
        
        .remove-item:hover {
            background: #fee2e2;
        }
        
        .cart-footer {
            padding: 24px;
            border-top: 1px solid var(--gray-light);
            background: var(--light);
        }
        
        .cart-total {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 20px;
        }
        
        .total-label {
            font-size: 16px;
            color: var(--gray);
        }
        
        .total-amount {
            font-size: 24px;
            font-weight: 800;
            color: var(--primary);
        }
        
        .checkout-btn {
            width: 100%;
            padding: 16px;
            background: var(--primary);
            color: white;
            border: none;
            border-radius: 8px;
            font-weight: 600;
            font-size: 16px;
            cursor: pointer;
            transition: all 0.2s;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
        }
        
        .checkout-btn:hover {
            background: var(--primary-dark);
        }
        
        .checkout-btn:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        
        /* Empty State */
        .empty-state {
            text-align: center;
            padding: 60px 20px;
            color: var(--gray);
        }
        
        .empty-state i {
            font-size: 48px;
            color: var(--gray-light);
            margin-bottom: 16px;
        }
        
        /* Notification */
        .notification {
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 16px 24px;
            border-radius: 12px;
            color: white;
            font-weight: 600;
            z-index: 1100;
            display: none;
            animation: slideIn 0.3s cubic-bezier(0.4, 0, 0.2, 1);
            max-width: 400px;
            backdrop-filter: blur(10px);
            box-shadow: 0 10px 25px rgba(0,0,0,0.1);
        }
        
        .notification.success {
            background: rgba(16, 185, 129, 0.95);
            border-left: 4px solid #0da271;
        }
        
        .notification.error {
            background: rgba(239, 68, 68, 0.95);
            border-left: 4px solid #dc2626;
        }
        
        @keyframes slideIn {
            from {
                transform: translateX(100%);
                opacity: 0;
            }
            to {
                transform: translateX(0);
                opacity: 1;
            }
        }
        
        /* Footer */
        .footer {
            text-align: center;
            color: var(--gray);
            padding: 30px 20px;
            font-size: 14px;
            border-top: 1px solid var(--gray-light);
            margin-top: 40px;
            background: white;
        }
    </style>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
</head>
<body>
    <!-- Header -->
    <div class="header">
        <div class="header-content">
            <a href="/" class="logo">
                <div class="logo-icon">🖨️</div>
                <div>
                    <div class="logo-text">PrinterShop Pro</div>
                    <div class="logo-subtext">ENTERPRISE</div>
                </div>
            </a>
            
            <div class="nav-links">
                <a href="/" class="nav-link">
                    <i class="fas fa-chart-line"></i>
                    Dashboard
                </a>
                <a href="/shop" class="nav-link active">
                    <i class="fas fa-store"></i>
                    Shop
                </a>
                <a href="/orders" class="nav-link">
                    <i class="fas fa-clipboard-list"></i>
                    Orders
                </a>
                <a href="/admin/dashboard" class="nav-link">
                    <i class="fas fa-cog"></i>
                    Admin
                </a>
                <button class="cart-btn" onclick="toggleCart()">
                    <i class="fas fa-shopping-cart"></i>
                    Cart
                    <span class="cart-count">{{ cart_count }}</span>
                </button>
            </div>
        </div>
    </div>

    <!-- Cart Sidebar -->
    <div class="cart-overlay" id="cartOverlay" onclick="toggleCart()"></div>
    <div class="cart-sidebar" id="cartSidebar">
        <div class="cart-header">
            <h3 class="cart-title">Shopping Cart</h3>
            <button class="close-cart" onclick="toggleCart()">×</button>
        </div>
        
        <div class="cart-items" id="cartItems">
            {% if cart %}
                {% for item in cart %}
                <div class="cart-item" data-id="{{ item.product_id }}">
                    <img src="{{ products|selectattr('id', 'equalto', item.product_id)|first|attr('image_url') }}" 
                         alt="{{ item.name }}" class="cart-item-image">
                    <div class="cart-item-details">
                        <h4 class="cart-item-title">{{ item.name }}</h4>
                        <div class="cart-item-price">${{ "%.2f"|format(item.price) }}</div>
                        <div class="cart-item-controls">
                            <button class="quantity-btn" onclick="updateCart({{ item.product_id }}, 'decrease')">-</button>
                            <span class="cart-item-quantity">{{ item.quantity }}</span>
                            <button class="quantity-btn" onclick="updateCart({{ item.product_id }}, 'increase')">+</button>
                            <button class="remove-item" onclick="removeFromCart({{ item.product_id }})">
                                <i class="fas fa-trash"></i>
                            </button>
                        </div>
                    </div>
                </div>
                {% endfor %}
            {% else %}
                <div class="empty-state">
                    <i class="fas fa-shopping-cart"></i>
                    <h3>Your cart is empty</h3>
                    <p>Add some products to get started</p>
                </div>
            {% endif %}
        </div>
        
        <div class="cart-footer">
            <div class="cart-total">
                <span class="total-label">Total:</span>
                <span class="total-amount">${{ "%.2f"|format(get_cart_total()) }}</span>
            </div>
            <button class="checkout-btn" onclick="checkout()" {% if not cart %}disabled{% endif %}>
                <i class="fas fa-credit-card"></i>
                Proceed to Checkout (${{ "%.2f"|format(get_cart_total()) }})
            </button>
        </div>
    </div>

    <div class="container">
        <div class="shop-content">
            <!-- Page Header -->
            <div class="page-header">
                <h1 class="page-title">Premium Printers</h1>
                <p class="page-subtitle">Professional printers for every need and budget</p>
            </div>

            <!-- Filters -->
            <div class="filters">
                <select class="filter-select" onchange="filterProducts()" id="categoryFilter">
                    <option value="">All Categories</option>
                    <option value="Office">Office</option>
                    <option value="Professional">Professional</option>
                    <option value="Enterprise">Enterprise</option>
                    <option value="Home">Home</option>
                    <option value="Business">Business</option>
                    <option value="Small Office">Small Office</option>
                    <option value="Photography">Photography</option>
                    <option value="Budget">Budget</option>
                </select>
                
                <select class="filter-select" onchange="filterProducts()" id="brandFilter">
                    <option value="">All Brands</option>
                    <option value="HP">HP</option>
                    <option value="Epson">Epson</option>
                    <option value="Canon">Canon</option>
                    <option value="Brother">Brother</option>
                </select>
                
                <select class="filter-select" onchange="filterProducts()" id="sortFilter">
                    <option value="">Sort By</option>
                    <option value="price_asc">Price: Low to High</option>
                    <option value="price_desc">Price: High to Low</option>
                    <option value="name_asc">Name: A to Z</option>
                    <option value="name_desc">Name: Z to A</option>
                </select>
            </div>

            <!-- Products Grid -->
            <div class="products-grid" id="productsGrid">
                {% for product in products %}
                <div class="product-card" data-category="{{ product.category }}" data-brand="{{ product.brand }}" 
                     data-price="{{ product.price }}" data-name="{{ product.name|lower }}">
                    <img src="{{ product.image_url }}" alt="{{ product.name }}" class="product-image">
                    
                    <div class="product-content">
                        <div class="product-brand">{{ product.brand }}</div>
                        <h3 class="product-title">{{ product.name }}</h3>
                        <p class="product-description">{{ product.description }}</p>
                        
                        <div class="product-details">
                            <div class="product-price">${{ "%.2f"|format(product.price) }}</div>
                            <div class="product-stock {% if product.stock > 10 %}stock-in{% elif product.stock > 0 %}stock-low{% else %}stock-out{% endif %}">
                                {% if product.stock > 10 %}
                                    In Stock
                                {% elif product.stock > 0 %}
                                    Low Stock ({{ product.stock }} left)
                                {% else %}
                                    Out of Stock
                                {% endif %}
                            </div>
                        </div>
                        
                        <div class="product-actions">
                            {% if product.stock > 0 %}
                            <button class="btn btn-primary" onclick="addToCart({{ product.id }})">
                                <i class="fas fa-cart-plus"></i>
                                Add to Cart
                            </button>
                            {% else %}
                            <button class="btn btn-primary" disabled>
                                <i class="fas fa-times"></i>
                                Out of Stock
                            </button>
                            {% endif %}
                        </div>
                    </div>
                </div>
                {% else %}
                <div class="empty-state" style="grid-column: 1 / -1;">
                    <i class="fas fa-box-open"></i>
                    <h3>No Products Available</h3>
                    <p>Check back soon for new arrivals</p>
                </div>
                {% endfor %}
            </div>
        </div>
    </div>

    <!-- Footer -->
    <div class="footer">
        <p>PrinterShop Pro • Premium printing solutions for businesses and professionals</p>
        <p style="margin-top: 10px; font-size: 12px; color: var(--gray);">
            <i class="fas fa-shipping-fast"></i> Free shipping on orders over $300
        </p>
    </div>

    <!-- Notification -->
    <div class="notification" id="notification"></div>

    <script>
        // Cart functions
        function toggleCart() {
            const sidebar = document.getElementById('cartSidebar');
            const overlay = document.getElementById('cartOverlay');
            sidebar.classList.toggle('active');
            overlay.classList.toggle('active');
        }
        
        function addToCart(productId) {
            fetch(`/api/cart/add/${productId}`, {
                method: 'POST'
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    showNotification(data.message, 'success');
                    updateCartDisplay();
                } else {
                    showNotification(data.message, 'error');
                }
            })
            .catch(error => {
                showNotification('Error adding to cart', 'error');
            });
        }
        
        function updateCart(productId, action) {
            const quantity = action === 'increase' ? 1 : -1;
            
            fetch(`/api/cart/update/${productId}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ quantity: quantity })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    updateCartDisplay();
                } else {
                    showNotification(data.message, 'error');
                }
            })
            .catch(error => {
                showNotification('Error updating cart', 'error');
            });
        }
        
        function removeFromCart(productId) {
            if (!confirm('Remove this item from cart?')) return;
            
            fetch(`/api/cart/remove/${productId}`, {
                method: 'DELETE'
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    showNotification(data.message, 'success');
                    updateCartDisplay();
                } else {
                    showNotification(data.message, 'error');
                }
            })
            .catch(error => {
                showNotification('Error removing from cart', 'error');
            });
        }
        
        function updateCartDisplay() {
            // Reload the page to update cart count and items
            setTimeout(() => location.reload(), 500);
        }
        
        function checkout() {
            window.location.href = '/checkout';
        }
        
        // Filter functions
        function filterProducts() {
            const category = document.getElementById('categoryFilter').value;
            const brand = document.getElementById('brandFilter').value;
            const sort = document.getElementById('sortFilter').value;
            
            const products = document.querySelectorAll('.product-card');
            
            products.forEach(product => {
                let show = true;
                
                if (category && product.dataset.category !== category) {
                    show = false;
                }
                
                if (brand && product.dataset.brand !== brand) {
                    show = false;
                }
                
                product.style.display = show ? 'block' : 'none';
            });
            
            // Sort products
            if (sort) {
                const grid = document.getElementById('productsGrid');
                const productArray = Array.from(products);
                
                productArray.sort((a, b) => {
                    switch(sort) {
                        case 'price_asc':
                            return parseFloat(a.dataset.price) - parseFloat(b.dataset.price);
                        case 'price_desc':
                            return parseFloat(b.dataset.price) - parseFloat(a.dataset.price);
                        case 'name_asc':
                            return a.dataset.name.localeCompare(b.dataset.name);
                        case 'name_desc':
                            return b.dataset.name.localeCompare(a.dataset.name);
                        default:
                            return 0;
                    }
                });
                
                // Reappend sorted products
                productArray.forEach(product => {
                    grid.appendChild(product);
                });
            }
        }
        
        function showNotification(message, type = 'success') {
            const notification = document.getElementById('notification');
            notification.textContent = message;
            notification.className = `notification ${type}`;
            notification.style.display = 'block';
            
            setTimeout(() => {
                notification.style.display = 'none';
            }, 3000);
        }
    </script>
</body>
</html>
''', products=products, cart_count=cart_count, cart=cart, get_cart_total=get_cart_total)

@app.route('/orders')
def orders():
    """Order history page"""
    report = generate_sales_report()
    cart_count = get_cart_count()
    
    return render_template_string('''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Orders | PrinterShop Pro</title>
    <style>
        :root {
            --primary: #4f46e5;
            --primary-light: #818cf8;
            --primary-dark: #4338ca;
            --secondary: #10b981;
            --secondary-dark: #0da271;
            --danger: #ef4444;
            --warning: #f59e0b;
            --light: #f8fafc;
            --dark: #1f2937;
            --gray: #6b7280;
            --gray-light: #e5e7eb;
            --gray-dark: #4b5563;
            --card-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
        }
        
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
        }
        
        body {
            background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
            min-height: 100vh;
            color: var(--dark);
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 0 20px;
        }
        
        /* Header */
        .header {
            background: white;
            padding: 0 30px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
            position: sticky;
            top: 0;
            z-index: 100;
            backdrop-filter: blur(10px);
            background: rgba(255, 255, 255, 0.95);
        }
        
        .header-content {
            display: flex;
            justify-content: space-between;
            align-items: center;
            height: 70px;
            max-width: 1400px;
            margin: 0 auto;
        }
        
        .logo {
            display: flex;
            align-items: center;
            gap: 12px;
            text-decoration: none;
            color: var(--dark);
        }
        
        .logo-icon {
            font-size: 28px;
        }
        
        .logo-text {
            font-size: 20px;
            font-weight: 700;
            color: var(--primary);
        }
        
        .logo-subtext {
            font-size: 10px;
            color: var(--gray);
            letter-spacing: 1px;
            text-transform: uppercase;
        }
        
        .nav-links {
            display: flex;
            align-items: center;
            gap: 20px;
        }
        
        .nav-link {
            color: var(--gray-dark);
            text-decoration: none;
            font-weight: 500;
            padding: 8px 16px;
            border-radius: 8px;
            transition: all 0.2s;
            font-size: 14px;
            display: flex;
            align-items: center;
            gap: 6px;
        }
        
        .nav-link:hover {
            background: var(--light);
            color: var(--primary);
        }
        
        .nav-link.active {
            background: var(--primary);
            color: white;
        }
        
        .cart-btn {
            background: var(--primary);
            color: white;
            padding: 8px 16px;
            border-radius: 8px;
            text-decoration: none;
            font-weight: 500;
            border: none;
            cursor: pointer;
            font-size: 14px;
            display: flex;
            align-items: center;
            gap: 6px;
            transition: all 0.2s;
        }
        
        .cart-btn:hover {
            background: var(--primary-dark);
        }
        
        .cart-count {
            background: var(--danger);
            color: white;
            padding: 2px 8px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: 600;
        }
        
        /* Orders Content */
        .orders-content {
            padding: 30px 0;
        }
        
        .page-header {
            margin-bottom: 30px;
        }
        
        .page-title {
            font-size: 32px;
            font-weight: 700;
            color: var(--dark);
            margin-bottom: 8px;
        }
        
        .page-subtitle {
            color: var(--gray);
            font-size: 16px;
        }
        
        /* Orders Table */
        .orders-table {
            background: white;
            border-radius: 16px;
            box-shadow: var(--card-shadow);
            overflow: hidden;
            border: 1px solid rgba(229, 231, 235, 0.5);
        }
        
        .table-header {
            padding: 24px;
            border-bottom: 1px solid var(--gray-light);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .table-title {
            font-size: 18px;
            font-weight: 700;
            color: var(--dark);
        }
        
        .table-container {
            overflow-x: auto;
        }
        
        .table {
            width: 100%;
            border-collapse: collapse;
        }
        
        .table thead {
            background: var(--light);
        }
        
        .table th {
            padding: 16px 24px;
            text-align: left;
            font-size: 12px;
            font-weight: 600;
            color: var(--gray);
            text-transform: uppercase;
            letter-spacing: 0.5px;
            border-bottom: 2px solid var(--gray-light);
            white-space: nowrap;
        }
        
        .table td {
            padding: 16px 24px;
            border-bottom: 1px solid var(--gray-light);
            color: var(--dark);
            font-size: 14px;
        }
        
        .table tbody tr:hover {
            background: var(--light);
        }
        
        .status-badge {
            display: inline-block;
            padding: 6px 12px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 600;
            text-align: center;
            min-width: 100px;
        }
        
        .status-completed {
            background: #d1fae5;
            color: #065f46;
        }
        
        .status-processing {
            background: #dbeafe;
            color: #1e40af;
        }
        
        .status-pending {
            background: #fef3c7;
            color: #92400e;
        }
        
        .status-cancelled {
            background: #fee2e2;
            color: #991b1b;
        }
        
        /* Footer */
        .footer {
            text-align: center;
            color: var(--gray);
            padding: 30px 20px;
            font-size: 14px;
            border-top: 1px solid var(--gray-light);
            margin-top: 40px;
            background: white;
        }
        
        /* Empty State */
        .empty-state {
            text-align: center;
            padding: 60px 20px;
            color: var(--gray);
        }
        
        .empty-state i {
            font-size: 48px;
            color: var(--gray-light);
            margin-bottom: 16px;
        }
    </style>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
</head>
<body>
    <!-- Header -->
    <div class="header">
        <div class="header-content">
            <a href="/" class="logo">
                <div class="logo-icon">🖨️</div>
                <div>
                    <div class="logo-text">PrinterShop Pro</div>
                    <div class="logo-subtext">ENTERPRISE</div>
                </div>
            </a>
            
            <div class="nav-links">
                <a href="/" class="nav-link">
                    <i class="fas fa-chart-line"></i>
                    Dashboard
                </a>
                <a href="/shop" class="nav-link">
                    <i class="fas fa-store"></i>
                    Shop
                </a>
                <a href="/orders" class="nav-link active">
                    <i class="fas fa-clipboard-list"></i>
                    Orders
                </a>
                <a href="/admin/dashboard" class="nav-link">
                    <i class="fas fa-cog"></i>
                    Admin
                </a>
                <button class="cart-btn" onclick="window.location.href='/shop'">
                    <i class="fas fa-shopping-cart"></i>
                    Cart
                    <span class="cart-count">{{ cart_count }}</span>
                </button>
            </div>
        </div>
    </div>

    <div class="container">
        <div class="orders-content">
            <!-- Page Header -->
            <div class="page-header">
                <h1 class="page-title">Order History</h1>
                <p class="page-subtitle">Track and manage all your orders in one place</p>
            </div>

            <!-- Orders Table -->
            <div class="orders-table">
                <div class="table-header">
                    <h3 class="table-title">Recent Orders</h3>
                    <div style="color: var(--gray); font-size: 14px;">
                        {{ report.recent_orders|length }} orders • Last 30 days
                    </div>
                </div>
                
                <div class="table-container">
                    {% if report.recent_orders %}
                    <table class="table">
                        <thead>
                            <tr>
                                <th>Order #</th>
                                <th>Customer</th>
                                <th>Date</th>
                                <th>Items</th>
                                <th>Amount</th>
                                <th>Profit</th>
                                <th>Payment</th>
                                <th>Status</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for order in report.recent_orders %}
                            <tr>
                                <td style="font-family: 'SF Mono', monospace; font-weight: 600; color: var(--primary);">
                                    {{ order.order_number }}
                                </td>
                                <td>
                                    <div style="font-weight: 600;">{{ order.customer_name }}</div>
                                    <div style="font-size: 12px; color: var(--gray);">{{ order.order_date[:10] }}</div>
                                </td>
                                <td>{{ order.order_date[:16] }}</td>
                                <td style="font-weight: 600; color: var(--secondary);">
                                    {{ order.items_count }} items
                                </td>
                                <td style="font-weight: 700; color: var(--primary);">
                                    ${{ "%.2f"|format(order.total_amount) }}
                                </td>
                                <td style="color: var(--secondary); font-weight: 600;">
                                    ${{ "%.2f"|format(order.profit) }}
                                </td>
                                <td>{{ order.payment_method or 'Credit Card' }}</td>
                                <td>
                                    <span class="status-badge status-{{ order.status|lower }}">
                                        {{ order.status }}
                                    </span>
                                </td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                    {% else %}
                    <div class="empty-state">
                        <i class="fas fa-clipboard-list"></i>
                        <h3>No Orders Found</h3>
                        <p>Your order history will appear here</p>
                        <a href="/shop" style="display: inline-block; margin-top: 16px; padding: 12px 24px; background: var(--primary); color: white; text-decoration: none; border-radius: 8px; font-weight: 600;">
                            <i class="fas fa-store"></i> Start Shopping
                        </a>
                    </div>
                    {% endif %}
                </div>
            </div>
        </div>
    </div>

    <!-- Footer -->
    <div class="footer">
        <p>PrinterShop Pro • Order management system</p>
        <p style="margin-top: 10px; font-size: 12px; color: var(--gray);">
            <i class="fas fa-history"></i> Showing last 10 orders
        </p>
    </div>
</body>
</html>
''', report=report, cart_count=cart_count)

@app.route('/checkout')
def checkout():
    """Checkout page"""
    cart = get_cart()
    cart_total = get_cart_total()
    cart_count = get_cart_count()
    
    if not cart:
        return redirect('/shop')
    
    return render_template_string('''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Checkout | PrinterShop Pro</title>
    <style>
        :root {
            --primary: #4f46e5;
            --primary-light: #818cf8;
            --primary-dark: #4338ca;
            --secondary: #10b981;
            --secondary-dark: #0da271;
            --danger: #ef4444;
            --warning: #f59e0b;
            --light: #f8fafc;
            --dark: #1f2937;
            --gray: #6b7280;
            --gray-light: #e5e7eb;
            --gray-dark: #4b5563;
            --card-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
        }
        
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
        }
        
        body {
            background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
            min-height: 100vh;
            color: var(--dark);
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 0 20px;
        }
        
        /* Header */
        .header {
            background: white;
            padding: 0 30px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
            position: sticky;
            top: 0;
            z-index: 100;
            backdrop-filter: blur(10px);
            background: rgba(255, 255, 255, 0.95);
        }
        
        .header-content {
            display: flex;
            justify-content: space-between;
            align-items: center;
            height: 70px;
            max-width: 1400px;
            margin: 0 auto;
        }
        
        .logo {
            display: flex;
            align-items: center;
            gap: 12px;
            text-decoration: none;
            color: var(--dark);
        }
        
        .logo-icon {
            font-size: 28px;
        }
        
        .logo-text {
            font-size: 20px;
            font-weight: 700;
            color: var(--primary);
        }
        
        .logo-subtext {
            font-size: 10px;
            color: var(--gray);
            letter-spacing: 1px;
            text-transform: uppercase;
        }
        
        .nav-links {
            display: flex;
            align-items: center;
            gap: 20px;
        }
        
        .nav-link {
            color: var(--gray-dark);
            text-decoration: none;
            font-weight: 500;
            padding: 8px 16px;
            border-radius: 8px;
            transition: all 0.2s;
            font-size: 14px;
            display: flex;
            align-items: center;
            gap: 6px;
        }
        
        .nav-link:hover {
            background: var(--light);
            color: var(--primary);
        }
        
        /* Checkout Content */
        .checkout-content {
            padding: 30px 0;
            display: grid;
            grid-template-columns: 1fr 400px;
            gap: 40px;
        }
        
        @media (max-width: 1024px) {
            .checkout-content {
                grid-template-columns: 1fr;
            }
        }
        
        .page-header {
            margin-bottom: 30px;
            grid-column: 1 / -1;
        }
        
        .page-title {
            font-size: 32px;
            font-weight: 700;
            color: var(--dark);
            margin-bottom: 8px;
        }
        
        .page-subtitle {
            color: var(--gray);
            font-size: 16px;
        }
        
        /* Form */
        .form-card {
            background: white;
            padding: 30px;
            border-radius: 16px;
            box-shadow: var(--card-shadow);
            border: 1px solid rgba(229, 231, 235, 0.5);
        }
        
        .form-section {
            margin-bottom: 30px;
        }
        
        .form-title {
            font-size: 18px;
            font-weight: 700;
            color: var(--dark);
            margin-bottom: 20px;
            padding-bottom: 12px;
            border-bottom: 2px solid var(--light);
        }
        
        .form-group {
            margin-bottom: 20px;
        }
        
        .form-label {
            display: block;
            margin-bottom: 8px;
            font-weight: 500;
            color: var(--dark);
        }
        
        .form-input {
            width: 100%;
            padding: 12px 16px;
            border: 1px solid var(--gray-light);
            border-radius: 8px;
            font-size: 14px;
            transition: all 0.2s;
            background: white;
        }
        
        .form-input:focus {
            outline: none;
            border-color: var(--primary);
            box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.1);
        }
        
        .form-row {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
        }
        
        /* Order Summary */
        .summary-card {
            background: white;
            padding: 30px;
            border-radius: 16px;
            box-shadow: var(--card-shadow);
            border: 1px solid rgba(229, 231, 235, 0.5);
            position: sticky;
            top: 100px;
        }
        
        .summary-title {
            font-size: 18px;
            font-weight: 700;
            color: var(--dark);
            margin-bottom: 20px;
            padding-bottom: 12px;
            border-bottom: 2px solid var(--light);
        }
        
        .summary-items {
            margin-bottom: 24px;
        }
        
        .summary-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 12px 0;
            border-bottom: 1px solid var(--gray-light);
        }
        
        .summary-item:last-child {
            border-bottom: none;
        }
        
        .item-name {
            font-weight: 500;
            color: var(--dark);
        }
        
        .item-price {
            font-weight: 600;
            color: var(--primary);
        }
        
        .summary-total {
            padding: 20px 0;
            border-top: 2px solid var(--gray-light);
            border-bottom: 2px solid var(--gray-light);
            margin-bottom: 20px;
        }
        
        .total-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 12px;
        }
        
        .total-row:last-child {
            margin-bottom: 0;
        }
        
        .total-label {
            color: var(--gray);
        }
        
        .total-amount {
            font-weight: 600;
            color: var(--dark);
        }
        
        .grand-total .total-label {
            font-size: 18px;
            font-weight: 700;
            color: var(--dark);
        }
        
        .grand-total .total-amount {
            font-size: 24px;
            font-weight: 800;
            color: var(--primary);
        }
        
        .submit-btn {
            width: 100%;
            padding: 16px;
            background: var(--primary);
            color: white;
            border: none;
            border-radius: 8px;
            font-weight: 600;
            font-size: 16px;
            cursor: pointer;
            transition: all 0.2s;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
        }
        
        .submit-btn:hover {
            background: var(--primary-dark);
        }
        
        /* Footer */
        .footer {
            text-align: center;
            color: var(--gray);
            padding: 30px 20px;
            font-size: 14px;
            border-top: 1px solid var(--gray-light);
            margin-top: 40px;
            background: white;
        }
        
        /* Notification */
        .notification {
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 16px 24px;
            border-radius: 12px;
            color: white;
            font-weight: 600;
            z-index: 1100;
            display: none;
            animation: slideIn 0.3s cubic-bezier(0.4, 0, 0.2, 1);
            max-width: 400px;
            backdrop-filter: blur(10px);
            box-shadow: 0 10px 25px rgba(0,0,0,0.1);
        }
        
        .notification.success {
            background: rgba(16, 185, 129, 0.95);
            border-left: 4px solid #0da271;
        }
        
        .notification.error {
            background: rgba(239, 68, 68, 0.95);
            border-left: 4px solid #dc2626;
        }
        
        @keyframes slideIn {
            from {
                transform: translateX(100%);
                opacity: 0;
            }
            to {
                transform: translateX(0);
                opacity: 1;
            }
        }
    </style>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
</head>
<body>
    <!-- Header -->
    <div class="header">
        <div class="header-content">
            <a href="/" class="logo">
                <div class="logo-icon">🖨️</div>
                <div>
                    <div class="logo-text">PrinterShop Pro</div>
                    <div class="logo-subtext">ENTERPRISE</div>
                </div>
            </a>
            
            <div class="nav-links">
                <a href="/shop" class="nav-link">
                    <i class="fas fa-arrow-left"></i>
                    Continue Shopping
                </a>
            </div>
        </div>
    </div>

    <div class="container">
        <div class="checkout-content">
            <!-- Page Header -->
            <div class="page-header">
                <h1 class="page-title">Checkout</h1>
                <p class="page-subtitle">Complete your purchase with secure payment</p>
            </div>

            <!-- Customer Information Form -->
            <div class="form-card">
                <form id="checkoutForm" onsubmit="return processCheckout(event)">
                    <div class="form-section">
                        <h3 class="form-title">Customer Information</h3>
                        
                        <div class="form-group">
                            <label class="form-label">Full Name *</label>
                            <input type="text" class="form-input" name="customer_name" required>
                        </div>
                        
                        <div class="form-group">
                            <label class="form-label">Email Address *</label>
                            <input type="email" class="form-input" name="customer_email" required>
                        </div>
                    </div>

                    <div class="form-section">
                        <h3 class="form-title">Shipping Address</h3>
                        
                        <div class="form-group">
                            <label class="form-label">Address *</label>
                            <input type="text" class="form-input" name="shipping_address" required 
                                   placeholder="123 Main St, City, State ZIP">
                        </div>
                    </div>

                    <div class="form-section">
                        <h3 class="form-title">Payment Method</h3>
                        
                        <div class="form-group">
                            <label class="form-label">Select Payment Method *</label>
                            <select class="form-input" name="payment_method" required>
                                <option value="">Choose payment method</option>
                                <option value="Credit Card">Credit Card</option>
                                <option value="PayPal">PayPal</option>
                                <option value="Bank Transfer">Bank Transfer</option>
                            </select>
                        </div>
                        
                        <div class="form-group">
                            <div style="background: var(--light); padding: 16px; border-radius: 8px; font-size: 14px; color: var(--gray);">
                                <i class="fas fa-lock"></i> Your payment is secure and encrypted. 
                                No credit card details are stored on our servers.
                            </div>
                        </div>
                    </div>
                    
                    <button type="submit" class="submit-btn">
                        <i class="fas fa-credit-card"></i>
                        Place Order (${{ "%.2f"|format(cart_total) }})
                    </button>
                </form>
            </div>

            <!-- Order Summary -->
            <div class="summary-card">
                <h3 class="summary-title">Order Summary</h3>
                
                <div class="summary-items">
                    {% for item in cart %}
                    <div class="summary-item">
                        <div class="item-name">{{ item.name }} × {{ item.quantity }}</div>
                        <div class="item-price">${{ "%.2f"|format(item.price * item.quantity) }}</div>
                    </div>
                    {% endfor %}
                </div>
                
                <div class="summary-total">
                    <div class="total-row">
                        <span class="total-label">Subtotal</span>
                        <span class="total-amount">${{ "%.2f"|format(cart_total) }}</span>
                    </div>
                    <div class="total-row">
                        <span class="total-label">Shipping</span>
                        <span class="total-amount">FREE</span>
                    </div>
                    <div class="total-row">
                        <span class="total-label">Tax</span>
                        <span class="total-amount">$0.00</span>
                    </div>
                </div>
                
                <div class="total-row grand-total">
                    <span class="total-label">Total</span>
                    <span class="total-amount">${{ "%.2f"|format(cart_total) }}</span>
                </div>
                
                <div style="margin-top: 20px; font-size: 12px; color: var(--gray); text-align: center;">
                    <i class="fas fa-shield-alt"></i> 100% Secure Checkout
                </div>
            </div>
        </div>
    </div>

    <!-- Footer -->
    <div class="footer">
        <p>PrinterShop Pro • Secure checkout system</p>
        <p style="margin-top: 10px; font-size: 12px; color: var(--gray);">
            <i class="fas fa-lock"></i> All transactions are encrypted and secure
        </p>
    </div>

    <!-- Notification -->
    <div class="notification" id="notification"></div>

    <script>
        function processCheckout(event) {
            event.preventDefault();
            
            const form = event.target;
            const formData = new FormData(form);
            const data = Object.fromEntries(formData.entries());
            
            fetch('/api/order/create', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data)
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    showNotification('Order placed successfully! Redirecting...', 'success');
                    setTimeout(() => {
                        window.location.href = `/order-confirmation/${data.order_number}`;
                    }, 1500);
                } else {
                    showNotification(data.message, 'error');
                }
            })
            .catch(error => {
                showNotification('Error processing order', 'error');
            });
        }
        
        function showNotification(message, type = 'success') {
            const notification = document.getElementById('notification');
            notification.textContent = message;
            notification.className = `notification ${type}`;
            notification.style.display = 'block';
            
            setTimeout(() => {
                notification.style.display = 'none';
            }, 3000);
        }
    </script>
</body>
</html>
''', cart=cart, cart_total=cart_total, cart_count=cart_count)

@app.route('/order-confirmation/<order_number>')
def order_confirmation(order_number):
    """Order confirmation page"""
    cart_count = get_cart_count()
    
    return render_template_string('''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Order Confirmation | PrinterShop Pro</title>
    <style>
        :root {
            --primary: #4f46e5;
            --primary-light: #818cf8;
            --primary-dark: #4338ca;
            --secondary: #10b981;
            --secondary-dark: #0da271;
            --danger: #ef4444;
            --warning: #f59e0b;
            --light: #f8fafc;
            --dark: #1f2937;
            --gray: #6b7280;
            --gray-light: #e5e7eb;
            --gray-dark: #4b5563;
        }
        
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
        }
        
        body {
            background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            color: var(--dark);
        }
        
        .confirmation-box {
            background: white;
            padding: 50px;
            border-radius: 24px;
            box-shadow: 0 20px 25px -5px rgba(0,0,0,0.1);
            width: 100%;
            max-width: 600px;
            text-align: center;
        }
        
        .success-icon {
            font-size: 72px;
            color: var(--secondary);
            margin-bottom: 24px;
        }
        
        .confirmation-title {
            font-size: 32px;
            font-weight: 800;
            color: var(--dark);
            margin-bottom: 16px;
        }
        
        .confirmation-subtitle {
            color: var(--gray);
            font-size: 18px;
            margin-bottom: 30px;
            line-height: 1.6;
        }
        
        .order-details {
            background: var(--light);
            padding: 24px;
            border-radius: 16px;
            margin-bottom: 30px;
            text-align: left;
        }
        
        .order-number {
            font-family: 'SF Mono', monospace;
            font-size: 20px;
            font-weight: 700;
            color: var(--primary);
            margin-bottom: 16px;
            text-align: center;
        }
        
        .order-info {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 16px;
            margin-bottom: 16px;
        }
        
        .info-item {
            display: flex;
            flex-direction: column;
            gap: 4px;
        }
        
        .info-label {
            font-size: 12px;
            color: var(--gray);
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        
        .info-value {
            font-size: 16px;
            font-weight: 600;
            color: var(--dark);
        }
        
        .action-buttons {
            display: flex;
            gap: 16px;
            margin-top: 30px;
        }
        
        .action-btn {
            flex: 1;
            padding: 16px 24px;
            border-radius: 12px;
            font-weight: 600;
            font-size: 16px;
            cursor: pointer;
            transition: all 0.2s;
            text-decoration: none;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
        }
        
        .btn-primary {
            background: var(--primary);
            color: white;
            border: none;
        }
        
        .btn-primary:hover {
            background: var(--primary-dark);
            transform: translateY(-2px);
        }
        
        .btn-secondary {
            background: var(--light);
            color: var(--dark);
            border: 1px solid var(--gray-light);
        }
        
        .btn-secondary:hover {
            background: var(--gray-light);
            transform: translateY(-2px);
        }
        
        .footer-text {
            margin-top: 30px;
            color: var(--gray);
            font-size: 14px;
        }
    </style>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
</head>
<body>
    <div class="confirmation-box">
        <div class="success-icon">
            <i class="fas fa-check-circle"></i>
        </div>
        
        <h1 class="confirmation-title">Order Confirmed!</h1>
        <p class="confirmation-subtitle">
            Thank you for your purchase. Your order has been successfully processed 
            and is being prepared for shipment.
        </p>
        
        <div class="order-details">
            <div class="order-number">ORDER #{{ order_number }}</div>
            
            <div class="order-info">
                <div class="info-item">
                    <span class="info-label">Status</span>
                    <span class="info-value">Processing</span>
                </div>
                <div class="info-item">
                    <span class="info-label">Estimated Delivery</span>
                    <span class="info-value">3-5 Business Days</span>
                </div>
                <div class="info-item">
                    <span class="info-label">Payment</span>
                    <span class="info-value">Confirmed</span>
                </div>
                <div class="info-item">
                    <span class="info-label">Support</span>
                    <span class="info-value">support@printershop.com</span>
                </div>
            </div>
            
            <div style="text-align: center; padding-top: 16px; border-top: 1px solid rgba(229, 231, 235, 0.5);">
                <i class="fas fa-envelope" style="color: var(--primary); margin-right: 8px;"></i>
                <span style="color: var(--gray); font-size: 14px;">
                    A confirmation email has been sent to your inbox
                </span>
            </div>
        </div>
        
        <div class="action-buttons">
            <a href="/shop" class="action-btn btn-primary">
                <i class="fas fa-store"></i>
                Continue Shopping
            </a>
            <a href="/" class="action-btn btn-secondary">
                <i class="fas fa-home"></i>
                Return Home
            </a>
        </div>
        
        <p class="footer-text">
            <i class="fas fa-headset"></i> Need help? Contact our support team 24/7
        </p>
    </div>
</body>
</html>
''', order_number=order_number, cart_count=cart_count)

@app.route('/reset-demo')
def reset_demo():
    """Reset demo data"""
    # Delete existing database
    if os.path.exists('functional_shop.db'):
        os.remove('functional_shop.db')
    
    # Reinitialize database
    init_db()
    
    # Clear cart
    clear_cart()
    
    return redirect('/')

# ========== API ROUTES ==========
@app.route('/api/cart/add/<int:product_id>', methods=['POST'])
def api_add_to_cart(product_id):
    """API endpoint to add item to cart"""
    success, message = update_cart(product_id, action='add')
    return jsonify({'success': success, 'message': message, 'cart_count': get_cart_count()})

@app.route('/api/cart/update/<int:product_id>', methods=['POST'])
def api_update_cart(product_id):
    """API endpoint to update cart item quantity"""
    data = request.get_json()
    quantity = data.get('quantity', 1)
    
    action = 'add' if quantity > 0 else 'remove'
    if quantity < 0:
        action = 'decrease'
    
    success, message = update_cart(product_id, abs(quantity), action)
    return jsonify({'success': success, 'message': message, 'cart_count': get_cart_count()})

@app.route('/api/cart/remove/<int:product_id>', methods=['DELETE'])
def api_remove_from_cart(product_id):
    """API endpoint to remove item from cart"""
    success, message = remove_from_cart(product_id)
    return jsonify({'success': success, 'message': message, 'cart_count': get_cart_count()})

@app.route('/api/order/create', methods=['POST'])
def api_create_order():
    """API endpoint to create new order"""
    data = request.get_json()
    
    required_fields = ['customer_name', 'customer_email', 'payment_method', 'shipping_address']
    for field in required_fields:
        if field not in data:
            return jsonify({'success': False, 'message': f'Missing required field: {field}'})
    
    success, result = process_order(
        customer_name=data['customer_name'],
        customer_email=data['customer_email'],
        payment_method=data['payment_method'],
        shipping_address=data['shipping_address']
    )
    
    if success:
        return jsonify({'success': True, 'order_number': result})
    else:
        return jsonify({'success': False, 'message': result})

@app.route('/api/orders')
def api_get_orders():
    """API endpoint to get order history"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT order_number, customer_name, order_date, total_amount, profit, 
               items_count, status, payment_method
        FROM orders 
        ORDER BY order_date DESC 
        LIMIT 50
    ''')
    orders = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(orders)

@app.route('/api/products')
def api_get_products():
    """API endpoint to get all products"""
    products = get_all_products()
    return jsonify(products)

# ========== MAIN ==========
if __name__ == '__main__':
    # Initialize database
    init_db()
    
    # Run Flask app
    print("Starting PrinterShop Pro with Admin Panel...")
    print("Public Dashboard: http://localhost:5000")
    print("Admin Login: http://localhost:5000/admin/login")
    print("Username: admin")
    print("Password: admin123")
    print("Shop: http://localhost:5000/shop")
    print("Orders: http://localhost:5000/orders")
    print("Reset Demo: http://localhost:5000/reset-demo")
    
    app.run(debug=True, port=5000)