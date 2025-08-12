# Import token functions from check.py
from check import generate_token, check_token


import os
import logging
from flask import Flask, render_template, redirect, request, make_response, url_for, flash, send_file
from io import BytesIO
from werkzeug.utils import secure_filename
import hashlib
from flask_migrate import Migrate

# Import configuration and models
from config import Config
from models import db, ValidWorkID, User, File  # Import db here

app = Flask(__name__)
app.config.from_object(Config)

# Initialize database and migration
db.init_app(app)
migrate = Migrate(app, db)

# Set up logging
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

# Global variable for current user (consider using Flask-Login for production)
user = ['']

# Allowed file extensions
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 'zip', 'doc', 'docx'}


def start_db():
    with app.app_context():
        try:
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

if __name__ == "__main__":
    start_db()


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/')
def front_page():
    return render_template('Login.html')


@app.route('/login', methods=['POST', 'GET'])
def login():
    if request.method == 'POST':
        try:
            WorkID = request.form['WorkID']
            Password = request.form['Password']

            # Hash the password
            hashed_password = hashlib.sha256(Password.encode()).hexdigest()

            # Query using SQLAlchemy
            user_obj = User.query.filter_by(workid=WorkID, password=hashed_password).first()
            
            if not user_obj:
                return render_template("NoMatchingUser.html")

            token = generate_token(WorkID)
            user[0] = WorkID

            # Check user role
            if WorkID[0] == 'A':
                response = make_response(redirect("/AdminMainPage"))
            elif WorkID[0] == 'M':
                response = make_response(redirect("/ManagerMainPage"))
            else:
                response = make_response(redirect("/UserMainPage"))
                
            response.set_cookie('AuthToken', token)
            return response

        except Exception as e:
            logger.error(f"Login error: {e}")
            return render_template("Error.html")


@app.route('/signup', methods=['POST', 'GET'])
def signup():
    return render_template('SignUp.html')


@app.route('/signupvalid', methods=['POST', 'GET'])
def signupvalid():
    if request.method == 'POST':
        try:
            firstName = request.form['First']
            lastName = request.form['Last']
            WorkID = request.form['WorkID']
            password = request.form['Password']
            confirm_pass = request.form['ConfirmPassword']
            
            # Check if the user is Admin, Manager, or User
            if WorkID[0] == 'A':
                role = 'Admin'
            elif WorkID[0] == 'M':
                role = 'Manager'
            else:
                role = 'User'
                
            user[0] = WorkID
            hashed_password = hashlib.sha256(password.encode()).hexdigest()

            # Check if WORKID is valid
            valid_workid = ValidWorkID.query.get(WorkID)
            if not valid_workid:
                return render_template('InvalidWorkID.html')

            # Check if WorkID is already in the database
            existing_user = User.query.get(WorkID)
            if existing_user:
                return render_template('InvalidWorkID.html')

            # If password and confirm password match, create the user
            if password == confirm_pass:
                new_user = User(
                    workid=WorkID,
                    first=firstName,
                    last=lastName,
                    password=hashed_password,
                    role=role
                )
                db.session.add(new_user)
                db.session.commit()

            return redirect("/")

        except Exception as e:
            logger.error(f"Signup error: {e}")
            db.session.rollback()
            return render_template('Error.html')


@app.route('/UserMainPage', methods=['POST', 'GET'])
def UserMain():
    session_token = request.cookies.get('AuthToken')

    if not check_token(session_token, user[0]):
        return render_template('TokenError.html')

    # Fetch all files ordered by ID descending
    files = File.query.order_by(File.fileid.desc()).all()

    return render_template('UserMainPage.html', Files=files)


@app.route('/ManagerMainPage', methods=['POST', 'GET'])
def ManagerMain():
    session_token = request.cookies.get('AuthToken')
    if not check_token(session_token, user[0]):
        return render_template('TokenError.html')

    # Fetch all files ordered by ID descending
    files = File.query.order_by(File.fileid.desc()).all()

    return render_template('ManagerMainPage.html', Files=files)


@app.route('/AdminMainPage', methods=['POST', 'GET'])
def AdminMain():
    session_token = request.cookies.get('AuthToken')
    if not check_token(session_token, user[0]):
        return render_template('TokenError.html')

    # Fetch all users and files
    users = User.query.all()
    files = File.query.order_by(File.fileid.desc()).all()

    return render_template('AdminMainPage.html', Users=users, Files=files)


