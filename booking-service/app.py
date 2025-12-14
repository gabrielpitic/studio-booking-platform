from flask import Flask, render_template, session, jsonify
from extensions import db
from config import Config
import time
import sys

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    db.init_app(app)
    
    # Register blueprints
    from routes.auth import auth_bp
    from routes.studios import studios_bp
    from routes.equipment import equipment_bp
    from routes.bookings import bookings_bp
    
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(studios_bp, url_prefix='/studios')
    app.register_blueprint(equipment_bp, url_prefix='/equipment')
    app.register_blueprint(bookings_bp, url_prefix='/bookings')
    
    # Register root route
    @app.route('/')
    def index():
        user_info = session.get('user_info')
        
        if not user_info:
            return jsonify({
                'message': 'Welcome to the Studio Booking Platform. Please log in to continue.'
            }), 200
        
        from models import Studio
        studios = Studio.query.filter_by(is_active=True).all()
        
        return jsonify({
            'message': f'Welcome {user_info.get("preferred_username", "User")}!',
            'studios': [
                {
                    'id': studio.id,
                    'name': studio.name,
                    'description': studio.description,
                    'address': studio.address,
                    'city': studio.city,
                    'price_per_hour': studio.price_per_hour
                } for studio in studios
            ]
        }), 200

if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=8000, debug=True, use_reloader=False)