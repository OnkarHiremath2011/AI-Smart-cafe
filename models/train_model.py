import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from models import DemandForecaster
import pandas as pd

def main():
    """Train the demand forecasting model"""
    
    # Determine paths
    script_dir = os.path.dirname(os.path.abspath(__file__))
    dataset_path = os.path.join(script_dir, '..', 'dataset', 'sales_data.csv')
    model_path = os.path.join(script_dir, 'demand_model.pkl')
    
    print(f"Script directory: {script_dir}")
    print(f"Dataset path: {dataset_path}")
    print(f"Model path: {model_path}")
    
    # Check if dataset exists
    if not os.path.exists(dataset_path):
        print(f"❌ Error: Dataset not found at {dataset_path}")
        print("Please run: cd dataset && python generate_data.py")
        sys.exit(1)
    
    # Check dataset
    try:
        df = pd.read_csv(dataset_path)
        print(f"✅ Dataset loaded: {len(df)} rows, {len(df.columns)} columns")
        print(f"Columns: {list(df.columns)}")
    except Exception as e:
        print(f"❌ Error reading dataset: {e}")
        sys.exit(1)
    
    # Train model
    try:
        print("\n🤖 Training demand forecasting model...")
        forecaster = DemandForecaster(model_path=model_path)
        forecaster.train(dataset_path)
        print(f"✅ Model training complete!")
        print(f"✅ Model saved to {model_path}")
    except Exception as e:
        print(f"❌ Model training error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()