@app.route('/uploadfile', methods=['POST', 'GET'])
def uploadfile():
    if request.method == 'POST':
        session_token = request.cookies.get('AuthToken')
        if not check_token(session_token, user[0]):
            return render_template('TokenError.html')

        # Check if the post request has the file part
        if 'file' not in request.files:
            flash('No file part')
            return redirect(request.url)

        file = request.files['file']

        # If the user does not select a file
        if file.filename == '':
            flash('No selected file')
            return redirect(request.url)

        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            # Read the file content
            file_data = file.read()
            
            # Save to database using SQLAlchemy
            new_file = File(
                filename=filename,
                filedata=file_data,
                workid=user[0]
            )
            db.session.add(new_file)
            db.session.commit()

        # Redirect based on user role
        if user[0][0] == 'A':
            return redirect(url_for('AdminMain'))
        elif user[0][0] == 'M':
            return redirect(url_for('ManagerMain'))
    
    return render_template('UploadFile.html')


@app.route('/download/<int:file_id>')
def downloadfile(file_id):
    file_obj = File.query.get(file_id)
    if not file_obj:
        return "File not found", 404
        
    return send_file(
        BytesIO(file_obj.filedata),
        download_name=file_obj.filename,
        as_attachment=True
    )


@app.route('/deletefile/<int:file_id>')
def deletefile(file_id):
    file_obj = File.query.get(file_id)
    if file_obj:
        db.session.delete(file_obj)
        db.session.commit()
    
    return redirect(request.referrer)


@app.route('/EditWorkID', methods=['POST', 'GET'])
def EditWorkID():
    if request.method == 'POST':
        session_token = request.cookies.get('AuthToken')
        if not check_token(session_token, user[0]):
            return render_template('TokenError.html')

        action = request.form.get('action')
        work_id = request.form.get('work_id')

        if action == 'add':
            add_work_id(work_id)
        elif action == 'delete':
            delete_work_id(work_id)

    # Fetch all existing WorkIDs from the database
    work_ids = [workid.workid for workid in ValidWorkID.query.all()]

    return render_template('EditWorkID.html', work_ids=work_ids)


def add_work_id(work_id):
    # Check if the WORKID already exists
    existing = ValidWorkID.query.get(work_id)
    if not existing:
        new_workid = ValidWorkID(workid=work_id)
        db.session.add(new_workid)
        db.session.commit()


def delete_work_id(work_id):
    # Don't allow deleting current user's work ID
    if work_id == user[0]:
        return
    
    # Delete associated users and files first
    User.query.filter_by(workid=work_id).delete()
    File.query.filter_by(workid=work_id).delete()
    
    # Then delete the work ID
    workid_obj = ValidWorkID.query.get(work_id)
    if workid_obj:
        db.session.delete(workid_obj)
        db.session.commit()


@app.route('/DeleteUser', methods=['POST', 'GET'])
def DeleteUser():
    if request.method == 'POST':
        session_token = request.cookies.get('AuthToken')
        if not check_token(session_token, user[0]):
            return render_template('TokenError.html')

        work_id = request.form.get('work_id')
        delete_user(work_id)
        return redirect(url_for('AdminMain'))

    # Fetch all user names from the Users table
    users = [(user.workid, user.first, user.last) for user in User.query.all()]

    return render_template('DeleteUser.html', users=users)


def delete_user(work_id):
    # Delete the user's files first
    File.query.filter_by(workid=work_id).delete()
    
    # Delete the user
    user_obj = User.query.get(work_id)
    if user_obj:
        db.session.delete(user_obj)
        db.session.commit()


@app.route("/search", methods=['POST', 'GET'])
def searched():
    if request.method == "POST":
        try:
            searched = request.form["searched"]
            
            # Search using SQLAlchemy - works with both SQLite and PostgreSQL
            files = File.query.filter(
                (File.fileid.like(f'%{searched}%')) |
                (File.filename.ilike(f'%{searched}%')) |
                (File.workid.like(f'%{searched}%'))
            ).order_by(File.fileid.desc()).all()

            # Check user role for proper template
            if user[0][0] == 'A':
                return render_template('AdminMainPage.html', Files=files)
            elif user[0][0] == 'M':
                return render_template('ManagerMainPage.html', Files=files)
            elif user[0][0] == 'U':
                return render_template('UserMainPage.html', Files=files)

        except Exception as e:
            logger.error(f"Search error: {e}")
            return render_template('Error.html')


if __name__ == "__main__":
    # For production deployment
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)