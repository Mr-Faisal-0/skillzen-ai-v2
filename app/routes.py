"""
SkillZen AI v2.0 - Complete API & View Routes
Covers auth (admin & student), AI recommendations, profiles, applications,
learning paths + progress tracking, skill trends, and analytics.
"""

import csv
import io
import os
import uuid
from functools import wraps
from urllib.parse import urlparse

from flask import Blueprint, Response, current_app, jsonify, redirect, render_template, request, send_from_directory, session, url_for
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.utils import secure_filename

from app import db
from app.ai_engine import (
    CAREER_TRACK_PRESETS,
    NON_TECHNICAL_SKILLS_CATALOG,
    PROGRAMMING_LANGUAGES_CATALOG,
    TECHNICAL_SKILL_CATEGORIES,
    TECHNICAL_SKILLS_CATALOG,
    SkillZenAI,
    infer_skills_from_domain,
    normalize_skill,
)
from app.ai_engine_advanced import AdvancedAI
from app.analytics import AnalyticsEngine
from app.models import (
    Admin,
    Application,
    Company,
    LearningPath,
    LearningProgress,
    SkillTrend,
    StudentProfileExtended,
    utc_now,
)

# Blueprints
main_bp = Blueprint('main', __name__)
auth_bp = Blueprint('auth', __name__)
student_bp = Blueprint('student', __name__)
admin_bp = Blueprint('admin', __name__)
api_bp = Blueprint('api', __name__)
profile_bp = Blueprint('profile', __name__)
analytics_bp = Blueprint('analytics', __name__)

# Initialize AI & Analytics engines
ai_engine = SkillZenAI()
use_bert = os.getenv('USE_BERT', 'false').lower() == 'true'
advanced_ai = AdvancedAI(use_bert=use_bert)
analytics = AnalyticsEngine()

# Upload configuration
UPLOAD_FOLDER = os.path.join('static', 'uploads')
AVATAR_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
RESUME_EXTENSIONS = {'pdf'}


# ============== HELPERS & AUTH GUARDS ==============

def _allowed_extension(filename, allowed):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed


def _is_valid_http_url(url):
    if not url:
        return True
    parsed = urlparse(url.strip())
    return parsed.scheme in ('http', 'https') and bool(parsed.netloc)


def _validate_gpa(value, field_name):
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None, f'{field_name} must be a valid number'
    if num < 0.0 or num > 10.0:
        return None, f'{field_name} must be between 0.0 and 10.0'
    return num, None


def _get_current_student():
    user_id = session.get('student_user_id')
    if not user_id:
        return None
    return StudentProfileExtended.query.filter_by(user_id=user_id).first()


def _allowed_admin_email():
    return (current_app.config.get('ADMIN_EMAIL') or 'admin@skillzen.com').strip().lower()


def _is_authorized_admin():
    if not current_user.is_authenticated:
        return False
    allowed = _allowed_admin_email()
    ident = (current_user.email or current_user.username or '').strip().lower()
    return ident == allowed


def _is_owner_or_admin(user_id):
    if _is_authorized_admin():
        return True
    student = _get_current_student()
    return bool(student and student.user_id == user_id)


def _student_login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not _get_current_student():
            return jsonify({'error': 'Student authentication required'}), 401
        return fn(*args, **kwargs)
    return wrapper


