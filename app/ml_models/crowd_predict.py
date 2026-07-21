import os
import joblib
import pandas as pd
import numpy as np
from pathlib import Path
from app.models.models import CrowdData

class CrowdPredictor:
    """Random Forest Classifier for predicting tourist crowd levels (Low, Medium, High)."""
    def __init__(self):
        self.model = None
        self.encoder_columns = None
        self.loaded = False

    def load_model(self):
        model_dir = Path(__file__).resolve().parent
        model_path = model_dir / 'crowd_rf.joblib'
        cols_path = model_dir / 'crowd_columns.joblib'
        
        if model_path.exists() and cols_path.exists():
            try:
                self.model = joblib.load(model_path)
                self.encoder_columns = joblib.load(cols_path)
                self.loaded = True
                print("Random Forest Crowd model loaded successfully.")
            except Exception as e:
                print(f"Error loading Crowd model: {str(e)}")
                self.loaded = False
        else:
            self.loaded = False

    def predict(self, place_id, day_of_week, month, is_holiday):
        if not self.loaded:
            self.load_model()
            
        if not self.loaded or self.encoder_columns is None:
            # Fallback database lookup
            crowd_rec = CrowdData.query.filter_by(
                place_id=place_id, 
                day_of_week=day_of_week, 
                month=month
            ).first()
            return crowd_rec.crowd_level if crowd_rec else "Medium"
            
        # Determine season based on month
        season = "Winter" if month in ["November", "December", "January", "February"] else ("Monsoon" if month in ["June", "July", "August", "September"] else "Summer")
        
        # Create single row dataframe matching training features
        input_data = {
            'is_holiday': [1 if is_holiday else 0],
            f'day_{day_of_week}': [1],
            f'month_{month}': [1],
            f'season_{season}': [1]
        }
        input_df = pd.DataFrame(input_data)
        
        # Reindex columns to match training columns, fill missing categories with 0
        input_df = input_df.reindex(columns=self.encoder_columns, fill_value=0)
        
        # Predict crowd level
        try:
            pred = self.model.predict(input_df)[0]
            return pred
        except Exception as e:
            print(f"Prediction execution error: {str(e)}")
            return "Medium"

_predictor = CrowdPredictor()

def predict_crowd_level(place_id, day_of_week, month, is_holiday):
    return _predictor.predict(place_id, day_of_week, month, is_holiday)
