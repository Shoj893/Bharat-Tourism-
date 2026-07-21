import os
import pandas as pd
import numpy as np
import joblib
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, classification_report

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader

# Import PyTorch models from local package
from app.ml_models.pytorch_dl import (
    ReviewSentimentNet, CategoryPredictorNet, TextClassificationDataset
)

def evaluate_scikit_model(model_name, y_true, y_pred):
    """Calculates and prints model classification metrics."""
    acc = accuracy_score(y_true, y_pred)
    prec, rec, f1, _ = precision_recall_fscore_support(y_true, y_pred, average='weighted')
    print(f"=== {model_name} Evaluation ===")
    print(f"Accuracy : {acc:.4f}")
    print(f"Precision: {prec:.4f}")
    print(f"Recall   : {rec:.4f}")
    print(f"F1 Score : {f1:.4f}")
    print(classification_report(y_true, y_pred))
    print("=" * (len(model_name) + 16) + "\n")


def train_ml_models(df, output_dir):
    print("Training Scikit-Learn Models...")
    
    # ----------------------------------------------------
    # Model 1: Crowd Prediction (Random Forest)
    # ----------------------------------------------------
    crowd_df = df[['day_of_week', 'month', 'is_holiday', 'season', 'crowd_level']].copy()
    
    # Feature Engineering (One-Hot Encoding categories)
    features = pd.get_dummies(crowd_df[['day_of_week', 'month', 'season']])
    features['is_holiday'] = crowd_df['is_holiday']
    
    # Target
    X = features
    y = crowd_df['crowd_level']
    
    # Train-test split
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Train Random Forest Classifier
    crowd_rf = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42)
    crowd_rf.fit(X_train, y_train)
    
    # Evaluate
    y_pred = crowd_rf.predict(X_test)
    evaluate_scikit_model("Crowd Predictor (Random Forest)", y_test, y_pred)
    
    # Save model and columns list (vital for indexing features during inference)
    joblib.dump(crowd_rf, output_dir / 'crowd_rf.joblib')
    joblib.dump(X.columns.tolist(), output_dir / 'crowd_columns.joblib')
    
    # ----------------------------------------------------
    # Model 2: Seasonal Recommendation (Decision Tree)
    # ----------------------------------------------------
    seasonal_df = df[['temp_avg', 'humidity', 'rainfall', 'season']].copy()
    
    X_s = seasonal_df[['temp_avg', 'humidity', 'rainfall']]
    y_s = seasonal_df['season']
    
    X_s_train, X_s_test, y_s_train, y_s_test = train_test_split(X_s, y_s, test_size=0.2, random_state=42)
    
    # Train Decision Tree
    seasonal_dt = DecisionTreeClassifier(max_depth=5, random_state=42)
    seasonal_dt.fit(X_s_train, y_s_train)
    
    # Evaluate
    y_s_pred = seasonal_dt.predict(X_s_test)
    evaluate_scikit_model("Seasonal Predictor (Decision Tree)", y_s_test, y_s_pred)
    
    joblib.dump(seasonal_dt, output_dir / 'seasonal_dt.joblib')


