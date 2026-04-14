from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from flask_mysqldb import MySQL
import MySQLdb.cursors
import os
from datetime import datetime, timedelta
import joblib
import pandas as pd
import numpy as np
from functools import wraps
from config import Config
from database import Database
from model import DemandForecaster

# Initialize Flask app
app = Flask(__name__, template_folder='../templates', static_folder='../static')
app.config.from_object(Config)
app.secret_key = 'your-secret-key-here-change-in-production'

# Initialize MySQL
mysql = MySQL(app)
db = Database(mysql)

# Initialize ML Model (handle if not trained yet)
try:
    forecaster = DemandForecaster()
except Exception as e:
    print(f"Warning: ML Model not initialized: {e}")
    forecaster = None

# ==================== LOGIN & AUTH ====================
def login_required(f):    
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'loggedin' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    if 'loggedin' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    msg = ''
    if request.method == 'POST' and 'username' in request.form and 'password' in request.form:
        username = request.form['username']
        password = request.form['password']
        
        try:
            cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
            cursor.execute('SELECT * FROM users WHERE username = %s AND password = %s', (username, password))
            user = cursor.fetchone()
            cursor.close()
            
            if user:
                session['loggedin'] = True
                session['id'] = user['id']
                session['username'] = user['username']
                return redirect(url_for('dashboard'))
            else:
                msg = 'Incorrect username/password!'
        except Exception as e:
            msg = f'Login error: {str(e)}'
    
    return render_template('login.html', msg=msg)

@app.route('/register', methods=['GET', 'POST'])
def register():
    msg = ''
    if request.method == 'POST' and 'username' in request.form and 'password' in request.form and 'email' in request.form:
        username = request.form['username']
        password = request.form['password']
        email = request.form['email']
        
        try:
            cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
            cursor.execute('SELECT * FROM users WHERE username = %s', (username,))
            
            if cursor.fetchone():
                msg = 'Username already exists!'
            else:
                cursor.execute('INSERT INTO users (username, password, email) VALUES (%s, %s, %s)', 
                             (username, password, email))
                mysql.connection.commit()
                msg = 'Registration successful! Please login.'
                cursor.close()
                return redirect(url_for('login'))
            cursor.close()
        except Exception as e:
            msg = f'Registration error: {str(e)}'
    
    return render_template('register.html', msg=msg)

@app.route('/logout')
def logout():
    session.pop('loggedin', None)
    session.pop('id', None)
    session.pop('username', None)
    return redirect(url_for('login'))

# ==================== DASHBOARD ====================
@app.route('/dashboard')
@login_required
def dashboard():
    try:
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        
        # Today's revenue
        today = datetime.now().strftime('%Y-%m-%d')
        cursor.execute('''
            SELECT COALESCE(SUM(total_amount), 0) as revenue 
            FROM orders 
            WHERE DATE(order_date) = %s
        ''', (today,))
        today_revenue = cursor.fetchone()['revenue'] or 0
        
        # Today's orders
        cursor.execute('''
            SELECT COUNT(*) as count 
            FROM orders 
            WHERE DATE(order_date) = %s
        ''', (today,))
        today_orders = cursor.fetchone()['count'] or 0
        
        # Total revenue
        cursor.execute('SELECT COALESCE(SUM(total_amount), 0) as revenue FROM orders')
        total_revenue = cursor.fetchone()['revenue'] or 0
        
        # Total items sold
        cursor.execute('SELECT COALESCE(SUM(quantity), 0) as total FROM order_items')
        total_items = cursor.fetchone()['total'] or 0
        
        # Low stock items
        cursor.execute('''
            SELECT m.item_name, i.stock 
            FROM inventory i
            JOIN menu_items m ON i.item_id = m.id
            WHERE i.stock <= i.reorder_level
        ''')
        low_stock_items = cursor.fetchall()
        cursor.close()
        
        return render_template('dashboard.html',
                              today_revenue=float(today_revenue),
                              today_orders=int(today_orders),
                              total_revenue=float(total_revenue),
                              total_items=int(total_items),
                              low_stock_items=low_stock_items)
    except Exception as e:
        print(f"Dashboard error: {e}")
        return render_template('error.html', error=str(e)), 500

