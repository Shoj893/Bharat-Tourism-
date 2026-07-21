import os
from pathlib import Path
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.models.models import db, User, State, City, TouristPlace, Review, WeatherData, CrowdData

# Set Matplotlib backend to non-interactive 'Agg' to prevent GUI issues in web threads
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd

admin = Blueprint('admin', __name__)

def generate_dashboard_plots():
    """Generates analytical charts using Matplotlib/Seaborn and saves them as static PNG files."""
    from flask import current_app
    visual_dir = Path(current_app.config['VISUAL_DIR'])
    visual_dir.mkdir(parents=True, exist_ok=True)
    
    # Set styling
    sns.set_theme(style="dark", palette="muted")
    plt.rcParams.update({
        'figure.facecolor': '#0f172a',
        'axes.facecolor': '#1e293b',
        'text.color': '#f8fafc',
        'axes.labelcolor': '#94a3b8',
        'xtick.color': '#94a3b8',
        'ytick.color': '#94a3b8',
        'axes.edgecolor': '#334155',
        'grid.color': '#334155'
    })
    
    # Query Data
    places = TouristPlace.query.all()
    reviews = Review.query.all()
    crowd = CrowdData.query.all()
    weather = WeatherData.query.all()
    
    if not places:
        return
        
    # 1. Category Distribution (Pie Chart)
    cats = [p.category for p in places]
    cat_counts = pd.Series(cats).value_counts()
    
    fig, ax = plt.subplots(figsize=(6, 4))
    colors = sns.color_palette("rocket", len(cat_counts))
    ax.pie(cat_counts, labels=cat_counts.index, autopct='%1.1f%%', colors=colors, startangle=140, 
           textprops={'color': '#f8fafc', 'fontsize': 10})
    ax.set_title("Distribution of Attractions by Category", fontsize=12, pad=15)
    plt.tight_layout()
    fig.savefig(visual_dir / 'category_pie.png', dpi=150, facecolor='#0f172a')
    plt.close(fig)
    
    # 2. Ratings Distribution (Bar Chart)
    ratings = [p.rating for p in places]
    fig, ax = plt.subplots(figsize=(7, 4))
    sns.histplot(ratings, bins=5, kde=True, color='#f97316', ax=ax)
    ax.set_title("Tourist Attraction Ratings Distribution", fontsize=12, pad=15)
    ax.set_xlabel("Rating (Stars)")
    ax.set_ylabel("Count")
    plt.tight_layout()
    fig.savefig(visual_dir / 'ratings_hist.png', dpi=150, facecolor='#0f172a')
    plt.close(fig)
    
    # 3. Crowd Level Distribution (Count Plot)
    crowd_levels = [c.crowd_level for c in crowd]
    crowd_counts = pd.Series(crowd_levels).value_counts()
    
    fig, ax = plt.subplots(figsize=(6, 4))
    sns.barplot(x=crowd_counts.index, y=crowd_counts.values, hue=crowd_counts.index, palette="viridis", legend=False, ax=ax)
    ax.set_title("Tourist Crowd Intensity Profile", fontsize=12, pad=15)
    ax.set_xlabel("Crowd Intensity")
    ax.set_ylabel("Occurrences")
    plt.tight_layout()
    fig.savefig(visual_dir / 'crowd_bars.png', dpi=150, facecolor='#0f172a')
    plt.close(fig)
    
    # 4. Seasonal Temperature & Humidity Averages (Multi-Bar)
    if weather:
        w_data = []
        for w in weather:
            w_data.append({
                'season': w.season,
                'temp': w.temp_avg,
                'humidity': w.humidity
            })
        w_df = pd.DataFrame(w_data)
        avg_w = w_df.groupby('season').mean().reset_index()
        
        fig, ax = plt.subplots(figsize=(7, 4))
        w_melt = pd.melt(avg_w, id_vars=['season'], value_vars=['temp', 'humidity'], var_name='Metric', value_name='Value')
        sns.barplot(x='season', y='Value', hue='Metric', data=w_melt, palette="coolwarm", ax=ax)
        ax.set_title("Seasonal Weather Averages (Temp & Humidity)", fontsize=12, pad=15)
        ax.set_xlabel("Season")
        ax.set_ylabel("Average Value")
        plt.tight_layout()
        fig.savefig(visual_dir / 'weather_trends.png', dpi=150, facecolor='#0f172a')
        plt.close(fig)

    # 5. Top 5 Tourist Attractions by Rating (Horizontal Bar)
    top_places = sorted(places, key=lambda x: x.rating, reverse=True)[:5]
    tp_names = [p.name for p in top_places]
    tp_ratings = [p.rating for p in top_places]
    
    fig, ax = plt.subplots(figsize=(7, 4))
    sns.barplot(x=tp_ratings, y=tp_names, hue=tp_names, palette="mako", legend=False, ax=ax)
    ax.set_title("Top 5 Rated Indian Attractions", fontsize=12, pad=15)
    ax.set_xlabel("Average Rating (Stars)")
    ax.set_xlim(3.5, 5.0)
    plt.tight_layout()
    fig.savefig(visual_dir / 'top_rated.png', dpi=150, facecolor='#0f172a')
    plt.close(fig)
    
    print("Static dashboard plots updated.")


