import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os

def generate_sales_data(output_file='sales_data.csv', num_rows=1200):
    """Generate synthetic sales data for training"""
    
    print(f"🔄 Generating {num_rows} rows of sales data...")
    
    menu_items = [
        'Espresso', 
        'Cappuccino', 
        'Caesar Salad', 
        'Chicken Sandwich', 
        'Chocolate Cake', 
        'Iced Tea',
        'Latte',
        'Croissant',
        'Pasta Carbonara',
        'Tiramisu'
    ]
    
    prices = {
        'Espresso': 2.50, 
        'Cappuccino': 4.50, 
        'Caesar Salad': 8.99, 
        'Chicken Sandwich': 7.50, 
        'Chocolate Cake': 5.99, 
        'Iced Tea': 3.00,
        'Latte': 4.00,
        'Croissant': 3.50,
        'Pasta Carbonara': 9.99,
        'Tiramisu': 6.50
    }
    
    data = []
    start_date = datetime.now() - timedelta(days=365)
    
    np.random.seed(42)
    
    for i in range(num_rows):
        item = np.random.choice(menu_items)
        # Weekends have higher demand
        day_offset = np.random.randint(0, 365)
        sale_date = start_date + timedelta(days=day_offset)
        
        # Higher quantities on weekends
        is_weekend = sale_date.weekday() >= 5
        quantity = np.random.randint(3, 25) if is_weekend else np.random.randint(1, 15)
        
        data.append({
            'date': sale_date.strftime('%Y-%m-%d'),
            'item_name': item,
            'quantity_sold': quantity,
            'price': prices[item]
        })
    
    df = pd.DataFrame(data)
    
    # Validate data
    print(f"✅ Data validation:")
    print(f"  - Rows: {len(df)}")
    print(f"  - Columns: {list(df.columns)}")
    print(f"  - Date range: {df['date'].min()} to {df['date'].max()}")
    print(f"  - Items: {df['item_name'].nunique()}")
    print(f"  - Quantity range: {df['quantity_sold'].min()} to {df['quantity_sold'].max()}")
    
    # Save to CSV
    output_path = os.path.join(os.path.dirname(__file__), output_file)
    df.to_csv(output_path, index=False)
    
    print(f"✅ Dataset saved to {output_path}")
    return df

if __name__ == '__main__':
    generate_sales_data()