import joblib
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import LabelEncoder
import os
from datetime import datetime, timedelta

class DemandForecaster:
    def __init__(self, model_path='models/demand_model.pkl'):
        self.model_path = model_path
        self.model = None
        self.le_item = LabelEncoder()
        self.encoder_classes = {}
        self.load_model()
    
    def load_model(self):
        """Load trained model from disk"""
        if os.path.exists(self.model_path):
            try:
                model_data = joblib.load(self.model_path)
                self.model = model_data.get('model')
                self.encoder_classes = model_data.get('encoder_classes', {})
                print(f"✅ Model loaded from {self.model_path}")
            except Exception as e:
                print(f"⚠️ Error loading model: {e}")
                self.model = None
    
    def train(self, data_path='dataset/sales_data.csv'):
        """Train the demand forecasting model"""
        try:
            print(f"📊 Loading data from {data_path}...")
            df = pd.read_csv(data_path)
            
            if df.empty:
                print("❌ Error: Dataset is empty")
                return False
            
            # Data preprocessing
            df['date'] = pd.to_datetime(df['date'])
            df['day_of_week'] = df['date'].dt.dayofweek
            df['month'] = df['date'].dt.month
            df['day'] = df['date'].dt.day
            df['week'] = df['date'].dt.isocalendar().week
            
            print(f"✅ Data loaded: {len(df)} rows")
            print(f"📅 Date range: {df['date'].min()} to {df['date'].max()}")
            
            # Encode item names
            df['item_encoded'] = self.le_item.fit_transform(df['item_name'])
            self.encoder_classes = dict(enumerate(self.le_item.classes_))
            
            # Features and target
            X = df[['day_of_week', 'month', 'day', 'week', 'item_encoded', 'price']].fillna(0)
            y = df['quantity_sold'].fillna(0)
            
            print(f"🤖 Training RandomForestRegressor...")
            print(f"  Features shape: {X.shape}")
            print(f"  Target shape: {y.shape}")
            
            # Train model
            self.model = RandomForestRegressor(
                n_estimators=100,
                max_depth=10,
                random_state=42,
                n_jobs=-1
            )
            self.model.fit(X, y)
            
            # Save model
            model_data = {
                'model': self.model,
                'encoder_classes': self.encoder_classes
            }
            
            os.makedirs(os.path.dirname(self.model_path) or '.', exist_ok=True)
            joblib.dump(model_data, self.model_path)
            
            print(f"✅ Model trained successfully!")
            print(f"✅ Model saved to {self.model_path}")
            
            return True
        except Exception as e:
            print(f"❌ Training error: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def predict(self, item_name, days_ahead=1):
        """Predict demand for specified item"""
        try:
            if self.model is None:
                print(f"⚠️ Model not trained")
                return 0
            
            # Find item code
            if item_name not in self.le_item.classes_:
                print(f"⚠️ Item '{item_name}' not in training data")
                return 0
            
            item_encoded = self.le_item.transform([item_name])[0]
            
            # Generate future date features
            future_date = datetime.now() + timedelta(days=days_ahead)
            
            X_pred = np.array([[
                future_date.weekday(),           # day_of_week (0-6)
                future_date.month,                # month (1-12)
                future_date.day,                  # day (1-31)
                future_date.isocalendar()[1],     # week number
                item_encoded,                     # encoded item
                0                                 # placeholder price
            ]])
            
            # Make prediction
            prediction = self.model.predict(X_pred)[0]
            
            # Ensure non-negative
            prediction = max(0, int(round(prediction)))
            
            return prediction
        except Exception as e:
            print(f"❌ Prediction error for {item_name}: {e}")
            return 0
    
    def predict_multiple(self, days_ahead=1):
        """Predict demand for all items"""
        predictions = {}
        
        if self.model is None:
            return predictions
        
        for item_code, item_name in self.encoder_classes.items():
            try:
                predictions[item_name] = self.predict(item_name, days_ahead)
            except Exception as e:
                print(f"⚠️ Prediction error for {item_name}: {e}")
                predictions[item_name] = 0
        
        return predictions