# ==================== MENU MANAGEMENT ====================
@app.route('/menu', methods=['GET', 'POST'])
@login_required
def menu():
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    msg = ''
    
    try:
        if request.method == 'POST' and 'add_item' in request.form:
            item_name = request.form.get('item_name', '').strip()
            category = request.form.get('category', '').strip()
            price = request.form.get('price', '0')
            description = request.form.get('description', '')
            
            if not item_name or not category or not price:
                msg = 'All fields are required!'
            else:
                cursor.execute('''
                    INSERT INTO menu_items (item_name, category, price, description)
                    VALUES (%s, %s, %s, %s)
                ''', (item_name, category, float(price), description))
                mysql.connection.commit()
                
                # Auto-add to inventory
                item_id = cursor.lastrowid
                cursor.execute('''
                    INSERT INTO inventory (item_id, stock, reorder_level)
                    VALUES (%s, 0, 10)
                ''', (item_id,))
                mysql.connection.commit()
                msg = 'Item added successfully!'
        
        cursor.execute('SELECT * FROM menu_items ORDER BY category')
        items = cursor.fetchall()
        cursor.close()
        
        return render_template('menu.html', items=items, msg=msg)
    except Exception as e:
        print(f"Menu error: {e}")
        return render_template('error.html', error=str(e)), 500

@app.route('/menu/delete/<int:item_id>', methods=['POST'])
@login_required
def delete_menu_item(item_id):
    try:
        cursor = mysql.connection.cursor()
        cursor.execute('DELETE FROM menu_items WHERE id = %s', (item_id,))
        mysql.connection.commit()
        cursor.close()
    except Exception as e:
        print(f"Delete error: {e}")
    
    return redirect(url_for('menu'))

# ==================== BILLING ====================
@app.route('/billing', methods=['GET', 'POST'])
@login_required
def billing():
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    msg = ''
    order_id = None
    
    try:
        if request.method == 'POST' and 'place_order' in request.form:
            order_number = f"ORD-{datetime.now().strftime('%Y%m%d%H%M%S')}"
            user_id = session['id']
            total_amount = 0
            
            # Insert order
            cursor.execute('''
                INSERT INTO orders (order_number, user_id, total_amount, order_date)
                VALUES (%s, %s, %s, %s)
            ''', (order_number, user_id, 0, datetime.now()))
            mysql.connection.commit()
            order_id = cursor.lastrowid
            
            # Process order items
            item_ids = request.form.getlist('item_id')
            quantities = request.form.getlist('quantity')
            
            for item_id, quantity in zip(item_ids, quantities):
                if quantity and int(quantity) > 0:
                    quantity = int(quantity)
                    item_id = int(item_id)
                    
                    # Get item price
                    cursor.execute('SELECT price FROM menu_items WHERE id = %s', (item_id,))
                    item = cursor.fetchone()
                    
                    if item:
                        price = float(item['price'])
                        
                        # Insert order item
                        cursor.execute('''
                            INSERT INTO order_items (order_id, item_id, quantity, price)
                            VALUES (%s, %s, %s, %s)
                        ''', (order_id, item_id, quantity, price))
                        
                        # Update inventory
                        cursor.execute('''
                            UPDATE inventory SET stock = stock - %s WHERE item_id = %s
                        ''', (quantity, item_id))
                        
                        # Insert sales history
                        cursor.execute('''
                            SELECT item_name FROM menu_items WHERE id = %s
                        ''', (item_id,))
                        item_name_result = cursor.fetchone()
                        item_name = item_name_result['item_name'] if item_name_result else 'Unknown'
                        
                        cursor.execute('''
                            INSERT INTO sales_history (date, item_id, item_name, quantity_sold, price, revenue)
                            VALUES (%s, %s, %s, %s, %s, %s)
                        ''', (datetime.now().date(), item_id, item_name, quantity, price, quantity * price))
                        
                        # Update order total
                        total_amount += price * quantity
            
            # Update order total
            cursor.execute('''
                UPDATE orders SET total_amount = %s WHERE id = %s
            ''', (total_amount, order_id))
            mysql.connection.commit()
            
            msg = f'Order {order_number} placed successfully!'
        
        # Get menu items
        cursor.execute('SELECT * FROM menu_items WHERE is_available = TRUE')
        items = cursor.fetchall()
        cursor.close()
        
        return render_template('billing.html', items=items, msg=msg, order_id=order_id)
    except Exception as e:
        print(f"Billing error: {e}")
        cursor.close()
        return render_template('error.html', error=str(e)), 500

