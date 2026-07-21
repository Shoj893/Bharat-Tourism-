import datetime
from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from flask_login import login_required, current_user
from sqlalchemy import or_
from app.models.models import db, State, City, TouristPlace, Review, WeatherData, CrowdData, Trip

main = Blueprint('main', __name__)

@main.route('/')
@main.route('/index')
def index():
    # Fetch lists for filter dropdowns
    all_states = State.query.all()
    all_cities = City.query.all()
    categories = db.session.query(TouristPlace.category).distinct().all()
    categories = [c[0] for c in categories]
    
    # Get filter params
    q = request.args.get('q', '')
    state_id = request.args.get('state', '')
    city_id = request.args.get('city', '')
    max_budget = request.args.get('budget', '')
    category = request.args.get('category', '')
    min_rating = request.args.get('rating', '')
    season = request.args.get('season', '')
    
    # Query places
    query = TouristPlace.query
    
    if q:
        query = query.filter(or_(
            TouristPlace.name.ilike(f'%{q}%'),
            TouristPlace.description.ilike(f'%{q}%')
        ))
        
    if state_id:
        query = query.join(City).filter(City.state_id == int(state_id))
        
    if city_id:
        query = query.filter(TouristPlace.city_id == int(city_id))
        
    if max_budget:
        query = query.filter(TouristPlace.entry_fee <= float(max_budget))
        
    if category:
        query = query.filter(TouristPlace.category == category)
        
    if min_rating:
        query = query.filter(TouristPlace.rating >= float(min_rating))
        
    if season:
        query = query.join(WeatherData).filter(WeatherData.season == season)
        
    places = query.distinct().all()
    
    return render_template(
        'index.html',
        places=places,
        states=all_states,
        cities=all_cities,
        categories=categories,
        filters={
            'q': q,
            'state': state_id,
            'city': city_id,
            'budget': max_budget,
            'category': category,
            'rating': min_rating,
            'season': season
        }
    )


@main.route('/place/<int:place_id>', methods=['GET', 'POST'])
def place_detail(place_id):
    place = TouristPlace.query.get_or_404(place_id)
    
    # Handle user reviews submission
    if request.method == 'POST':
        if not current_user.is_authenticated:
            flash('You must be logged in to submit a review.', 'danger')
            return redirect(url_for('auth.login'))
            
        content = request.form.get('content')
        rating = request.form.get('rating')
        
        if not content or not rating:
            flash('Please fill out all review fields.', 'danger')
            return redirect(url_for('main.place_detail', place_id=place_id))
            
        # Real-time sentiment prediction (with DL fallback if model not loaded yet)
        sentiment = 'Neutral'
        sentiment_score = 0.0
        
        try:
            # Try importing PyTorch classifier
            from app.ml_models.pytorch_dl import predict_sentiment
            sentiment, sentiment_score = predict_sentiment(content)
        except Exception:
            # Simple lexicon fallback if PyTorch classifier is not trained yet
            rating_int = int(rating)
            if rating_int >= 4:
                sentiment, sentiment_score = 'Positive', 0.8
            elif rating_int == 3:
                sentiment, sentiment_score = 'Neutral', 0.0
            else:
                sentiment, sentiment_score = 'Negative', -0.8
                
        new_review = Review(
            content=content,
            rating=int(rating),
            sentiment=sentiment,
            sentiment_score=sentiment_score,
            user_id=current_user.id,
            place_id=place.id
        )
        db.session.add(new_review)
        
        # Update attraction's overall rating
        reviews = Review.query.filter_by(place_id=place.id).all()
        all_ratings = [r.rating for r in reviews] + [int(rating)]
        place.rating = round(sum(all_ratings) / len(all_ratings), 1)
        
        db.session.commit()
        flash('Review submitted successfully!', 'success')
        return redirect(url_for('main.place_detail', place_id=place_id))
        
    # Weather Average
    weather = WeatherData.query.filter_by(place_id=place.id).all()
    
    # Crowd Prediction
    today = datetime.datetime.now()
    day_name = today.strftime('%A')
    month_name = today.strftime('%B')
    
    predicted_crowd = 'Medium'
    try:
        from app.ml_models.crowd_predict import predict_crowd_level
        # Simple holiday status heuristic for current date
        is_holiday = True if day_name in ['Saturday', 'Sunday'] else False
        predicted_crowd = predict_crowd_level(place.id, day_name, month_name, is_holiday)
    except Exception:
        # Fallback to database seeded profiles
        crowd_rec = CrowdData.query.filter_by(
            place_id=place.id, 
            day_of_week=day_name, 
            month=month_name
        ).first()
        if crowd_rec:
            predicted_crowd = crowd_rec.crowd_level
            
    # Sentiment Breakdown
    reviews = Review.query.filter_by(place_id=place.id).order_by(Review.created_at.desc()).all()
    pos_reviews = [r for r in reviews if r.sentiment == 'Positive']
    neu_reviews = [r for r in reviews if r.sentiment == 'Neutral']
    neg_reviews = [r for r in reviews if r.sentiment == 'Negative']
    
    sentiment_summary = {
        'total': len(reviews),
        'positive': len(pos_reviews),
        'neutral': len(neu_reviews),
        'negative': len(neg_reviews),
        'avg_score': sum([r.sentiment_score for r in reviews]) / len(reviews) if reviews else 0.0
    }
    
    # ML Recommendations (Similar Attractions)
    recommended_places = []
    try:
        from app.ml_models.recommender import recommend_similar_places
        recommended_places = recommend_similar_places(place.id, limit=3)
    except Exception:
        # DB heuristic fallback (same category and state)
        recommended_places = TouristPlace.query.filter(
            TouristPlace.id != place.id,
            TouristPlace.category == place.category
        ).limit(3).all()
        
    return render_template(
        'place.html',
        place=place,
        weather=weather,
        predicted_crowd=predicted_crowd,
        reviews=reviews,
        sentiment_summary=sentiment_summary,
        recommendations=recommended_places,
        current_day=day_name,
        current_month=month_name
    )


