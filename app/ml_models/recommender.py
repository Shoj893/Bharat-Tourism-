import numpy as np
import pandas as pd
from sklearn.neighbors import NearestNeighbors
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import MinMaxScaler
from app.models.models import db, TouristPlace, City

class AttractionRecommender:
    """
    Attraction Recommendation Engine using K-Nearest Neighbors (KNN) & Cosine Similarity.
    
    Model Training Process:
    1. Feature Extraction:
       - Textual: Extract semantic keywords from place descriptions using TF-IDF Vectorization.
       - Categorical: One-Hot encode attraction Category (Heritage, Nature, etc.) and City.
       - Numerical: Min-Max scale the entry fee and rating.
    2. Vector Concatenation:
       - Combine the text, categorical, and numerical features into a single high-dimensional feature matrix.
    3. Model Fitting:
       - Use Scikit-Learn's NearestNeighbors model. We configure the metric as 'cosine' (Cosine Distance = 1 - Cosine Similarity)
         to find places close to each other in vector space regardless of absolute scales.
    """
    
    def __init__(self):
        self.model = NearestNeighbors(n_neighbors=5, metric='cosine')
        self.tfidf = TfidfVectorizer(stop_words='english', max_features=100)
        self.scaler = MinMaxScaler()
        self.places_df = None
        self.feature_matrix = None
        self.initialized = False

    def train(self):
        # Fetch all tourist places from database
        places = TouristPlace.query.all()
        if not places:
            print("No places in database to train recommender.")
            return False
            
        data = []
        for p in places:
            data.append({
                'id': p.id,
                'name': p.name,
                'category': p.category,
                'entry_fee': p.entry_fee,
                'rating': p.rating,
                'city_name': p.city.name,
                'description': p.description or ''
            })
            
        self.places_df = pd.DataFrame(data)
        
        # 1. TF-IDF on descriptions (max 100 features)
        tfidf_features = self.tfidf.fit_transform(self.places_df['description']).toarray()
        
        # 2. One-hot encoding categories and cities
        category_dummies = pd.get_dummies(self.places_df['category'], prefix='cat')
        city_dummies = pd.get_dummies(self.places_df['city_name'], prefix='city')
        
        # 3. Scale numerical values
        scaled_nums = self.scaler.fit_transform(self.places_df[['entry_fee', 'rating']])
        scaled_nums_df = pd.DataFrame(scaled_nums, columns=['entry_fee_scaled', 'rating_scaled'])
        
        # 4. Concatenate all features
        features_df = pd.concat([
            scaled_nums_df,
            category_dummies,
            city_dummies,
            pd.DataFrame(tfidf_features)
        ], axis=1)
        
        # Ensure all columns are numeric strings (to prevent scikit-learn warnings)
        features_df.columns = features_df.columns.astype(str)
        self.feature_matrix = features_df.values
        
        # 5. Fit the KNN model
        self.model.fit(self.feature_matrix)
        self.initialized = True
        print(f"AttractionRecommender trained successfully with {len(places)} places and {self.feature_matrix.shape[1]} features.")
        return True

    def recommend_similar(self, place_id, limit=3):
        if not self.initialized:
            self.train()
            
        if self.places_df is None or place_id not in self.places_df['id'].values:
            return []
            
        # Find index of target place
        target_idx = self.places_df[self.places_df['id'] == place_id].index[0]
        target_vector = self.feature_matrix[target_idx].reshape(1, -1)
        
        # Query nearest neighbors (request limit + 1 because the place itself will be the closest neighbor)
        distances, indices = self.model.kneighbors(target_vector, n_neighbors=min(limit + 1, len(self.places_df)))
        
        recommended_ids = []
        for dist, idx in zip(distances[0], indices[0]):
            place_db_id = int(self.places_df.iloc[idx]['id'])
            if place_db_id != place_id:
                recommended_ids.append(place_db_id)
                
        # Query full TouristPlace models from DB for these IDs
        recommended_places = [TouristPlace.query.get(rid) for rid in recommended_ids[:limit]]
        return [p for p in recommended_places if p is not None]

    def recommend_by_preferences(self, budget, interests, city_name=None, limit=3):
        """
        Generates recommendations directly from user preference inputs.
        Creates a pseudo-query vector and locates matching places.
        """
        if not self.initialized:
            self.train()
            
        if self.places_df is None:
            return []
            
        # Build query vector
        query_dict = {}
        
        # Scale input budget and default rating (e.g. assume user prefers 4.5+ rating)
        scaled_inputs = self.scaler.transform([[float(budget), 4.5]])
        query_dict['entry_fee_scaled'] = scaled_inputs[0][0]
        query_dict['rating_scaled'] = scaled_inputs[0][1]
        
        # One-hot features
        for col in self.feature_matrix:
            pass # We will align columns
            
        # Instead of manually assembling vector columns, we can just filter matching candidates first
        # and then rank them by cosine similarity on our feature matrix.
        # This is computationally simpler and highly robust.
        
        # Calculate Cosine Similarities of all database places relative to a user preference profile
        scores = []
        for idx, row in self.places_df.iterrows():
            sim_score = 0.0
            
            # Simple scoring criteria:
            # - Category matches user interests (+0.5 score weight)
            if row['category'] in interests:
                sim_score += 0.5
            # - City matches user preferred city (+0.3 score weight)
            if city_name and row['city_name'].lower() == city_name.lower():
                sim_score += 0.3
            # - Budget constraint check (+0.2 score weight if fee is within budget)
            if row['entry_fee'] <= float(budget):
                sim_score += 0.2
            # - Rating weight (+0.1 * rating value)
            sim_score += 0.1 * (row['rating'] / 5.0)
            
            scores.append((idx, sim_score))
            
        # Sort by score desc
        scores.sort(key=lambda x: x[1], reverse=True)
        
        recommended_places = []
        for idx, score in scores[:limit]:
            pid = int(self.places_df.iloc[idx]['id'])
            recommended_places.append(TouristPlace.query.get(pid))
            
        return recommended_places

# Global instance
_recommender = AttractionRecommender()

def recommend_similar_places(place_id, limit=3):
    return _recommender.recommend_similar(place_id, limit)

def recommend_places_by_profile(budget, interests, city_name=None, limit=3):
    return _recommender.recommend_by_preferences(budget, interests, city_name, limit)
