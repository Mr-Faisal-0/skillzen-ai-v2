"""SkillZen AI - Application Factory"""
import os
from dotenv import load_dotenv
from flask import Flask, current_app, jsonify
from flask_cors import CORS
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError
from werkzeug.middleware.proxy_fix import ProxyFix

load_dotenv()

db = SQLAlchemy()
login_manager = LoginManager()


def _ensure_schema_columns():
    """Add any newly introduced columns on pre-existing SQLite/SQL tables."""
    inspector = inspect(db.engine)
    tables = set(inspector.get_table_names())
    if 'student_profiles_extended' in tables:
        columns = {col['name'] for col in inspector.get_columns('student_profiles_extended')}
        if 'password_hash' not in columns:
            db.session.execute(
                text('ALTER TABLE student_profiles_extended ADD COLUMN password_hash VARCHAR(255)')
            )
            db.session.commit()
    if 'companies' in tables:
        comp_columns = {col['name'] for col in inspector.get_columns('companies')}
        if 'internyet_url' not in comp_columns:
            db.session.execute(
                text('ALTER TABLE companies ADD COLUMN internyet_url VARCHAR(300)')
            )
            db.session.commit()


def create_app(config_overrides=None):
    app = Flask(__name__, template_folder='../templates', static_folder='../static')

    is_vercel = bool(os.getenv('VERCEL') or os.getenv('VERCEL_ENV'))

    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-12345')
    default_db = 'sqlite:////tmp/skillzen.db' if is_vercel else 'sqlite:///skillzen.db'
    database_url = (
        os.getenv('DATABASE_URL')
        or os.getenv('STORAGE_DATABASE_URL')
        or os.getenv('STORAGE_POSTGRES_URL')
        or os.getenv('POSTGRES_URL')
        or default_db
    )
    if is_vercel and database_url.startswith('sqlite:///') and not database_url.startswith('sqlite:////tmp/'):
        database_url = 'sqlite:////tmp/skillzen.db'
    if database_url.startswith('postgres://'):
        database_url = database_url.replace('postgres://', 'postgresql://', 1)
    app.config['SQLALCHEMY_DATABASE_URI'] = database_url
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    if database_url.startswith('postgresql://'):
        app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
            'pool_pre_ping': True,
            'pool_recycle': 300,
        }
    app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB max upload size
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    if is_vercel:
        app.config['SESSION_COOKIE_SECURE'] = True
        app.config['UPLOAD_FOLDER'] = os.getenv('UPLOAD_FOLDER', '/tmp/skillzen_uploads')
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)
    app.config['ADMIN_EMAIL'] = os.getenv('ADMIN_EMAIL', 'admin@skillzen.com').strip().lower()

    if config_overrides:
        app.config.update(config_overrides)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = None
    CORS(app, supports_credentials=True)

    from app.routes import (
        main_bp,
        auth_bp,
        student_bp,
        admin_bp,
        api_bp,
        profile_bp,
        analytics_bp,
    )

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(student_bp, url_prefix='/student')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(api_bp, url_prefix='/api')
    app.register_blueprint(profile_bp, url_prefix='/profile')
    app.register_blueprint(analytics_bp, url_prefix='/analytics')

    with app.app_context():
        db.create_all()
        _ensure_schema_columns()

        if not app.config.get('TESTING'):
            try:
                from app.models import Admin, Company, LearningPath, StudentProfileExtended
                admin_email = app.config['ADMIN_EMAIL']
                admin_password = os.getenv('ADMIN_PASSWORD', 'adminskillzen@123')
                admin = Admin.query.filter(
                    (Admin.email == admin_email) | (Admin.username == admin_email)
                ).first()
                if admin is None:
                    admin = Admin(username=admin_email, email=admin_email)
                    admin.set_password(admin_password)
                    db.session.add(admin)
                else:
                    if admin.username != admin_email:
                        admin.username = admin_email
                    if admin.email != admin_email:
                        admin.email = admin_email
                    if not admin.check_password(admin_password):
                        admin.set_password(admin_password)

                if os.getenv('ALLOW_DEMO_LOGIN', 'false').lower() != 'true':
                    for demo_stu in StudentProfileExtended.query.filter(
                        StudentProfileExtended.user_id.in_(['student_demo_1', 'student_demo_2', 'student_demo_3'])
                    ).all():
                        if demo_stu.password_hash and demo_stu.check_password('demo123'):
                            demo_stu.password_hash = None

                db.session.commit()

                if Company.query.count() == 0 or LearningPath.query.count() == 0:
                    from seed_data import seed_database
                    from seed_advanced import seed_all
                    seed_database()
                    seed_all()
                else:
                    # One-time non-destructive core engineering expansion for existing deployments
                    bosch = Company.query.filter_by(name='Bosch Global Software & Engineering').first()
                    if bosch and 'Embedded Systems' not in bosch.get_technical_skills():
                        from seed_data import COMPANIES
                        bosch_seed = next((c for c in COMPANIES if c['name'] == 'Bosch Global Software & Engineering'), None)
                        if bosch_seed:
                            bosch.set_technical_skills(bosch_seed['technical_skills'])
                            bosch.set_programming_languages(bosch_seed['programming_languages'])
                        for extra_name in ('Tata Elxsi', 'L&T Technology Services'):
                            if not Company.query.filter_by(name=extra_name).first():
                                extra = next((c for c in COMPANIES if c['name'] == extra_name), None)
                                if extra:
                                    comp = Company(
                                        name=extra['name'],
                                        description=extra['description'],
                                        location=extra['location'],
                                        email=extra['email'],
                                        phone=extra['phone'],
                                        website=extra['website'],
                                        internyet_url=extra.get('internyet_url'),
                                        min_cgpa=extra['min_cgpa'],
                                        min_sgpa=extra['min_sgpa'],
                                        internship_duration=extra['duration'],
                                        stipend_range=extra['stipend_range'],
                                        is_active=True,
                                        vtu_approved=True,
                                    )
                                    comp.set_technical_skills(extra['technical_skills'])
                                    comp.set_non_technical_skills(extra['non_technical_skills'])
                                    comp.set_programming_languages(extra['programming_languages'])
                                    db.session.add(comp)
                        db.session.commit()

                # Warm-train the AI engine on all active companies at startup
                from app.routes import advanced_ai
                active_companies = Company.query.filter_by(is_active=True).all()
                if active_companies:
                    advanced_ai.train_ontology(extra_companies=active_companies)
            except IntegrityError:
                db.session.rollback()

    return app


@login_manager.user_loader
def load_user(user_id):
    from app.models import Admin
    admin = db.session.get(Admin, int(user_id))
    if not admin:
        return None
    allowed = (current_app.config.get('ADMIN_EMAIL') or 'admin@skillzen.com').strip().lower()
    ident = (admin.email or admin.username or '').strip().lower()
    return admin if ident == allowed else None


@login_manager.unauthorized_handler
def unauthorized():
    return jsonify({'error': 'Admin authentication required'}), 401
