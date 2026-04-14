CREATE DATABASE IF NOT EXISTS smart_cafe_ai;
USE smart_cafe_ai;

CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    email VARCHAR(100) UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE TABLE menu_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    item_name VARCHAR(100) NOT NULL,
    category VARCHAR(50),
    price DECIMAL(10, 2) NOT NULL,
    description TEXT,
    image_url VARCHAR(255),
    is_available BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE TABLE inventory (
    id INT AUTO_INCREMENT PRIMARY KEY,
    item_id INT NOT NULL,
    stock INT DEFAULT 0,
    reorder_level INT DEFAULT 10,
    last_restocked TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (item_id) REFERENCES menu_items(id) ON DELETE CASCADE,
    UNIQUE KEY unique_item (item_id)
);

CREATE TABLE orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_number VARCHAR(50) UNIQUE NOT NULL,
    user_id INT,
    total_amount DECIMAL(10, 2),
    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    delivery_status VARCHAR(50) DEFAULT 'Pending',
    payment_status VARCHAR(50) DEFAULT 'Unpaid',
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE order_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    item_id INT NOT NULL,
    quantity INT NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES menu_items(id) ON DELETE RESTRICT
);

CREATE TABLE sales_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    date DATE NOT NULL,
    item_id INT NOT NULL,
    item_name VARCHAR(100),
    quantity_sold INT,
    price DECIMAL(10, 2),
    revenue DECIMAL(10, 2),
    FOREIGN KEY (item_id) REFERENCES menu_items(id) ON DELETE CASCADE
);

INSERT INTO users (username, password, email) VALUES
('admin', 'admin123', 'admin@smartcafe.com');

INSERT INTO menu_items (item_name, category, price, description) VALUES
('Espresso', 'Beverages', 2.50, 'Strong black coffee'),
('Cappuccino', 'Beverages', 4.50, 'Coffee with milk foam'),
('Caesar Salad', 'Salads', 8.99, 'Fresh romaine lettuce with parmesan'),
('Chicken Sandwich', 'Sandwiches', 7.50, 'Grilled chicken with veggies'),
('Chocolate Cake', 'Desserts', 5.99, 'Rich chocolate layer cake'),
('Iced Tea', 'Beverages', 3.00, 'Refreshing cold tea');

INSERT INTO inventory (item_id, stock, reorder_level) VALUES
(1, 50, 10), (2, 45, 10), (3, 30, 8), (4, 25, 10), (5, 20, 5), (6, 40, 15);