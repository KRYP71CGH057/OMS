import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-here'
    
    # Handle both SQLite for dev and PostgreSQL for production
    if os.environ.get('DATABASE_URL'):
        # Render provides DATABASE_URL in this format: postgres://user:password@host:port/database
        # SQLAlchemy needs postgresql:// instead of postgres://
        SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL').replace("postgres://", "postgresql://", 1)
    else:
        # For local development with SQLite
        SQLALCHEMY_DATABASE_URI = 'sqlite:///database.db'
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False  # Set to True for debugging SQL queries