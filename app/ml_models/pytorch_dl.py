import os
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
import joblib
import numpy as np

# Set seed for reproducibility
torch.manual_seed(42)

class TextClassificationDataset(Dataset):
    """Custom PyTorch Dataset for loading TF-IDF matrices and integer targets."""
    def __init__(self, X, y):
        self.X = torch.tensor(X, dtype=torch.float32)
        self.y = torch.tensor(y, dtype=torch.long)
        
    def __len__(self):
        return len(self.y)
        
    def __getitem__(self, idx):
        return self.X[idx], self.y[idx]


# PyTorch Neural Network Architectures
class ReviewSentimentNet(nn.Module):
    """Deep Learning Multi-layer Perceptron (MLP) for Review Sentiment Classification."""
    def __init__(self, input_dim, hidden_dim=64, output_dim=3):
        super(ReviewSentimentNet, self).__init__()
        self.network = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, output_dim)
        )
        
    def forward(self, x):
        return self.network(x)


class CategoryPredictorNet(nn.Module):
    """Deep Learning Multi-layer Perceptron (MLP) for Attraction Category Prediction."""
    def __init__(self, input_dim, hidden_dim=64, output_dim=6):
        super(CategoryPredictorNet, self).__init__()
        self.network = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, output_dim)
        )
        
    def forward(self, x):
        return self.network(x)


# Inference Helpers (loaded dynamically during runtime)
class PyTorchInference:
    def __init__(self):
        self.sentiment_model = None
        self.category_model = None
        self.vectorizer = None
        self.sentiment_labels = ["Negative", "Neutral", "Positive"]
        self.category_labels = ["Heritage", "Nature", "Religious", "Beach", "Wildlife", "Adventure"]
        self.loaded = False
        
    def load_models(self):
        model_dir = Path(__file__).resolve().parent
        
        vectorizer_path = model_dir / 'pytorch_tfidf.joblib'
        sentiment_path = model_dir / 'pytorch_sentiment.pt'
        category_path = model_dir / 'pytorch_category.pt'
        
        if vectorizer_path.exists() and sentiment_path.exists() and category_path.exists():
            try:
                self.vectorizer = joblib.load(vectorizer_path)
                input_dim = len(self.vectorizer.get_feature_names_out())
                
                # Rebuild and load sentiment model weights
                self.sentiment_model = ReviewSentimentNet(input_dim)
                self.sentiment_model.load_state_dict(torch.load(sentiment_path, map_location=torch.device('cpu')))
                self.sentiment_model.eval()
                
                # Rebuild and load category model weights
                self.category_model = CategoryPredictorNet(input_dim)
                self.category_model.load_state_dict(torch.load(category_path, map_location=torch.device('cpu')))
                self.category_model.eval()
                
                self.loaded = True
                print("PyTorch deep learning models loaded successfully.")
            except Exception as e:
                print(f"Error loading PyTorch models: {str(e)}")
                self.loaded = False
        else:
            self.loaded = False

    def predict_sentiment(self, text):
        if not self.loaded:
            self.load_models()
            
        if not self.loaded or self.vectorizer is None:
            # Lexicon fallback if not trained yet
            return "Neutral", 0.0
            
        # Vectorize input text
        features = self.vectorizer.transform([text]).toarray()
        features_tensor = torch.tensor(features, dtype=torch.float32)
        
        with torch.no_grad():
            outputs = self.sentiment_model(features_tensor)
            probabilities = torch.softmax(outputs, dim=1).numpy()[0]
            pred_class = np.argmax(probabilities)
            
        # Map class to score: Positive -> 0.8, Neutral -> 0.0, Negative -> -0.8
        sentiment = self.sentiment_labels[pred_class]
        score = 0.8 if sentiment == "Positive" else (-0.8 if sentiment == "Negative" else 0.0)
        return sentiment, score

    def predict_category(self, text):
        if not self.loaded:
            self.load_models()
            
        if not self.loaded or self.vectorizer is None:
            return "Heritage"
            
        features = self.vectorizer.transform([text]).toarray()
        features_tensor = torch.tensor(features, dtype=torch.float32)
        
        with torch.no_grad():
            outputs = self.category_model(features_tensor)
            pred_class = torch.argmax(outputs, dim=1).item()
            
        return self.category_labels[pred_class]

from pathlib import Path
_inference = PyTorchInference()

def predict_sentiment(text):
    return _inference.predict_sentiment(text)

def predict_category(text):
    return _inference.predict_category(text)
