import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # MySQL Configuration
    MYSQL_HOST = os.getenv('MYSQL_HOST', 'localhost')
    MYSQL_USER = os.getenv('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', '')  # Change to your MySQL password
    MYSQL_DB = os.getenv('MYSQL_DB', 'smart_cafe_ai')
    MYSQL_CURSORCLASS = 'DictCursor'
    
    # Flask Configuration
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-key-change-in-production')
    DEBUG = os.getenv('DEBUG', True)
    
    # ML Model Path
    MODEL_PATH = 'models/demand_model.pkl'
    DATASET_PATH = 'dataset/sales_data.csv'