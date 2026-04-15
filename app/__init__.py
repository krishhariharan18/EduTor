import os
from flask import Flask, redirect, url_for, flash, abort, render_template
from flask_login import LoginManager
from dotenv import load_dotenv
from bson.objectid import ObjectId

load_dotenv()

login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message_category = 'warning'

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'default-dev-key')
    app.config['MONGO_URI'] = os.getenv('MONGO_URI', 'mongodb://localhost:27017/edtutor')
    
    # Path logic for upload folder
    base_dir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    upload_rel = os.getenv('UPLOAD_FOLDER', 'app/static/uploads')
    upload_path = os.path.join(base_dir, upload_rel)
    app.config['UPLOAD_FOLDER'] = upload_path
    app.config['MAX_CONTENT_LENGTH'] = int(os.getenv('MAX_CONTENT_LENGTH', 10485760))

    # Ensure upload directory exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        from app.db import users_collection, User
        user_data = users_collection.find_one({'_id': ObjectId(user_id)})
        if user_data:
            return User(user_data)
        return None

    # Prevent context pushing loops
    with app.app_context():
        # Build Blueprints
        from app.blueprints.auth.routes import auth_bp
        from app.blueprints.admin.routes import admin_bp
        from app.blueprints.faculty.routes import faculty_bp
        from app.blueprints.students.routes import students_bp
        from app.blueprints.analytics.routes import analytics_bp
        from app.blueprints.courses.routes import courses_bp

        app.register_blueprint(auth_bp)
        app.register_blueprint(admin_bp, url_prefix='/admin')
        app.register_blueprint(faculty_bp, url_prefix='/faculty')
        app.register_blueprint(students_bp, url_prefix='/student')
        app.register_blueprint(analytics_bp, url_prefix='/analytics')
        app.register_blueprint(courses_bp, url_prefix='/courses')

    @app.route('/')
    def index():
        from flask_login import current_user
        if current_user.is_authenticated:
            if current_user.status == 'pending':
                flash('Your account is pending admin approval.', 'warning')
                from flask_login import logout_user
                logout_user()
                return redirect(url_for('auth.login'))
                
            if current_user.role == 'admin':
                return redirect(url_for('admin.dashboard'))
            elif current_user.role == 'faculty':
                return redirect(url_for('faculty.dashboard'))
            elif current_user.role == 'student':
                return redirect(url_for('students.dashboard'))
        return redirect(url_for('auth.login'))

    @app.errorhandler(403)
    def forbidden(e):
        return render_template('base.html', error="403 - Not Authorized"), 403
        
    @app.errorhandler(404)
    def not_found(e):
        return render_template('base.html', error="404 - Page Not Found"), 404

    @app.errorhandler(413)
    def request_entity_too_large(e):
        return render_template('base.html', error="413 - File too large (Max 10MB)"), 413

    return app
