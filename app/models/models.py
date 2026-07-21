from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(db.Model, UserMixin):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    reviews = db.relationship('Review', backref='user', lazy=True)
    trips = db.relationship('Trip', backref='user', lazy=True)
    recommendations = db.relationship('Recommendation', backref='user', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class State(db.Model):
    __tablename__ = 'states'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    
    # Relationships
    cities = db.relationship('City', backref='state', lazy=True)


class City(db.Model):
    __tablename__ = 'cities'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    state_id = db.Column(db.Integer, db.ForeignKey('states.id'), nullable=False)
    
    # Relationships
    places = db.relationship('TouristPlace', backref='city', lazy=True)


class TouristPlace(db.Model):
    __tablename__ = 'tourist_places'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    history = db.Column(db.Text, nullable=True)
    timings = db.Column(db.String(100), nullable=True)
    entry_fee = db.Column(db.Float, default=0.0)
    category = db.Column(db.String(100), nullable=False)  # Heritage, Nature, Religious, Beach, Adventure, Wildlife
    rating = db.Column(db.Float, default=4.0)
    city_id = db.Column(db.Integer, db.ForeignKey('cities.id'), nullable=False)
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    image_url = db.Column(db.String(300), nullable=True)
    
    # Relationships
    reviews = db.relationship('Review', backref='place', lazy=True, cascade="all, delete-orphan")
    weather_data = db.relationship('WeatherData', backref='place', lazy=True, cascade="all, delete-orphan")
    crowd_data = db.relationship('CrowdData', backref='place', lazy=True, cascade="all, delete-orphan")


class Review(db.Model):
    __tablename__ = 'reviews'
    
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    sentiment = db.Column(db.String(20), default='Neutral')  # Positive, Neutral, Negative
    sentiment_score = db.Column(db.Float, default=0.0)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    place_id = db.Column(db.Integer, db.ForeignKey('tourist_places.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Trip(db.Model):
    __tablename__ = 'trips'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    destination_city = db.Column(db.String(100), nullable=False)
    budget = db.Column(db.Float, nullable=False)
    num_days = db.Column(db.Integer, nullable=False)
    interests = db.Column(db.String(200), nullable=False)  # comma separated
    group_type = db.Column(db.String(50), nullable=False)   # Solo, Couple, Family, Friends
    itinerary_json = db.Column(db.Text, nullable=True)      # day wise plans
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Recommendation(db.Model):
    __tablename__ = 'recommendations'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    place_id = db.Column(db.Integer, db.ForeignKey('tourist_places.id'), nullable=False)
    score = db.Column(db.Float, nullable=False)
    reason = db.Column(db.String(200), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship for place access
    place = db.relationship('TouristPlace')


class WeatherData(db.Model):
    __tablename__ = 'weather_data'
    
    id = db.Column(db.Integer, primary_key=True)
    place_id = db.Column(db.Integer, db.ForeignKey('tourist_places.id'), nullable=False)
    season = db.Column(db.String(50), nullable=False)        # Summer, Winter, Monsoon
    temp_avg = db.Column(db.Float, nullable=False)           # in Celsius
    humidity = db.Column(db.Float, nullable=False)           # in percentage
    rainfall = db.Column(db.Float, nullable=False)           # in mm


class CrowdData(db.Model):
    __tablename__ = 'crowd_data'
    
    id = db.Column(db.Integer, primary_key=True)
    place_id = db.Column(db.Integer, db.ForeignKey('tourist_places.id'), nullable=False)
    day_of_week = db.Column(db.String(20), nullable=False)   # Monday, Tuesday, etc.
    month = db.Column(db.String(20), nullable=False)         # January, etc.
    is_holiday = db.Column(db.Boolean, nullable=False)
    season = db.Column(db.String(50), nullable=False)        # Summer, Winter, Monsoon
    crowd_level = db.Column(db.String(20), default='Medium') # Low, Medium, High
