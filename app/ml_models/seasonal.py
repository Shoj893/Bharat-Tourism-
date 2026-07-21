import os
import joblib
import pandas as pd
from pathlib import Path

class SeasonalPredictor:
    """Decision Tree Classifier predicting the best season based on weather features."""
    def __init__(self):
        self.model = None
        self.loaded = False

    def load_model(self):
        model_dir = Path(__file__).resolve().parent
        model_path = model_dir / 'seasonal_dt.joblib'
        
        if model_path.exists():
            try:
                self.model = joblib.load(model_path)
                self.loaded = True
                print("Decision Tree Seasonal model loaded successfully.")
            except Exception as e:
                print(f"Error loading Seasonal model: {str(e)}")
                self.loaded = False
        else:
            self.loaded = False

    def predict_best_season(self, temp_avg, humidity, rainfall):
        if not self.loaded:
            self.load_model()
            
        if not self.loaded:
            # Fallback heuristic
            if rainfall > 100:
                return "Monsoon"
            elif temp_avg > 30:
                return "Summer"
            else:
                return "Winter"
                
        # Predict season
        try:
            input_df = pd.DataFrame([[temp_avg, humidity, rainfall]], columns=['temp_avg', 'humidity', 'rainfall'])
            pred = self.model.predict(input_df)[0]
            return pred
        except Exception as e:
            print(f"Seasonal model prediction error: {str(e)}")
            return "Winter"

_seasonal_predictor = SeasonalPredictor()

def predict_best_season(temp_avg, humidity, rainfall):
    return _seasonal_predictor.predict_best_season(temp_avg, humidity, rainfall)