def train_pytorch_models(df, output_dir):
    print("Training PyTorch Deep Learning Models...")
    
    # Extract unique review mappings
    reviews_df = df[['review_content', 'review_sentiment', 'category']].copy()
    
    # 1. Fit TF-IDF Vectorizer
    vectorizer = TfidfVectorizer(max_features=250, stop_words='english')
    X_features = vectorizer.fit_transform(reviews_df['review_content']).toarray()
    
    # Encode Target Labels
    # Sentiment: Negative -> 0, Neutral -> 1, Positive -> 2
    sentiment_map = {"Negative": 0, "Neutral": 1, "Positive": 2}
    y_sent = reviews_df['review_sentiment'].map(sentiment_map).values
    
    # Category: Heritage -> 0, Nature -> 1, Religious -> 2, Beach -> 3, Wildlife -> 4, Adventure -> 5
    cat_map = {"Heritage": 0, "Nature": 1, "Religious": 2, "Beach": 3, "Wildlife": 4, "Adventure": 5}
    y_cat = reviews_df['category'].map(cat_map).values
    
    # Train-Test Splits
    indices = np.arange(len(reviews_df))
    train_idx, test_idx = train_test_split(indices, test_size=0.2, random_state=42)
    
    # Save Vectorizer
    joblib.dump(vectorizer, output_dir / 'pytorch_tfidf.joblib')
    
    # ----------------------------------------------------
    # PyTorch Train Loop Helper
    # ----------------------------------------------------
    def run_training_loop(model, train_loader, test_loader, num_epochs=10):
        criterion = nn.CrossEntropyLoss()
        optimizer = optim.Adam(model.parameters(), lr=0.005)
        
        for epoch in range(num_epochs):
            model.train()
            train_loss = 0.0
            for batch_X, batch_y in train_loader:
                optimizer.zero_grad()
                outputs = model(batch_X)
                loss = criterion(outputs, batch_y)
                loss.backward()
                optimizer.step()
                train_loss += loss.item()
                
        # Evaluate model
        model.eval()
        all_preds = []
        all_trues = []
        with torch.no_grad():
            for batch_X, batch_y in test_loader:
                outputs = model(batch_X)
                preds = torch.argmax(outputs, dim=1).numpy()
                all_preds.extend(preds)
                all_trues.extend(batch_y.numpy())
                
        return np.array(all_trues), np.array(all_preds)
        
    # PyTorch Sentiment Classifier
    input_dim = X_features.shape[1]
    
    train_ds_sent = TextClassificationDataset(X_features[train_idx], y_sent[train_idx])
    test_ds_sent = TextClassificationDataset(X_features[test_idx], y_sent[test_idx])
    train_loader_sent = DataLoader(train_ds_sent, batch_size=32, shuffle=True)
    test_loader_sent = DataLoader(test_ds_sent, batch_size=32, shuffle=False)
    
    sentiment_model = ReviewSentimentNet(input_dim=input_dim, output_dim=3)
    y_true_sent, y_pred_sent = run_training_loop(sentiment_model, train_loader_sent, test_loader_sent)
    
    # Map back numbers to strings for evaluation report
    inv_sentiment_map = {v: k for k, v in sentiment_map.items()}
    true_labels_sent = [inv_sentiment_map[i] for i in y_true_sent]
    pred_labels_sent = [inv_sentiment_map[i] for i in y_pred_sent]
    evaluate_scikit_model("Review Sentiment Classifier (PyTorch)", true_labels_sent, pred_labels_sent)
    
    # Save sentiment model weights
    torch.save(sentiment_model.state_dict(), output_dir / 'pytorch_sentiment.pt')
    
    # PyTorch Category Classifier
    train_ds_cat = TextClassificationDataset(X_features[train_idx], y_cat[train_idx])
    test_ds_cat = TextClassificationDataset(X_features[test_idx], y_cat[test_idx])
    train_loader_cat = DataLoader(train_ds_cat, batch_size=32, shuffle=True)
    test_loader_cat = DataLoader(test_ds_cat, batch_size=32, shuffle=False)
    
    category_model = CategoryPredictorNet(input_dim=input_dim, output_dim=6)
    y_true_cat, y_pred_cat = run_training_loop(category_model, train_loader_cat, test_loader_cat)
    
    inv_cat_map = {v: k for k, v in cat_map.items()}
    true_labels_cat = [inv_cat_map[i] for i in y_true_cat]
    pred_labels_cat = [inv_cat_map[i] for i in y_pred_cat]
    evaluate_scikit_model("Attraction Category Predictor (PyTorch)", true_labels_cat, pred_labels_cat)
    
    # Save category model weights
    torch.save(category_model.state_dict(), output_dir / 'pytorch_category.pt')


if __name__ == '__main__':
    # Determine directory paths
    base_dir = Path(__file__).resolve().parent.parent.parent
    csv_path = base_dir / 'data' / 'raw_tourism_data.csv'
    output_dir = base_dir / 'app' / 'ml_models'
    
    if not csv_path.exists():
        print(f"Error: Raw CSV dataset not found at {csv_path}. Please run data_pipeline.py first.")
        exit(1)
        
    df = pd.read_csv(csv_path)
    
    # Train all models
    train_ml_models(df, output_dir)
    train_pytorch_models(df, output_dir)
    
    print("All models trained and saved successfully in app/ml_models/.")