def _paginate_items(items, page=1, per_page=24):
    """Slice a list deterministically and return pagination metadata."""
    total_items = len(items)
    try:
        per_page = int(per_page)
    except (TypeError, ValueError):
        per_page = 24
    try:
        page = int(page)
    except (TypeError, ValueError):
        page = 1
    per_page = max(1, min(per_page, 200))
    total_pages = max(1, (total_items + per_page - 1) // per_page)
    page = max(1, min(page, total_pages))
    start = (page - 1) * per_page
    end = start + per_page
    return items[start:end], {
        'page': page,
        'per_page': per_page,
        'total_items': total_items,
        'total_pages': total_pages,
        'has_next': page < total_pages,
        'has_prev': page > 1,
    }


def _retrain_ai_from_db():
    """Rebuild TF-IDF ontology across active DB companies."""
    active_companies = Company.query.filter_by(is_active=True).all()
    return advanced_ai.train_ontology(extra_companies=active_companies)


def _split_csv_list(raw):
    return [s.strip() for s in str(raw or '').split(',') if s.strip()]


def _safe_float(raw, default=6.0):
    try:
        val = float(str(raw).strip())
        return max(0.0, min(10.0, val))
    except (TypeError, ValueError):
        return default


def _normalize_csv_row(row):
    return {str(k).strip().lower(): (v.strip() if isinstance(v, str) else v) for k, v in row.items() if k is not None}


def _csv_val(norm_row, *keys):
    for k in keys:
        val = norm_row.get(k)
        if val not in (None, ''):
            return str(val).strip()
    return ''


def _serialize_application(app_obj, include_student=False):
    company = app_obj.company
    payload = {
        'id': app_obj.id,
        'student_id': app_obj.student_id,
        'company_id': app_obj.company_id,
        'company': {
            'id': company.id,
            'name': company.name,
            'location': company.location,
            'website': company.website,
            'stipend_range': company.stipend_range,
            'duration': company.internship_duration,
            'min_cgpa': company.min_cgpa,
            'description': company.description,
        } if company else None,
        'status': app_obj.status,
        'match_score': app_obj.match_score,
        'notes': app_obj.notes,
        'applied_at': app_obj.applied_at.isoformat() if app_obj.applied_at else None,
        'updated_at': app_obj.updated_at.isoformat() if app_obj.updated_at else None,
        'viewed_at': app_obj.viewed_at.isoformat() if app_obj.viewed_at else None,
    }
    if include_student:
        student = StudentProfileExtended.query.filter_by(user_id=app_obj.student_id).first()
        payload['student'] = {
            'user_id': app_obj.student_id,
            'full_name': student.full_name if student else app_obj.student_id,
            'email': student.email if student else None,
            'usn': student.usn if student else None,
            'branch': student.branch if student else None,
            'cgpa': student.cgpa if student else None,
        }
    return payload


def _serialize_learning_path(path, progress=None):
    steps = path.get_learning_steps()
    completed_steps = progress.get_completed_steps() if progress else []
    total_steps = len(steps)
    pct = round((len(completed_steps) / total_steps * 100.0), 1) if total_steps > 0 else 0.0
    return {
        'id': path.id,
        'skill_name': path.skill_name,
        'difficulty': path.difficulty,
        'estimated_time': path.estimated_time,
        'prerequisites': path.get_prerequisites(),
        'resources': path.get_resources(),
        'learning_steps': steps,
        'completion_rate': path.completion_rate,
        'avg_time_to_learn': path.avg_time_to_learn,
        'progress': {
            'completed_steps': completed_steps,
            'status': progress.status if progress else 'not_started',
            'percent': pct,
        },
    }


def _apply_company_status_change(application, new_status, notes=None):
    old_status = application.status
    application.status = new_status
    application.updated_at = utc_now()
    if notes is not None:
        application.notes = notes
    if new_status == 'viewed' and not application.viewed_at:
        application.viewed_at = utc_now()

    student = StudentProfileExtended.query.filter_by(user_id=application.student_id).first()
    if student:
        if new_status == 'accepted' and old_status != 'accepted':
            student.applications_accepted = (student.applications_accepted or 0) + 1
        elif old_status == 'accepted' and new_status != 'accepted':
            student.applications_accepted = max(0, (student.applications_accepted or 0) - 1)


@main_bp.app_context_processor
def inject_auth_context():
    """Make current student and admin sessions available to all templates."""
    return {
        'current_student': _get_current_student(),
        'current_admin': current_user if _is_authorized_admin() else None,
    }


# ============== MAIN ROUTES (Template Rendering) ==============

@main_bp.route('/')
def index():
    return render_template('index.html')


@main_bp.route('/login')
def student_login_page():
    return render_template('login.html')


@main_bp.route('/student')
def student_page():
    return render_template('student.html')


@main_bp.route('/admin')
def admin_page():
    if not _is_authorized_admin():
        return redirect(url_for('main.student_login_page', next='/admin'))
    return render_template('admin.html')


@main_bp.route('/profile')
def profile_page():
    return render_template('profile.html')


@main_bp.route('/dashboard')
def dashboard_page():
    return render_template('dashboard.html')


@main_bp.route('/student-dashboard')
def student_dashboard_page():
    return render_template('student-dashboard.html')


@main_bp.route('/applications')
def applications_page():
    return render_template('applications.html')


@main_bp.route('/skill-trends')
def skill_trends_page():
    return render_template('skill-trends.html')


@main_bp.route('/learning-paths')
def learning_paths_page():
    return render_template('learning-paths.html')


@main_bp.route('/uploads/<path:subpath>')
def serve_uploaded_file(subpath):
    upload_root = current_app.config.get('UPLOAD_FOLDER', UPLOAD_FOLDER)
    return send_from_directory(os.path.abspath(upload_root), subpath)


# ============== AUTHENTICATION ROUTES ==============

@auth_bp.route('/unified-login', methods=['POST'])
def unified_login():
    """Single login port that routes admin@skillzen.com to /admin and Students to /student-dashboard."""
    try:
        data = request.get_json(silent=True) or {}
        identifier = (data.get('identifier') or data.get('username') or data.get('email') or '').strip()
        password = data.get('password') or ''

        if not identifier or not password:
            return jsonify({'error': 'Credentials and password are required'}), 400

        allowed_admin = _allowed_admin_email()
        if identifier.lower() == allowed_admin:
            admin = Admin.query.filter(
                (Admin.email == allowed_admin) | (Admin.username == allowed_admin)
            ).first()
            if admin and admin.check_password(password):
                session.pop('student_user_id', None)
                login_user(admin)
                return jsonify({
                    'message': 'Admin login successful',
                    'role': 'admin',
                    'redirect': '/admin',
                    'admin': {
                        'id': admin.id,
                        'username': admin.username,
                        'email': admin.email,
                    },
                }), 200
            return jsonify({'error': 'Invalid admin credentials'}), 401

        student = StudentProfileExtended.query.filter(
            (StudentProfileExtended.email == identifier.lower())
            | (StudentProfileExtended.usn == identifier.upper())
            | (StudentProfileExtended.user_id == identifier)
        ).first()
        if student and student.check_password(password):
            if current_user.is_authenticated:
                logout_user()
            student.last_active = utc_now()
            db.session.commit()
            session['student_user_id'] = student.user_id
            return jsonify({
                'message': 'Student login successful',
                'role': 'student',
                'redirect': '/student-dashboard',
                'student': student.to_dict(),
            }), 200

        return jsonify({'error': 'Invalid credentials or password'}), 401
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@auth_bp.route('/login', methods=['POST'])
def login():
    """Admin login endpoint restricted to the configured admin email account."""
    try:
        data = request.get_json(silent=True) or {}
        username = (data.get('username') or data.get('email') or '').strip().lower()
        password = data.get('password') or ''

        if not username or not password:
            return jsonify({'error': 'Admin email and password required'}), 400

        allowed_admin = _allowed_admin_email()
        if username != allowed_admin:
            return jsonify({'error': 'Invalid admin credentials'}), 401

        admin = Admin.query.filter(
            (Admin.email == allowed_admin) | (Admin.username == allowed_admin)
        ).first()
        if admin and admin.check_password(password):
            session.pop('student_user_id', None)
            login_user(admin)
            return jsonify({
                'message': 'Login successful',
                'admin': {
                    'id': admin.id,
                    'username': admin.username,
                    'email': admin.email,
                },
            }), 200

        return jsonify({'error': 'Invalid credentials'}), 401
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@auth_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    return jsonify({'message': 'Logout successful'}), 200


@auth_bp.route('/check', methods=['GET'])
def check_auth():
    if _is_authorized_admin():
        return jsonify({
            'authenticated': True,
            'admin': {
                'id': current_user.id,
                'username': current_user.username,
                'email': current_user.email,
            },
        }), 200
    return jsonify({'authenticated': False}), 200


# --- Student Authentication ---

@auth_bp.route('/student/register', methods=['POST'])
def student_register():
    """Register a new student account and start an authenticated session."""
    try:
        data = request.get_json(silent=True) or {}
        full_name = (data.get('full_name') or '').strip()
        email = (data.get('email') or '').strip().lower()
        password = data.get('password') or ''
        usn = (data.get('usn') or '').strip().upper() or None

        if not full_name or not email or not password:
            return jsonify({'error': 'Full name, email, and password are required'}), 400
        if '@' not in email:
            return jsonify({'error': 'Please provide a valid email address'}), 400
        if len(password) < 6:
            return jsonify({'error': 'Password must be at least 6 characters'}), 400

        cgpa, cgpa_err = _validate_gpa(data.get('cgpa', 7.5), 'CGPA')
        if cgpa_err:
            return jsonify({'error': cgpa_err}), 400
        sgpa, sgpa_err = _validate_gpa(data.get('sgpa', cgpa), 'SGPA')
        if sgpa_err:
            return jsonify({'error': sgpa_err}), 400

        if StudentProfileExtended.query.filter_by(email=email).first():
            return jsonify({'error': 'An account with this email already exists'}), 409
        if usn and StudentProfileExtended.query.filter_by(usn=usn).first():
            return jsonify({'error': 'An account with this USN already exists'}), 409

        user_id = f"student_{uuid.uuid4().hex[:12]}"
        profile = StudentProfileExtended(
            user_id=user_id,
            full_name=full_name,
            email=email,
            phone=(data.get('phone') or '').strip() or None,
            cgpa=cgpa,
            sgpa=sgpa,
            branch=(data.get('branch') or '').strip() or None,
            semester=int(data['semester']) if data.get('semester') else None,
            college=(data.get('college') or '').strip() or None,
            usn=usn,
        )
        profile.set_password(password)
        profile.set_technical_skills(data.get('technical_skills', []))
        profile.set_programming_languages(data.get('programming_languages', []))
        profile.set_non_technical_skills(data.get('non_technical_skills', []))
        profile.calculate_completeness()

        db.session.add(profile)
        db.session.commit()

        session['student_user_id'] = profile.user_id
        analytics.update_skill_trends()
        analytics.record_daily_snapshot()

        return jsonify({
            'message': 'Registration successful',
            'student': profile.to_dict(),
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@auth_bp.route('/student/login', methods=['POST'])
def student_login():
    """Login student using email or USN + password."""
    try:
        data = request.get_json(silent=True) or {}
        identifier = (data.get('identifier') or data.get('email') or data.get('usn') or '').strip()
        password = data.get('password') or ''

        if not identifier or not password:
            return jsonify({'error': 'Email/USN and password are required'}), 400

        student = StudentProfileExtended.query.filter(
            (StudentProfileExtended.email == identifier.lower())
            | (StudentProfileExtended.usn == identifier.upper())
            | (StudentProfileExtended.user_id == identifier)
        ).first()

        if student and student.check_password(password):
            student.last_active = utc_now()
            db.session.commit()
            session['student_user_id'] = student.user_id
            return jsonify({
                'message': 'Login successful',
                'student': student.to_dict(),
            }), 200

        return jsonify({'error': 'Invalid email/USN or password'}), 401
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@auth_bp.route('/student/demo', methods=['POST'])
def student_demo_login():
    """Demo student quick sign-in (disabled by default)."""
    if os.getenv('ALLOW_DEMO_LOGIN', 'false').lower() != 'true':
        return jsonify({'error': 'Demo login is disabled'}), 403

    student = StudentProfileExtended.query.filter_by(user_id='student_demo_1').first()
    if not student:
        student = StudentProfileExtended.query.first()
    if not student:
        return jsonify({'error': 'No demo student available; please register an account'}), 404

    student.last_active = utc_now()
    db.session.commit()
    session['student_user_id'] = student.user_id
    return jsonify({
        'message': 'Signed in as demo student',
        'student': student.to_dict(),
    }), 200


@auth_bp.route('/student/logout', methods=['POST'])
def student_logout():
    session.pop('student_user_id', None)
    return jsonify({'message': 'Student logged out'}), 200


@auth_bp.route('/student/me', methods=['GET'])
def student_me():
    student = _get_current_student()
    if not student:
        return jsonify({'authenticated': False, 'student': None}), 200
    return jsonify({'authenticated': True, 'student': student.to_dict()}), 200


# ============== STUDENT ROUTES ==============

@student_bp.route('/recommend', methods=['POST'])
def get_recommendations():
    """Get AI-powered internship recommendations with optional filters."""
    try:
        data = request.get_json(silent=True) or {}

        for field in ('cgpa', 'technical_skills', 'programming_languages'):
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400

        cgpa, cgpa_err = _validate_gpa(data['cgpa'], 'cgpa')
        if cgpa_err:
            return jsonify({'error': cgpa_err}), 400
        sgpa, sgpa_err = _validate_gpa(data.get('sgpa', cgpa), 'sgpa')
        if sgpa_err:
            return jsonify({'error': sgpa_err}), 400

        student_data = {
            'cgpa': cgpa,
            'sgpa': sgpa,
            'technical_skills': list(data.get('technical_skills') or []),
            'non_technical_skills': list(data.get('non_technical_skills') or []),
            'programming_languages': list(data.get('programming_languages') or []),
        }

        filters = data.get('filters') or {}
        if 'eligible_only' in data:
            filters['eligible_only'] = bool(data['eligible_only'])

        query = Company.query.filter_by(is_active=True)
        if filters.get('vtu_only', True):
            query = query.filter_by(vtu_approved=True)
        companies = query.all()

        if not companies:
            return jsonify({'error': 'No companies available'}), 404

        learning_path_skills = {
            normalize_skill(lp.skill_name) for lp in LearningPath.query.all()
        }

        use_advanced = data.get('use_advanced_ai', True)
        if use_advanced:
            recommendations = advanced_ai.recommend_with_advanced_ai(
                student_data, companies, filters=filters, learning_path_skills=learning_path_skills
            )
        else:
            recommendations = ai_engine.recommend_companies(
                student_data, companies, filters=filters, learning_path_skills=learning_path_skills
            )

        current_student = _get_current_student()
        applied_company_ids = []
        if current_student:
            applied_company_ids = [
                a.company_id
                for a in Application.query.filter_by(student_id=current_student.user_id).all()
            ]

        total_matched = len(recommendations)
        eligible_count = len([r for r in recommendations if r['eligible']])
        top_score = recommendations[0]['scores']['total_score'] if recommendations else 0.0
        ai_label = recommendations[0]['ai_engine'] if recommendations else ('TF-IDF' if use_advanced else 'Standard AI')

        req_page = data.get('page')
        req_per_page = data.get('per_page')
        if req_page is not None or req_per_page is not None:
            paged_recs, pagination = _paginate_items(
                recommendations,
                page=req_page or 1,
                per_page=req_per_page or 18,
            )
        else:
            paged_recs = recommendations
            pagination = {
                'page': 1,
                'per_page': max(1, total_matched),
                'total_items': total_matched,
                'total_pages': 1,
                'has_next': False,
                'has_prev': False,
            }

        return jsonify({
            'success': True,
            'student_data': student_data,
            'recommendations': paged_recs,
            'total_companies': len(companies),
            'matched_companies': total_matched,
            'eligible_companies': eligible_count,
            'top_score': float(top_score),
            'pagination': pagination,
            'applied_company_ids': applied_company_ids,
            'ai_engine': ai_label,
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@student_bp.route('/skills/all', methods=['GET'])
def get_all_skills():
    """Get categorized technical skills, soft skills, programming languages, and quick-start tracks."""
    return jsonify({
        'technical_skills': TECHNICAL_SKILLS_CATALOG,
        'technical_categories': TECHNICAL_SKILL_CATEGORIES,
        'non_technical_skills': NON_TECHNICAL_SKILLS_CATALOG,
        'programming_languages': PROGRAMMING_LANGUAGES_CATALOG,
        'track_presets': CAREER_TRACK_PRESETS,
    }), 200


# ============== PROFILE ROUTES ==============

@profile_bp.route('/me', methods=['GET'])
@_student_login_required
def get_my_profile():
    student = _get_current_student()
    return jsonify({'profile': student.to_dict()}), 200


@profile_bp.route('/create', methods=['POST'])
def create_profile():
    """Create extended student profile."""
    try:
        data = request.get_json(silent=True) or {}
        user_id = (data.get('user_id') or f"student_{uuid.uuid4().hex[:12]}").strip()

        if StudentProfileExtended.query.filter_by(user_id=user_id).first():
            return jsonify({'error': 'Profile already exists'}), 400

        email = (data.get('email') or '').strip().lower() or None
        if email and StudentProfileExtended.query.filter_by(email=email).first():
            return jsonify({'error': 'Email already registered'}), 409

        cgpa, cgpa_err = _validate_gpa(data.get('cgpa', 0), 'cgpa')
        if cgpa_err:
            return jsonify({'error': cgpa_err}), 400
        sgpa, sgpa_err = _validate_gpa(data.get('sgpa', cgpa), 'sgpa')
        if sgpa_err:
            return jsonify({'error': sgpa_err}), 400

        profile = StudentProfileExtended(
            user_id=user_id,
            full_name=data.get('full_name'),
            email=email,
            phone=data.get('phone'),
            cgpa=cgpa,
            sgpa=sgpa,
            branch=data.get('branch'),
            semester=int(data['semester']) if data.get('semester') else None,
            college=data.get('college'),
            usn=(data.get('usn') or '').strip().upper() or None,
            github_url=data.get('github_url'),
            linkedin_url=data.get('linkedin_url'),
            portfolio_url=data.get('portfolio_url'),
        )
        if data.get('password'):
            profile.set_password(data['password'])

        profile.set_technical_skills(data.get('technical_skills', []))
        profile.set_non_technical_skills(data.get('non_technical_skills', []))
        profile.set_programming_languages(data.get('programming_languages', []))
        profile.set_projects(data.get('projects', []))
        profile.set_certifications(data.get('certifications', []))
        profile.set_achievements(data.get('achievements', []))
        profile.calculate_completeness()

        db.session.add(profile)
        db.session.commit()

        session['student_user_id'] = profile.user_id
        analytics.record_daily_snapshot()

        return jsonify({
            'message': 'Profile created successfully',
            'user_id': user_id,
            'profile_completeness': profile.profile_completeness,
            'profile': profile.to_dict(),
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@profile_bp.route('/<user_id>', methods=['GET'])
def get_profile(user_id):
    """Get student profile and recent activity (requires owner or admin)."""
    if not _is_owner_or_admin(user_id):
        return jsonify({'error': 'Authentication required to view this profile'}), 401

    try:
        profile = StudentProfileExtended.query.filter_by(user_id=user_id).first()
        if not profile:
            return jsonify({'error': 'Profile not found'}), 404

        profile.profile_views = (profile.profile_views or 0) + 1
        profile.last_active = utc_now()
        db.session.commit()

        apps = (
            Application.query.filter_by(student_id=user_id)
            .order_by(Application.updated_at.desc())
            .limit(5)
            .all()
        )
        recent_activity = []
        for a in apps:
            company_name = a.company.name if a.company else f'Company #{a.company_id}'
            recent_activity.append({
                'icon': 'fas fa-paper-plane' if a.status == 'applied' else 'fas fa-check-circle',
                'text': f'{a.status.title()} — {company_name}',
                'time': (a.updated_at or a.applied_at).isoformat() if (a.updated_at or a.applied_at) else None,
            })

        return jsonify({
            'profile': profile.to_dict(),
            'recent_activity': recent_activity,
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@profile_bp.route('/<user_id>', methods=['PUT'])
def update_profile(user_id):
    """Update student profile (owner or admin only)."""
    if not _is_owner_or_admin(user_id):
        return jsonify({'error': 'Unauthorized to modify this profile'}), 403

    try:
        profile = StudentProfileExtended.query.filter_by(user_id=user_id).first()
        if not profile:
            return jsonify({'error': 'Profile not found'}), 404

        data = request.get_json(silent=True) or {}

        for url_field in ('github_url', 'linkedin_url', 'portfolio_url'):
            if url_field in data and not _is_valid_http_url(data[url_field]):
                return jsonify({'error': f'{url_field} must be a valid http/https URL'}), 400

        if 'cgpa' in data:
            cgpa, err = _validate_gpa(data['cgpa'], 'cgpa')
            if err:
                return jsonify({'error': err}), 400
            profile.cgpa = cgpa

        if 'sgpa' in data and data['sgpa'] not in (None, ''):
            sgpa, err = _validate_gpa(data['sgpa'], 'sgpa')
            if err:
                return jsonify({'error': err}), 400
            profile.sgpa = sgpa

        for field in (
            'full_name', 'phone', 'branch', 'college',
            'github_url', 'linkedin_url', 'portfolio_url',
        ):
            if field in data:
                setattr(profile, field, (data[field] or '').strip() or None)

        if 'email' in data and data['email']:
            new_email = data['email'].strip().lower()
            existing = StudentProfileExtended.query.filter_by(email=new_email).first()
            if existing and existing.user_id != user_id:
                return jsonify({'error': 'Email already in use'}), 409
            profile.email = new_email

        if 'usn' in data:
            new_usn = (data['usn'] or '').strip().upper() or None
            if new_usn:
                existing_usn = StudentProfileExtended.query.filter_by(usn=new_usn).first()
                if existing_usn and existing_usn.user_id != user_id:
                    return jsonify({'error': 'USN already registered to another account'}), 409
            profile.usn = new_usn

        if 'semester' in data:
            profile.semester = int(data['semester']) if data['semester'] else None

        if 'preferred_stipend_min' in data:
            val = data['preferred_stipend_min']
            profile.preferred_stipend_min = int(val) if val not in (None, '') else None

        if 'preferred_locations' in data:
            profile.set_preferred_locations(data['preferred_locations'])
        if 'technical_skills' in data:
            profile.set_technical_skills(data['technical_skills'])
        if 'non_technical_skills' in data:
            profile.set_non_technical_skills(data['non_technical_skills'])
        if 'programming_languages' in data:
            profile.set_programming_languages(data['programming_languages'])
        if 'projects' in data:
            profile.set_projects(data['projects'])
        if 'certifications' in data:
            profile.set_certifications(data['certifications'])
        if 'achievements' in data:
            profile.set_achievements(data['achievements'])

        profile.calculate_completeness()
        profile.updated_at = utc_now()
        db.session.commit()

        analytics.update_skill_trends()
        analytics.record_daily_snapshot()

        return jsonify({
            'message': 'Profile updated successfully',
            'profile_completeness': profile.profile_completeness,
            'profile': profile.to_dict(),
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@profile_bp.route('/<user_id>/avatar', methods=['POST'])
def upload_avatar(user_id):
    """Upload profile avatar image."""
    if not _is_owner_or_admin(user_id):
        return jsonify({'error': 'Unauthorized'}), 403

    try:
        profile = StudentProfileExtended.query.filter_by(user_id=user_id).first()
        if not profile:
            return jsonify({'error': 'Profile not found'}), 404

        if 'avatar' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        file = request.files['avatar']
        if not file.filename:
            return jsonify({'error': 'No file selected'}), 400
        if not _allowed_extension(file.filename, AVATAR_EXTENSIONS):
            return jsonify({'error': 'Invalid file type (png, jpg, jpeg, gif, webp allowed)'}), 400

        upload_root = current_app.config.get('UPLOAD_FOLDER', UPLOAD_FOLDER)
        avatars_dir = os.path.join(upload_root, 'avatars')
        os.makedirs(avatars_dir, exist_ok=True)
        filename = secure_filename(f"{user_id}_{int(utc_now().timestamp())}_{file.filename}")
        filepath = os.path.join(avatars_dir, filename)
        file.save(filepath)

        url_prefix = (
            '/static/uploads'
            if os.path.normpath(upload_root) == os.path.normpath(UPLOAD_FOLDER)
            else '/uploads'
        )
        profile.avatar_url = f"{url_prefix}/avatars/{filename}"
        profile.calculate_completeness()
        db.session.commit()

        return jsonify({
            'message': 'Avatar uploaded successfully',
            'avatar_url': profile.avatar_url,
            'profile_completeness': profile.profile_completeness,
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@profile_bp.route('/<user_id>/resume', methods=['POST'])
def upload_resume(user_id):
    """Upload student PDF resume and extract matching known skills from readable PDF text."""
    if not _is_owner_or_admin(user_id):
        return jsonify({'error': 'Unauthorized'}), 403

    try:
        profile = StudentProfileExtended.query.filter_by(user_id=user_id).first()
        if not profile:
            return jsonify({'error': 'Profile not found'}), 404

        if 'resume' not in request.files:
            return jsonify({'error': 'No resume file provided'}), 400
        file = request.files['resume']
        if not file.filename:
            return jsonify({'error': 'No file selected'}), 400
        if not _allowed_extension(file.filename, RESUME_EXTENSIONS):
            return jsonify({'error': 'Only PDF files are allowed for resumes'}), 400

        upload_root = current_app.config.get('UPLOAD_FOLDER', UPLOAD_FOLDER)
        resumes_dir = os.path.join(upload_root, 'resumes')
        os.makedirs(resumes_dir, exist_ok=True)
        filename = secure_filename(f"{user_id}_{int(utc_now().timestamp())}_{file.filename}")
        filepath = os.path.join(resumes_dir, filename)
        file.save(filepath)

        # Best-effort keyword scan from raw/ASCII PDF text
        detected_tech = []
        detected_langs = []
        try:
            with open(filepath, 'rb') as f:
                raw_text = f.read().decode('latin-1', errors='ignore').lower()
            for skill in TECHNICAL_SKILLS_CATALOG:
                if skill.lower() in raw_text:
                    detected_tech.append(skill)
            for lang in PROGRAMMING_LANGUAGES_CATALOG:
                if lang.lower() in raw_text:
                    detected_langs.append(lang)
        except Exception:
            pass

        url_prefix = (
            '/static/uploads'
            if os.path.normpath(upload_root) == os.path.normpath(UPLOAD_FOLDER)
            else '/uploads'
        )
        profile.resume_url = f"{url_prefix}/resumes/{filename}"
        profile.calculate_completeness()
        db.session.commit()

        return jsonify({
            'message': 'Resume uploaded successfully',
            'resume_url': profile.resume_url,
            'profile_completeness': profile.profile_completeness,
            'detected_skills': {
                'technical_skills': detected_tech[:15],
                'programming_languages': detected_langs[:10],
            },
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


# ============== ANALYTICS ROUTES ==============

@analytics_bp.route('/platform-stats', methods=['GET'])
def get_platform_stats():
    try:
        return jsonify(analytics.get_platform_stats()), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@analytics_bp.route('/top-skills', methods=['GET'])
def get_top_skills():
    try:
        limit = request.args.get('limit', 10, type=int)
        return jsonify({'skills': analytics.get_top_skills(limit)}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@analytics_bp.route('/trending-skills', methods=['GET'])
def get_trending_skills():
    try:
        limit = request.args.get('limit', 15, type=int)
        return jsonify({'skills': analytics.get_trending_skills(limit)}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@analytics_bp.route('/skill-gap-summary', methods=['GET'])
def get_skill_gap_summary():
    try:
        limit = request.args.get('limit', 10, type=int)
        return jsonify({'skills': analytics.get_skill_gap_market_data(limit)}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@analytics_bp.route('/student/<student_id>', methods=['GET'])
def get_student_analytics(student_id):
    if not _is_owner_or_admin(student_id):
        return jsonify({'error': 'Unauthorized'}), 403
    try:
        stats = analytics.get_student_analytics(student_id)
        if stats:
            return jsonify(stats), 200
        return jsonify({'error': 'Student not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@analytics_bp.route('/timeline', methods=['GET'])
def get_timeline_data():
    try:
        days = request.args.get('days', 30, type=int)
        return jsonify({'timeline': analytics.get_timeline_data(days)}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ============== ADMIN ROUTES ==============

@admin_bp.route('/companies', methods=['GET'])
@login_required
def get_companies():
    try:
        all_companies = Company.query.order_by(Company.created_at.desc()).all()
        summary = {
            'total': len(all_companies),
            'active': sum(1 for c in all_companies if c.is_active),
            'vtu_approved': sum(1 for c in all_companies if c.vtu_approved),
        }

        search = (request.args.get('search') or '').strip().lower()
        vtu_only = request.args.get('vtu_only', '').lower() in ('true', '1', 'yes')

        filtered = all_companies
        if vtu_only:
            filtered = [c for c in filtered if c.vtu_approved]
        if search:
            filtered = [
                c for c in filtered
                if search in ' '.join([
                    c.name or '',
                    c.location or '',
                    c.description or '',
                    ' '.join(c.get_technical_skills()),
                ]).lower()
            ]

        page = request.args.get('page', type=int)
        per_page = request.args.get('per_page', type=int)
        if page is not None or per_page is not None:
            paged, pagination = _paginate_items(filtered, page or 1, per_page or 25)
            return jsonify({
                'companies': [c.to_dict() for c in paged],
                'pagination': pagination,
                'summary': summary,
            }), 200

        return jsonify({
            'companies': [c.to_dict() for c in filtered],
            'summary': summary,
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/companies', methods=['POST'])
@login_required
def add_company():
    try:
        data = request.get_json(silent=True) or {}
        name = (data.get('name') or '').strip()
        if not name:
            return jsonify({'error': 'Company name is required'}), 400

        min_cgpa, err = _validate_gpa(data.get('min_cgpa', 6.0), 'min_cgpa')
        if err:
            return jsonify({'error': err}), 400
        min_sgpa, err = _validate_gpa(data.get('min_sgpa', 6.0), 'min_sgpa')
        if err:
            return jsonify({'error': err}), 400

        website = (data.get('website') or '').strip() or None
        if website and not _is_valid_http_url(website):
            return jsonify({'error': 'Website must start with http:// or https://'}), 400

        internyet_url = (data.get('internyet_url') or '').strip() or None
        if internyet_url and not _is_valid_http_url(internyet_url):
            return jsonify({'error': 'Internyet URL must start with http:// or https://'}), 400

        tech_skills = list(data.get('technical_skills') or [])
        prog_langs = list(data.get('programming_languages') or [])
        soft_skills = list(data.get('non_technical_skills') or [])
        if not tech_skills and (data.get('domain') or data.get('description')):
            inferred_tech, inferred_langs, inferred_soft = infer_skills_from_domain(
                data.get('domain') or data.get('description')
            )
            tech_skills = inferred_tech
            prog_langs = prog_langs or inferred_langs
            soft_skills = soft_skills or inferred_soft

        company = Company(
            name=name,
            description=data.get('description'),
            location=data.get('location'),
            email=data.get('email'),
            phone=data.get('phone'),
            website=website,
            internyet_url=internyet_url,
            min_cgpa=min_cgpa,
            min_sgpa=min_sgpa,
            internship_duration=data.get('duration'),
            stipend_range=data.get('stipend_range'),
            is_active=bool(data.get('is_active', True)),
            vtu_approved=bool(data.get('vtu_approved', True)),
        )
        company.set_technical_skills(tech_skills)
        company.set_non_technical_skills(soft_skills)
        company.set_programming_languages(prog_langs)

        db.session.add(company)
        db.session.commit()

        analytics.update_skill_trends()
        analytics.record_daily_snapshot()
        _retrain_ai_from_db()

        return jsonify({
            'message': 'Company added successfully',
            'company_id': company.id,
            'company': company.to_dict(),
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/companies/<int:company_id>', methods=['PUT'])
@login_required
def update_company(company_id):
    try:
        company = db.session.get(Company, company_id)
        if not company:
            return jsonify({'error': 'Company not found'}), 404

        data = request.get_json(silent=True) or {}

        if 'min_cgpa' in data:
            val, err = _validate_gpa(data['min_cgpa'], 'min_cgpa')
            if err:
                return jsonify({'error': err}), 400
            company.min_cgpa = val
        if 'min_sgpa' in data:
            val, err = _validate_gpa(data['min_sgpa'], 'min_sgpa')
            if err:
                return jsonify({'error': err}), 400
            company.min_sgpa = val

        if 'website' in data and data['website'] and not _is_valid_http_url(data['website']):
            return jsonify({'error': 'Website must start with http:// or https://'}), 400
        if 'internyet_url' in data:
            iurl = (data['internyet_url'] or '').strip() or None
            if iurl and not _is_valid_http_url(iurl):
                return jsonify({'error': 'Internyet URL must start with http:// or https://'}), 400
            company.internyet_url = iurl

        for field in ('name', 'description', 'location', 'email', 'phone', 'website', 'stipend_range'):
            if field in data:
                setattr(company, field, data[field])

        if 'duration' in data:
            company.internship_duration = data['duration']
        if 'is_active' in data:
            company.is_active = bool(data['is_active'])
        if 'vtu_approved' in data:
            company.vtu_approved = bool(data['vtu_approved'])

        if 'technical_skills' in data:
            company.set_technical_skills(data['technical_skills'])
        if 'non_technical_skills' in data:
            company.set_non_technical_skills(data['non_technical_skills'])
        if 'programming_languages' in data:
            company.set_programming_languages(data['programming_languages'])

        db.session.commit()
        analytics.update_skill_trends()
        analytics.record_daily_snapshot()
        _retrain_ai_from_db()

        return jsonify({'message': 'Company updated successfully', 'company': company.to_dict()}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/companies/<int:company_id>', methods=['DELETE'])
@login_required
def delete_company(company_id):
    try:
        company = db.session.get(Company, company_id)
        if not company:
            return jsonify({'error': 'Company not found'}), 404

        Application.query.filter_by(company_id=company_id).delete()
        db.session.delete(company)
        db.session.commit()

        analytics.update_skill_trends()
        analytics.record_daily_snapshot()
        _retrain_ai_from_db()

        return jsonify({'message': 'Company deleted successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/companies/csv-template', methods=['GET'])
@login_required
def download_companies_csv_template():
    """Download a sample CSV template compatible with VTU Internyet / bulk imports."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        'Name', 'Domain', 'Location', 'Description', 'Min CGPA', 'Min SGPA',
        'Duration', 'Stipend', 'Technical Skills', 'Programming Languages',
        'Non-Technical Skills', 'Website', 'Internyet URL', 'Email', 'Phone',
        'Active', 'VTU Approved',
    ])
    writer.writerow([
        'Sample VTU AI Tech Pvt Ltd', 'AI & Data Science', 'Bangalore, Karnataka',
        'VTU internship track in GenAI, RAG pipelines, and Python backends', '7.0', '7.0',
        '6 months', '25,000 - 35,000', 'Generative AI, RAG & Vector DBs, FastAPI, SQL',
        'Python, SQL', 'Communication, Problem Solving',
        'https://example-vtu-partner.in', 'https://vtu.internyet.in/companies',
        'careers@example-vtu-partner.in', '+91-80-40000000', 'True', 'True',
    ])
    writer.writerow([
        'Sample Embedded VLSI Systems', 'Embedded & VLSI', 'Mysuru, Karnataka',
        'VLSI RTL verification, ESP32 firmware, and automotive CAN systems', '6.5', '6.5',
        '6 months', '18,000 - 25,000', '', '', '',
        'https://example-vtu-embedded.in', 'https://vtu.internyet.in/companies',
        'hr@example-vtu-embedded.in', '+91-821-2000000', 'True', 'True',
    ])
    return Response(
        output.getvalue(),
        mimetype='text/csv; charset=utf-8',
        headers={'Content-Disposition': 'attachment; filename=vtu_companies_template.csv'},
    )


@admin_bp.route('/companies/import-csv', methods=['POST'])
@login_required
def import_companies_csv():
    """Bulk import or upsert VTU companies from CSV with domain skill inference & auto AI retrain."""
    if 'file' not in request.files:
        return jsonify({'error': 'No CSV file provided'}), 400
    file = request.files['file']
    if not file.filename or not file.filename.lower().endswith('.csv'):
        return jsonify({'error': 'Please upload a .csv file'}), 400

    try:
        upsert = (request.form.get('upsert') or request.args.get('upsert') or 'true').lower() != 'false'
        stream = io.StringIO(file.stream.read().decode('utf-8-sig'))
        reader = csv.DictReader(stream)

        existing_map = {
            (c.name or '').strip().lower(): c
            for c in Company.query.all()
            if (c.name or '').strip()
        }

        imported = 0
        updated = 0
        skipped = 0

        for raw_row in reader:
            row = _normalize_csv_row(raw_row)
            name = _csv_val(row, 'name', 'company name', 'company', 'organization')
            if not name:
                skipped += 1
                continue

            domain = _csv_val(row, 'domain', 'category', 'sector', 'branch')
            description = _csv_val(row, 'description', 'about', 'role') or (f'{domain} internship opportunity' if domain else '')
            location = _csv_val(row, 'location', 'city', 'address') or None
            email = _csv_val(row, 'email', 'contact email') or None
            phone = _csv_val(row, 'phone', 'contact') or None

            raw_website = _csv_val(row, 'website', 'company website', 'url')
            website = raw_website if (raw_website and _is_valid_http_url(raw_website)) else None

            raw_internyet = _csv_val(row, 'internyet url', 'internyet_url', 'vtu url', 'vtu link', 'apply url')
            internyet_url = raw_internyet if (raw_internyet and _is_valid_http_url(raw_internyet)) else None

            tech = _split_csv_list(_csv_val(row, 'technical skills', 'technical_skills', 'skills'))
            langs = _split_csv_list(_csv_val(row, 'programming languages', 'programming_languages', 'languages'))
            soft = _split_csv_list(_csv_val(row, 'non-technical skills', 'non_technical_skills', 'soft skills'))

            if not tech:
                inf_tech, inf_langs, inf_soft = infer_skills_from_domain(domain or description or name)
                tech = inf_tech
                langs = langs or inf_langs
                soft = soft or inf_soft

            min_cgpa = _safe_float(_csv_val(row, 'min cgpa', 'min_cgpa', 'minimum cgpa', 'cgpa'), 6.0)
            min_sgpa = _safe_float(_csv_val(row, 'min sgpa', 'min_sgpa', 'minimum sgpa', 'sgpa'), min_cgpa)
            duration = _csv_val(row, 'duration', 'internship duration') or None
            stipend = _csv_val(row, 'stipend', 'stipend range', 'stipend_range') or None
            is_active = (_csv_val(row, 'active', 'is_active') or 'true').lower() in ('true', '1', 'yes')
            vtu_approved = (_csv_val(row, 'vtu approved', 'vtu_approved') or 'true').lower() in ('true', '1', 'yes')

            key = name.lower()
            existing = existing_map.get(key)
            if existing:
                if not upsert:
                    skipped += 1
                    continue
                existing.description = description or existing.description
                existing.location = location or existing.location
                existing.email = email or existing.email
                existing.phone = phone or existing.phone
                existing.website = website or existing.website
                existing.internyet_url = internyet_url or existing.internyet_url
                existing.min_cgpa = min_cgpa
                existing.min_sgpa = min_sgpa
                existing.internship_duration = duration or existing.internship_duration
                existing.stipend_range = stipend or existing.stipend_range
                existing.is_active = is_active
                existing.vtu_approved = vtu_approved
                existing.set_technical_skills(tech)
                existing.set_programming_languages(langs)
                existing.set_non_technical_skills(soft)
                updated += 1
                continue

            company = Company(
                name=name,
                description=description or None,
                location=location,
                email=email,
                phone=phone,
                website=website,
                internyet_url=internyet_url,
                min_cgpa=min_cgpa,
                min_sgpa=min_sgpa,
                internship_duration=duration,
                stipend_range=stipend,
                is_active=is_active,
                vtu_approved=vtu_approved,
            )
            company.set_technical_skills(tech)
            company.set_programming_languages(langs)
            company.set_non_technical_skills(soft)
            db.session.add(company)
            existing_map[key] = company
            imported += 1

        db.session.commit()
        analytics.update_skill_trends()
        analytics.record_daily_snapshot()
        vocab_size = _retrain_ai_from_db()

        summary_msg = f'Imported {imported} new, updated {updated} existing companies'
        if skipped:
            summary_msg += f' ({skipped} skipped)'

        return jsonify({
            'message': summary_msg,
            'imported': imported,
            'updated': updated,
            'skipped': skipped,
            'vocab_size': vocab_size,
            'total_companies': Company.query.count(),
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/applications', methods=['GET'])
@login_required
def admin_get_applications():
    """List all applications for placement cell / admin review."""
    try:
        status_filter = request.args.get('status')
        company_id = request.args.get('company_id', type=int)

        query = Application.query
        if status_filter and status_filter != 'all':
            query = query.filter_by(status=status_filter)
        if company_id:
            query = query.filter_by(company_id=company_id)

        apps = query.order_by(Application.applied_at.desc()).all()
        return jsonify({'applications': [_serialize_application(a, include_student=True) for a in apps]}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/applications/<int:app_id>/status', methods=['PUT'])
@login_required
def admin_update_application_status(app_id):
    """Admin endpoint to update an application status & notes."""
    try:
        application = db.session.get(Application, app_id)
        if not application:
            return jsonify({'error': 'Application not found'}), 404

        data = request.get_json(silent=True) or {}
        new_status = data.get('status')
        if new_status not in Application.VALID_STATUSES:
            return jsonify({'error': f'Invalid status. Choose from: {sorted(Application.VALID_STATUSES)}'}), 400

        _apply_company_status_change(application, new_status, notes=data.get('notes'))
        db.session.commit()
        analytics.record_daily_snapshot()

        return jsonify({
            'message': 'Status updated successfully',
            'application': _serialize_application(application, include_student=True),
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


# ============== APPLICATION ROUTES (Student & API) ==============

@api_bp.route('/applications', methods=['POST'])
@_student_login_required
def create_application():
    """Create a new application for the authenticated student."""
    try:
        student = _get_current_student()
        data = request.get_json(silent=True) or {}
        company_id = data.get('company_id')
        if not company_id:
            return jsonify({'error': 'company_id is required'}), 400

        company = db.session.get(Company, int(company_id))
        if not company:
            return jsonify({'error': 'Company not found'}), 404

        existing = Application.query.filter_by(
            student_id=student.user_id, company_id=company.id
        ).first()
        if existing:
            return jsonify({
                'message': 'Application already exists',
                'application_id': existing.id,
                'application': _serialize_application(existing),
                'already_applied': True,
            }), 200

        application = Application(
            student_id=student.user_id,
            company_id=company.id,
            match_score=float(data['match_score']) if data.get('match_score') is not None else None,
            notes=(data.get('notes') or '').strip() or None,
            status='applied',
        )
        db.session.add(application)
        company.application_count = (company.application_count or 0) + 1
        student.applications_sent = (student.applications_sent or 0) + 1

        db.session.commit()
        analytics.record_daily_snapshot()

        return jsonify({
            'message': 'Application submitted successfully',
            'application_id': application.id,
            'application': _serialize_application(application),
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@api_bp.route('/applications/me', methods=['GET'])
@_student_login_required
def get_my_applications():
    student = _get_current_student()
    apps = (
        Application.query.filter_by(student_id=student.user_id)
        .order_by(Application.applied_at.desc())
        .all()
    )
    return jsonify({'applications': [_serialize_application(a) for a in apps]}), 200


@api_bp.route('/applications/student/<student_id>', methods=['GET'])
def get_student_applications(student_id):
    if not _is_owner_or_admin(student_id):
        return jsonify({'error': 'Unauthorized'}), 403
    try:
        apps = (
            Application.query.filter_by(student_id=student_id)
            .order_by(Application.applied_at.desc())
            .all()
        )
        return jsonify({'applications': [_serialize_application(a) for a in apps]}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/applications/<int:app_id>/status', methods=['PUT'])
@login_required
def update_application_status(app_id):
    """Update application status (admin only)."""
    return admin_update_application_status(app_id)


@api_bp.route('/applications/<int:app_id>/notes', methods=['PUT'])
@_student_login_required
def update_application_notes(app_id):
    try:
        student = _get_current_student()
        application = db.session.get(Application, app_id)
        if not application:
            return jsonify({'error': 'Application not found'}), 404
        if application.student_id != student.user_id:
            return jsonify({'error': 'Forbidden'}), 403

        data = request.get_json(silent=True) or {}
        application.notes = (data.get('notes') or '').strip()
        application.updated_at = utc_now()
        db.session.commit()
        return jsonify({'message': 'Notes saved', 'application': _serialize_application(application)}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@api_bp.route('/applications/<int:app_id>', methods=['DELETE'])
def withdraw_application(app_id):
    """Withdraw a student application."""
    try:
        application = db.session.get(Application, app_id)
        if not application:
            return jsonify({'error': 'Application not found'}), 404
        if not _is_owner_or_admin(application.student_id):
            return jsonify({'error': 'Unauthorized'}), 403

        company = db.session.get(Company, application.company_id)
        if company and (company.application_count or 0) > 0:
            company.application_count -= 1

        student = StudentProfileExtended.query.filter_by(user_id=application.student_id).first()
        if student:
            if (student.applications_sent or 0) > 0:
                student.applications_sent -= 1
            if application.status == 'accepted' and (student.applications_accepted or 0) > 0:
                student.applications_accepted -= 1

        db.session.delete(application)
        db.session.commit()
        analytics.record_daily_snapshot()

        return jsonify({'message': 'Application withdrawn successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


# ============== SKILL TRENDS ROUTES ==============

@api_bp.route('/skill-trends', methods=['GET'])
def get_skill_trends():
    try:
        trends = SkillTrend.query.order_by(SkillTrend.demand_count.desc()).all()
        return jsonify({'trends': [analytics._serialize_skill_trend(t) for t in trends]}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/skill-trends/update', methods=['POST'])
@login_required
def update_skill_trends():
    try:
        if analytics.update_skill_trends():
            return jsonify({'message': 'Skill trends updated successfully'}), 200
        return jsonify({'error': 'Failed to update trends'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ============== LEARNING PATHS ROUTES ==============

@api_bp.route('/learning-paths', methods=['GET'])
def get_learning_paths():
    try:
        paths = LearningPath.query.all()
        student = _get_current_student()
        progress_map = {}
        if student:
            for p in LearningProgress.query.filter_by(student_id=student.user_id).all():
                progress_map[p.learning_path_id] = p

        return jsonify({
            'learning_paths': [
                _serialize_learning_path(path, progress_map.get(path.id))
                for path in paths
            ]
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/learning-paths/<skill_name>', methods=['GET'])
def get_learning_path(skill_name):
    try:
        target = normalize_skill(skill_name)
        path = next(
            (p for p in LearningPath.query.all() if normalize_skill(p.skill_name) == target),
            None,
        )
        if not path:
            return jsonify({'error': 'Learning path not found'}), 404

        student = _get_current_student()
        progress = (
            LearningProgress.query.filter_by(
                student_id=student.user_id, learning_path_id=path.id
            ).first()
            if student
            else None
        )
        return jsonify({'learning_path': _serialize_learning_path(path, progress)}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/learning-paths/<int:path_id>/progress', methods=['POST'])
@_student_login_required
def update_learning_progress(path_id):
    """Toggle/update completed steps for a student's learning path."""
    try:
        student = _get_current_student()
        path = db.session.get(LearningPath, path_id)
        if not path:
            return jsonify({'error': 'Learning path not found'}), 404

        data = request.get_json(silent=True) or {}
        completed_steps = data.get('completed_steps', [])
        total_steps = len(path.get_learning_steps())

        progress = LearningProgress.query.filter_by(
            student_id=student.user_id, learning_path_id=path.id
        ).first()
        if not progress:
            progress = LearningProgress(
                student_id=student.user_id, learning_path_id=path.id
            )
            db.session.add(progress)

        progress.set_completed_steps(completed_steps)
        num_done = len(progress.get_completed_steps())

        if total_steps > 0 and num_done >= total_steps:
            progress.status = 'completed'
            progress.completed_at = utc_now()
            # Optionally add skill to student profile if requested
            if data.get('add_to_profile'):
                skill_norm = normalize_skill(path.skill_name)
                if path.skill_name in PROGRAMMING_LANGUAGES_CATALOG:
                    langs = student.get_programming_languages()
                    if all(normalize_skill(x) != skill_norm for x in langs):
                        langs.append(path.skill_name)
                        student.set_programming_languages(langs)
                tech = student.get_technical_skills()
                if all(normalize_skill(x) != skill_norm for x in tech):
                    tech.append(path.skill_name)
                    student.set_technical_skills(tech)
                student.calculate_completeness()
        elif num_done > 0:
            progress.status = 'in_progress'
            progress.completed_at = None
        else:
            progress.status = 'not_started'
            progress.completed_at = None

        progress.updated_at = utc_now()
        db.session.commit()

        return jsonify({
            'message': 'Progress updated',
            'learning_path': _serialize_learning_path(path, progress),
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


# ============== PUBLIC API ROUTES ==============

@api_bp.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'version': '2.0.0',
        'service': 'SkillZen AI',
        'database': db.engine.dialect.name,
        'timestamp': utc_now().isoformat(),
    }), 200


@api_bp.route('/stats', methods=['GET'])
def get_stats():
    try:
        total_companies = Company.query.filter_by(is_active=True).count()
        vtu_approved = Company.query.filter_by(is_active=True, vtu_approved=True).count()
        total_students = StudentProfileExtended.query.count()
        total_applications = Application.query.count()
        total_learning_paths = LearningPath.query.count()

        return jsonify({
            'total_companies': total_companies,
            'vtu_approved_companies': vtu_approved,
            'active_companies': total_companies,
            'total_students': total_students,
            'total_applications': total_applications,
            'total_learning_paths': total_learning_paths,
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/student/dashboard', methods=['GET'])
@_student_login_required
def get_student_dashboard_bundle():
    """Return personalized KPIs, top AI matches, applications, and recommended learning paths."""
    try:
        student = _get_current_student()
        student_analytics = analytics.get_student_analytics(student.user_id) or {}
        apps = (
            Application.query.filter_by(student_id=student.user_id)
            .order_by(Application.applied_at.desc())
            .all()
        )
        applied_ids = [a.company_id for a in apps]

        companies = Company.query.filter_by(is_active=True, vtu_approved=True).all()
        all_paths = LearningPath.query.all()
        learning_path_skills = {normalize_skill(lp.skill_name) for lp in all_paths}

        student_payload = {
            'cgpa': float(student.cgpa or 0),
            'sgpa': float(student.sgpa or student.cgpa or 0),
            'technical_skills': student.get_technical_skills(),
            'non_technical_skills': student.get_non_technical_skills(),
            'programming_languages': student.get_programming_languages(),
        }
        top_recs = (
            advanced_ai.recommend_with_advanced_ai(
                student_payload,
                companies,
                filters={'eligible_first': True},
                learning_path_skills=learning_path_skills,
            )[:4]
            if companies
            else []
        )

        missing_skill_keys = set()
        for rec in top_recs:
            for s in rec['scores'].get('tech_skills_missing', []):
                missing_skill_keys.add(normalize_skill(s))
            for l in rec['scores'].get('lang_missing', []):
                missing_skill_keys.add(normalize_skill(l))

        progress_map = {
            p.learning_path_id: p
            for p in LearningProgress.query.filter_by(student_id=student.user_id).all()
        }
        serialized_paths = [_serialize_learning_path(lp, progress_map.get(lp.id)) for lp in all_paths]
        # Prioritize paths the student has started or that address missing skills
        serialized_paths.sort(
            key=lambda p: (
                1 if p['progress']['status'] == 'in_progress' else 0,
                1 if normalize_skill(p['skill_name']) in missing_skill_keys else 0,
                p['progress']['percent'],
            ),
            reverse=True,
        )

        return jsonify({
            'student': student.to_dict(),
            'analytics': student_analytics,
            'applications': [_serialize_application(a) for a in apps[:6]],
            'applied_company_ids': applied_ids,
            'top_recommendations': top_recs,
            'recommended_paths': serialized_paths[:4],
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/companies/<int:company_id>/view', methods=['POST'])
def track_company_view(company_id):
    try:
        company = db.session.get(Company, company_id)
        if not company:
            return jsonify({'error': 'Company not found'}), 404
        company.view_count = (company.view_count or 0) + 1
        db.session.commit()
        return jsonify({'message': 'View tracked', 'view_count': company.view_count}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
