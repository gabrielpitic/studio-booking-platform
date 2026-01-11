from flask import Flask, jsonify
import sys
sys.path.insert(0, '/app/shared')

from shared.extensions import db
from shared.config import Config

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    db.init_app(app)
    
    # Register blueprints
    from routes.bookings import bookings_bp
    app.register_blueprint(bookings_bp, url_prefix='/bookings')
    
    @app.route('/')
    def index():
        return jsonify({'service': 'booking-service', 'status': 'running'}), 200
    
    @app.route('/health')
    def health():
        return jsonify({'status': 'healthy'}), 200

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5002, debug=True)