# ==================== INVENTORY ====================
@app.route('/inventory', methods=['GET', 'POST'])
@login_required
def inventory():
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    msg = ''
    
    try:
        if request.method == 'POST' and 'update_stock' in request.form:
            item_id = int(request.form.get('item_id', 0))
            stock = int(request.form.get('stock', 0))
            reorder_level = int(request.form.get('reorder_level', 10))
            
            cursor.execute('''
                UPDATE inventory 
                SET stock = %s, reorder_level = %s, last_restocked = NOW()
                WHERE item_id = %s
            ''', (stock, reorder_level, item_id))
            mysql.connection.commit()
            msg = 'Inventory updated successfully!'
        
        cursor.execute('''
            SELECT i.id, m.item_name, m.price, i.stock, i.reorder_level,
                   CASE WHEN i.stock <= i.reorder_level THEN 'Low' ELSE 'OK' END as status
            FROM inventory i
            JOIN menu_items m ON i.item_id = m.id
            ORDER BY i.stock ASC
        ''')
        inventory_items = cursor.fetchall()
        cursor.close()
        
        return render_template('inventory.html', inventory_items=inventory_items, msg=msg)
    except Exception as e:
        print(f"Inventory error: {e}")
        cursor.close()
        return render_template('error.html', error=str(e)), 500

# ==================== ANALYTICS ====================
@app.route('/analytics')
@login_required
def analytics():
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    
    try:
        # Daily sales (last 30 days)
        cursor.execute('''
            SELECT DATE(order_date) as date, SUM(total_amount) as revenue, COUNT(*) as orders
            FROM orders
            WHERE order_date >= DATE_SUB(NOW(), INTERVAL 30 DAY)
            GROUP BY DATE(order_date)
            ORDER BY date
        ''')
        daily_sales = cursor.fetchall()
        
        # Top selling items
        cursor.execute('''
            SELECT m.item_name, SUM(oi.quantity) as total_sold, SUM(oi.quantity * oi.price) as revenue
            FROM order_items oi
            JOIN menu_items m ON oi.item_id = m.id
            GROUP BY oi.item_id
            ORDER BY total_sold DESC
            LIMIT 10
        ''')
        top_items = cursor.fetchall()
        
        # Category-wise sales
        cursor.execute('''
            SELECT m.category, SUM(oi.quantity * oi.price) as revenue, SUM(oi.quantity) as items_sold
            FROM order_items oi
            JOIN menu_items m ON oi.item_id = m.id
            GROUP BY m.category
        ''')
        category_sales = cursor.fetchall()
        cursor.close()
        
        return render_template('analytics.html',
                              daily_sales=daily_sales,
                              top_items=top_items,
                              category_sales=category_sales)
    except Exception as e:
        print(f"Analytics error: {e}")
        cursor.close()
        return render_template('error.html', error=str(e)), 500

# ==================== AI DEMAND FORECASTING ====================
@app.route('/forecast')
@login_required
def forecast():
    try:
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('SELECT DISTINCT item_name FROM menu_items')
        items = cursor.fetchall()
        cursor.close()
        
        forecasts = []
        if forecaster and os.path.exists('models/demand_model.pkl'):
            for item in items:
                try:
                    prediction = forecaster.predict(item['item_name'])
                    forecasts.append({
                        'item_name': item['item_name'],
                        'predicted_demand': prediction
                    })
                except Exception as e:
                    print(f"Forecast error for {item['item_name']}: {e}")
        
        return render_template('forecast.html', forecasts=forecasts)
    except Exception as e:
        print(f"Forecast route error: {e}")
        return render_template('error.html', error=str(e)), 500

# ==================== API ENDPOINTS ====================
@app.route('/api/sales-chart')
@login_required
def api_sales_chart():
    try:
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        
        cursor.execute('''
            SELECT DATE(order_date) as date, SUM(total_amount) as revenue
            FROM orders
            WHERE order_date >= DATE_SUB(NOW(), INTERVAL 30 DAY)
            GROUP BY DATE(order_date)
            ORDER BY date
        ''')
        data = cursor.fetchall()
        cursor.close()
        
        labels = [d['date'].strftime('%Y-%m-%d') if d['date'] else '' for d in data]
        revenues = [float(d['revenue']) if d['revenue'] else 0 for d in data]
        
        return jsonify({'labels': labels, 'data': revenues})
    except Exception as e:
        print(f"API error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/top-items')
@login_required
def api_top_items():
    try:
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        
        cursor.execute('''
            SELECT m.item_name, SUM(oi.quantity) as total_sold
            FROM order_items oi
            JOIN menu_items m ON oi.item_id = m.id
            GROUP BY oi.item_id
            ORDER BY total_sold DESC
            LIMIT 5
        ''')
        items = cursor.fetchall()
        cursor.close()
        
        return jsonify(items)
    except Exception as e:
        print(f"API error: {e}")
        return jsonify({'error': str(e)}), 500

# ==================== ERROR HANDLERS ====================
@app.errorhandler(404)
def not_found(error):
    return render_template('error.html', error='Page not found'), 404

@app.errorhandler(500)
def server_error(error):
    return render_template('error.html', error='Server error occurred'), 500

if __name__ == '__main__':
    app.run(debug=True, host='localhost', port=5000)