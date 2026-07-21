import os
from pathlib import Path

# Build paths inside the project
BASE_DIR = Path(__file__).resolve().parent

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'bharat_tourism_secret_key_12345')
    
    # Database Configuration
    DATABASE_DIR = BASE_DIR / 'instance'
    DATABASE_DIR.mkdir(exist_ok=True)
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL', 
        f'sqlite:///{DATABASE_DIR / "bharat_tourism.db"}'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Groq API configuration
    GROQ_API_KEY = os.environ.get('GROQ_API_KEY', '')
    GROQ_MODEL = os.environ.get('GROQ_MODEL', 'llama3-8b-8192')
    
    # Data storage configurations
    DATA_DIR = BASE_DIR / 'data'
    DATA_DIR.mkdir(exist_ok=True)
    RAW_DATA_PATH = DATA_DIR / 'raw_tourism_data.csv'
    
    # ML Models path
    ML_MODEL_DIR = BASE_DIR / 'app' / 'ml_models'
    ML_MODEL_DIR.mkdir(parents=True, exist_ok=True)
    
    # RAG FAISS index path
    FAISS_INDEX_PATH = BASE_DIR / 'app' / 'rag' / 'faiss_index'
    
    # Static visual generation dir
    VISUAL_DIR = BASE_DIR / 'app' / 'static' / 'visual'
    VISUAL_DIR.mkdir(parents=True, exist_ok=True)
