import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Flask
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key')
    DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'
    
    # Database
    SQLALCHEMY_DATABASE_URI = os.getenv(
        'DATABASE_URL',
        'postgresql://booking_user:booking_pass@postgres:5432/booking_db'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False

    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,        
        'pool_recycle': 300,
        'pool_size': 10,
        'max_overflow': 20,
        'connect_args': {
            'connect_timeout': 10,
            'options': '-c statement_timeout=30000'
        }
    }
    
    # Keycloak
    KEYCLOAK_URL = os.getenv('KEYCLOAK_URL', 'http://keycloak:8080')
    KEYCLOAK_URL_EXTERNAL = os.getenv('KEYCLOAK_URL_EXTERNAL', 'http://localhost:8080')
    KEYCLOAK_REALM = os.getenv('KEYCLOAK_REALM', 'booking-realm')
    KEYCLOAK_CLIENT_ID = os.getenv('KEYCLOAK_CLIENT_ID', 'booking-client')
    KEYCLOAK_CLIENT_SECRET = os.getenv('KEYCLOAK_CLIENT_SECRET', '')

    # Redis
    REDIS_URL = os.getenv('REDIS_URL', 'redis://redis:6379')
    
    # Inter-service URLs
    STUDIO_SERVICE_URL = os.getenv('STUDIO_SERVICE_URL', 'http://studio-service:5001')
    BOOKING_SERVICE_URL = os.getenv('BOOKING_SERVICE_URL', 'http://booking-service:5002')
    SEARCH_SERVICE_URL = os.getenv('SEARCH_SERVICE_URL', 'http://search-service:5003')
    
    # ElasticSearch
    ELASTICSEARCH_URL = os.getenv('ELASTICSEARCH_URL', 'http://elasticsearch:9200')

    STUDIO_SERVICE_URL = os.getenv('STUDIO_SERVICE', 'http://localhost:5001')