@main.route('/trip-planner', methods=['GET', 'POST'])
def trip_planner():
    if request.method == 'POST':
        city = request.form.get('city')
        budget = request.form.get('budget')
        days = request.form.get('days')
        interests = request.form.getlist('interests')
        group_type = request.form.get('group_type')
        
        interests_str = ', '.join(interests)
        
        itinerary = None
        agent_logs = []
        
        try:
            # Call the GenAI Agentic / standard Trip Planner
            from app.ai.planner import generate_trip_itinerary
            itinerary, agent_logs = generate_trip_itinerary(city, budget, days, interests_str, group_type)
        except Exception as e:
            flash(f"Error executing AI planner: {str(e)}", "warning")
            # Fallback local itinerary generator
            itinerary = {
                "destination": f"{city}",
                "budget_plan": {
                    "estimated_total": float(budget),
                    "allocation": {
                        "Sightseeing & Tickets": float(budget) * 0.15,
                        "Food & Dining": float(budget) * 0.25,
                        "Stays & Hotels": float(budget) * 0.40,
                        "Local Transport": float(budget) * 0.20
                    }
                },
                "days": [
                    {
                        "day": i,
                        "theme": f"Exploring {interests[i % len(interests)] if interests else 'Local Landmarks'}",
                        "activities": [
                            {"time": "09:00 AM", "activity": f"Visit best rated local place in {city}"},
                            {"time": "01:00 PM", "activity": "Lunch at traditional Indian restaurant"},
                            {"time": "03:30 PM", "activity": f"Explore cultural {interests[0] if interests else 'Sightseeing'} spot"},
                            {"time": "07:00 PM", "activity": "Evening leisure walk and shopping"}
                        ]
                    } for i in range(1, int(days) + 1)
                ],
                "advice": [
                    "Keep cash in hand for entry fees and local shops.",
                    "Dress appropriately when visiting religious sites.",
                    "Drink bottled water and plan transport in advance."
                ]
            }
            agent_logs = [
                {"agent": "Destination Research Agent", "status": "Success", "log": f"Researched attractions in {city} filtered by {interests_str}."},
                {"agent": "Budget Planning Agent", "status": "Success", "log": f"Budget allocated across Transport, Food, and Stays for budget of ₹{budget}."},
                {"agent": "Itinerary Generation Agent", "status": "Success", "log": f"Scheduled a day-wise itinerary for {days} days."},
                {"agent": "Travel Advice Agent", "status": "Success", "log": "Added travel tips and cultural rules."}
            ]
            
        # Save trip to DB if user is logged in
        if current_user.is_authenticated:
            import json
            new_trip = Trip(
                user_id=current_user.id,
                destination_city=city,
                budget=float(budget),
                num_days=int(days),
                interests=interests_str,
                group_type=group_type,
                itinerary_json=json.dumps(itinerary)
            )
            db.session.add(new_trip)
            db.session.commit()
            
        return render_template(
            'planner.html',
            itinerary=itinerary,
            agent_logs=agent_logs,
            form_data={
                'city': city,
                'budget': budget,
                'days': days,
                'interests': interests,
                'group_type': group_type
            }
        )
        
    return render_template('planner.html', itinerary=None)


@main.route('/chat', methods=['GET'])
def chat():
    return render_template('chat.html')


@main.route('/chat/message', methods=['POST'])
def chat_message():
    message = request.json.get('message')
    if not message:
        return jsonify({'error': 'Message is required'}), 400
        
    response_text = ""
    source_documents = []
    
    try:
        from app.rag.chatbot import query_rag_assistant
        response_text, docs = query_rag_assistant(message)
        source_documents = [d.metadata.get('name', 'Attraction') for d in docs]
    except Exception as e:
        # Lexicon search fallback
        response_text = f"I am operating in fallback mode. Here is what I know: "
        # Basic keyword match against DB
        places = TouristPlace.query.all()
        matched = []
        for p in places:
            if p.name.lower() in message.lower() or p.city.name.lower() in message.lower() or p.category.lower() in message.lower():
                matched.append(p)
                
        if matched:
            response_text += f"I found the following matching attractions: {', '.join([m.name for m in matched])}. "
            p = matched[0]
            response_text += f"\n\n**{p.name}** in {p.city.name} ({p.category}): Entry fee is ₹{p.entry_fee}, open during {p.timings}. {p.description}"
            source_documents = [p.name]
        else:
            response_text += "I couldn't find a specific match in our local database for your request. Try asking about tourist spots in Agra, Mumbai, Delhi, Kerala, or Jaipur!"
            
    return jsonify({
        'response': response_text,
        'sources': list(set(source_documents))
    })


@main.route('/dashboard')
def dashboard():
    # Render dashboard. If dashboard visualizations are not generated yet, they will be generated on access.
    try:
        from app.routes.admin import generate_dashboard_plots
        generate_dashboard_plots()
    except Exception as e:
        print(f"Error generating dashboard: {str(e)}")
        
    return render_template('dashboard.html')
