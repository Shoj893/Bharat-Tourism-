import os
import sys

# Ensure project root is in python path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from app import create_app
from app.models.models import db, TouristPlace, User, Review
from app.ml_models.recommender import recommend_similar_places, recommend_places_by_profile
from app.ml_models.crowd_predict import predict_crowd_level
from app.ml_models.pytorch_dl import predict_sentiment, predict_category
from app.rag.chatbot import query_rag_assistant
from app.ai.planner import generate_trip_itinerary

def test_database_and_models():
    print("=== Testing Database Initialization ===")
    app = create_app()
    with app.app_context():
        # Check place count
        places = TouristPlace.query.all()
        print(f"Total tourist places in database: {len(places)}")
        assert len(places) > 0, "Database must contain seeded attractions."
        
        # Check user count
        users = User.query.all()
        print(f"Total registered users: {len(users)}")
        assert len(users) > 0, "Database must contain default user."
        
        # Check review count
        reviews = Review.query.all()
        print(f"Total visitor reviews: {len(reviews)}")
        assert len(reviews) > 0, "Database must contain reviews."
        
        print("Database Verification: PASSED\n")


def test_recommendation_engine():
    print("=== Testing Recommendation Engine ===")
    app = create_app()
    with app.app_context():
        # Test similar place recommendations
        similar = recommend_similar_places(1, limit=2)
        print(f"Similar places to Place ID 1: {[p.name for p in similar]}")
        assert len(similar) > 0, "Should return similar attractions."
        
        # Test profile matching
        profile = recommend_places_by_profile(budget=100.0, interests=["Heritage", "Nature"], limit=2)
        print(f"Profile recommendations: {[p.name for p in profile]}")
        assert len(profile) > 0, "Should return preferences-matched attractions."
        
        print("Recommendation Engine Verification: PASSED\n")


def test_crowd_prediction():
    print("=== Testing Crowd Prediction ===")
    app = create_app()
    with app.app_context():
        # Test Random Forest prediction
        crowd_lvl = predict_crowd_level(place_id=1, day_of_week="Saturday", month="December", is_holiday=True)
        print(f"Predicted Crowd Level (Saturday, Dec, Holiday=True): {crowd_lvl}")
        assert crowd_lvl in ["Low", "Medium", "High"], "Should return Low/Medium/High label."
        
        print("Crowd Prediction Verification: PASSED\n")


def test_pytorch_deep_learning():
    print("=== Testing PyTorch Deep Learning Models ===")
    
    # Test Review Sentiment classification
    sent, score = predict_sentiment("The Taj Mahal was spectacular! Wonderful architecture.")
    print(f"PyTorch Review Sentiment: {sent} (Score: {score})")
    assert sent in ["Positive", "Neutral", "Negative"], "Should return correct sentiment category."
    
    # Test Attraction Category prediction
    cat = predict_category("A lovely ancient temple with peaceful vibes.")
    print(f"PyTorch Attraction Category: {cat}")
    
    print("PyTorch Verification: PASSED\n")


def test_rag_assistant():
    print("=== Testing RAG Assistant Fallback ===")
    app = create_app()
    with app.app_context():
        ans, docs = query_rag_assistant("Show me places to visit in Agra under 100 entry fee")
        print(f"Query: 'places to visit in Agra under 100 entry fee'")
        print(f"Response: {ans[:200]}...")
        assert len(docs) > 0, "RAG assistant should retrieve sources."
        print("RAG Assistant Verification: PASSED\n")


def test_agentic_planner():
    print("=== Testing Agentic AI Planner Orchestration ===")
    app = create_app()
    with app.app_context():
        itinerary, logs = generate_trip_itinerary(
            city="Jaipur",
            budget="10000",
            days="2",
            interests="Heritage,Nature",
            group_type="Family"
        )
        print(f"Trip to: {itinerary['destination']}")
        print(f"Days Scheduled: {len(itinerary['days'])}")
        print(f"Agent Execution Steps:")
        for log in logs:
            print(f"- {log['agent']}: {log['log']}")
        assert len(itinerary['days']) == 2, "Itinerary should match requested duration."
        print("Agentic AI Planner Verification: PASSED\n")


if __name__ == '__main__':
    print("====================================================")
    print("          STARTING AUTO VERIFICATION SUITE          ")
    print("====================================================\n")
    try:
        test_database_and_models()
        test_recommendation_engine()
        test_crowd_prediction()
        test_pytorch_deep_learning()
        test_rag_assistant()
        test_agentic_planner()
        print("====================================================")
        print("      ALL MODEL AND PIPELINE TESTS PASSED SUCCESS    ")
        print("====================================================")
    except Exception as e:
        print(f"\n[ERROR] Verification failed: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
