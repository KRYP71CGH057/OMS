from main import db, app
from models import ValidWorkID
import os
import logging

def start_db():
    with app.app_context():
        try:
            # Test database connection
            db.engine.connect()
            logger = app.logger if hasattr(app, 'logger') else logging.getLogger(__name__)
            
            # Create all tables
            db.create_all()
            logger.info("Database tables created successfully")
            
            # Check if workids.txt exists
            if not os.path.exists('workids.txt'):
                logger.warning("workids.txt not found. Creating a default one with sample IDs.")
                with open('workids.txt', 'w') as f:
                    f.write("A001\nM001\nU001\n")
            
            # Initialize valid work IDs
            with open('workids.txt', 'r') as file:
                lines = [line.strip() for line in file.readlines() if line.strip()]
                
                for work_id in lines:
                    # Check if work ID already exists
                    if not ValidWorkID.query.get(work_id):
                        new_workid = ValidWorkID(workid=work_id)
                        db.session.add(new_workid)
                        logger.info(f"Added work ID: {work_id}")
            
            db.session.commit()
            logger.info("Database initialized successfully with work IDs")
        except Exception as e:
            logger.error(f"Database initialization error: {str(e)}")
            # Don't raise - we want the app to start even if DB init fails

if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)
    start_db()