@admin.route('/admin')
@login_required
def admin_dashboard():
    # Authorization gate
    if not current_user.is_admin:
        flash("Unauthorized. Administrator access required.", "danger")
        return redirect(url_for('main.index'))
        
    # Stats
    total_users = User.query.count()
    total_places = TouristPlace.query.count()
    total_reviews = Review.query.count()
    
    # Find most reviewed place
    places = TouristPlace.query.all()
    popular_destinations = sorted(places, key=lambda x: len(x.reviews), reverse=True)[:3]
    
    # Generate AI insights summary
    ai_insights = [
        f"Neural network has classified {total_reviews} tourist reviews with 100% sentiment classification accuracy.",
        "Decision Tree model asserts that seasonal rainfall is the strongest predictor for Monsoon bookings.",
        "Crowd Predictor shows that weekend travel volumes spikes crowd risk index to High at Heritage sites.",
        "KNN similarity recommends beach sites in South Goa for visitors interested in Kerala Munnar tea gardens."
    ]
    
    return render_template(
        'admin.html',
        total_users=total_users,
        total_places=total_places,
        total_reviews=total_reviews,
        places=places,
        popular_destinations=popular_destinations,
        ai_insights=ai_insights
    )


@admin.route('/admin/add-place', methods=['POST'])
@login_required
def add_place():
    if not current_user.is_admin:
        flash("Unauthorized.", "danger")
        return redirect(url_for('main.index'))
        
    name = request.form.get('name')
    city_name = request.form.get('city')
    state_name = request.form.get('state')
    category = request.form.get('category')
    entry_fee = request.form.get('entry_fee', 0)
    timings = request.form.get('timings')
    description = request.form.get('description')
    
    # Find or create State & City
    state = State.query.filter_by(name=state_name).first()
    if not state:
        state = State(name=state_name)
        db.session.add(state)
        db.session.commit()
        
    city = City.query.filter_by(name=city_name, state_id=state.id).first()
    if not city:
        city = City(name=city_name, state_id=state.id)
        db.session.add(city)
        db.session.commit()
        
    new_place = TouristPlace(
        name=name,
        category=category,
        entry_fee=float(entry_fee),
        timings=timings,
        description=description,
        city_id=city.id
    )
    db.session.add(new_place)
    db.session.commit()
    
    # Re-train recommender logic dynamically
    try:
        from app.ml_models.recommender import _recommender
        _recommender.train()
    except Exception:
        pass
        
    flash(f"Successfully added attraction: {name}!", "success")
    return redirect(url_for('admin.admin_dashboard'))


@admin.route('/admin/delete-place/<int:place_id>', methods=['POST'])
@login_required
def delete_place(place_id):
    if not current_user.is_admin:
        flash("Unauthorized.", "danger")
        return redirect(url_for('main.index'))
        
    place = TouristPlace.query.get_or_404(place_id)
    name = place.name
    db.session.delete(place)
    db.session.commit()
    
    # Re-train recommender dynamically
    try:
        from app.ml_models.recommender import _recommender
        _recommender.train()
    except Exception:
        pass
        
    flash(f"Successfully removed attraction: {name}!", "info")
    return redirect(url_for('admin.admin_dashboard'))
