from flask import Flask
from flask_login import LoginManager
from config import Config
from app.models.models import db, User

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Initialize extension databases
    db.init_app(app)
    
    # Configure Login Manager
    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.login_message_category = 'info'
    login_manager.init_app(app)
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
        
    # Register Blueprints
    from app.routes.auth import auth as auth_blueprint
    from app.routes.main import main as main_blueprint
    from app.routes.admin import admin as admin_blueprint
    
    app.register_blueprint(auth_blueprint)
    app.register_blueprint(main_blueprint)
    app.register_blueprint(admin_blueprint)
    
    # Context processor to make state list globally available for navbar/search
    @app.context_processor
    def inject_global_vars():
        from app.models.models import State
        try:
            states = State.query.all()
        except Exception:
            states = []
        return dict(states=states)
    
    # Ensure instance and databases exist
    with app.app_context():
        db.create_all()
        
    return app
