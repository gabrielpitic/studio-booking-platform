import time
from flask import Flask, jsonify
import sys
sys.path.insert(0, '/app/shared')

from shared.extensions import db
from shared.config import Config

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = Config.SQLALCHEMY_ENGINE_OPTIONS

    db.init_app(app)
    
    # Register blueprints
    from routes.auth import auth_bp
    from routes.studios import studios_bp
    from routes.equipment import equipment_bp
    
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(studios_bp, url_prefix='/studios')
    app.register_blueprint(equipment_bp, url_prefix='/equipment')
    
    @app.route('/')
    def index():
        return jsonify({'service': 'studio-service', 'status': 'running'}), 200

    with app.app_context():
        max_tries = 30
        try_count = 0

        while try_count < max_tries:
            try:
                print(f"Attempting to connect to the database (try {try_count + 1}/{max_tries})...")
                db.create_all()
                print("Database connected and tables created successfully.")
                break
            except Exception as e:
                print(f"Database connection failed: {e}")
                try_count += 1
                if try_count >= max_tries:
                    print("Max retries reached. Exiting.")
                    raise e
                time.sleep(2)

    return app

if __name__ == '__main__':
    app = create_app()

    app.run(host='0.0.0.0', port=5001, debug=True)