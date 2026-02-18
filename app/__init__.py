"""Flask app factory."""
import os
from flask import Flask
from .database import init_db, seed_db
from .auth_utils import inject_user

def create_app():
    app = Flask(__name__, template_folder='templates', static_folder='static')
    app.secret_key = os.environ.get('SECRET_KEY', 'sms-dev-secret-key-change-in-prod-2025')
    app.config['PERMANENT_SESSION_LIFETIME'] = 3600 * 8  # 8 hours

    # Init DB
    init_db()
    seed_db()

    # Context processor
    app.context_processor(inject_user)

    # Register blueprints
    from .views.auth import bp as auth_bp
    from .views.dashboard import bp as dash_bp
    from .views.students import bp as students_bp
    from .views.fees import bp as fees_bp
    from .views.exams import bp as exams_bp
    from .views.attendance import bp as attendance_bp
    from .views.staff import bp as staff_bp
    from .views.cbc import bp as cbc_bp
    from .views.timetable import bp as timetable_bp
    from .views.comms import bp as comms_bp
    from .views.inventory import bp as inventory_bp
    from .views.library import bp as library_bp
    from .views.discipline import bp as discipline_bp
    from .views.parent import bp as parent_bp
    from .views.analytics import bp as analytics_bp
    from .views.admin import bp as admin_bp
    from .views.reports import bp as reports_bp
    from .views.settings import bp as settings_bp

    for bp in [auth_bp, dash_bp, students_bp, fees_bp, exams_bp,
               attendance_bp, staff_bp, cbc_bp, timetable_bp,
               comms_bp, inventory_bp, library_bp, discipline_bp,
               parent_bp, analytics_bp, admin_bp, reports_bp, settings_bp]:
        app.register_blueprint(bp)

    return app
