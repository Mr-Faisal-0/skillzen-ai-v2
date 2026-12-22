"""
SkillZen AI v2.0 - Complete Database Models
Extended with student authentication, analytics, profiles, applications, and learning progress
"""

from datetime import datetime, timezone
import json
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash
from app import db


def utc_now():
    """Return a naive UTC datetime compatible with existing SQLite timestamps."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _safe_json_loads(raw_value, default):
    """Safely parse a JSON column into a Python value."""
    if not raw_value:
        return default
    if isinstance(raw_value, (list, dict)):
        return raw_value
    try:
        return json.loads(raw_value)
    except (TypeError, ValueError):
        return default


class Admin(UserMixin, db.Model):
    """Admin user model"""
    __tablename__ = 'admins'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<Admin {self.username}>'


class Company(db.Model):
    """Company model for internship opportunities"""
    __tablename__ = 'companies'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    location = db.Column(db.String(200), nullable=True)

    # Contact & Portal Links
    email = db.Column(db.String(120), nullable=True)
    phone = db.Column(db.String(20), nullable=True)
    website = db.Column(db.String(200), nullable=True)
    internyet_url = db.Column(db.String(300), nullable=True)

    # Requirements
    min_cgpa = db.Column(db.Float, default=6.0)
    min_sgpa = db.Column(db.Float, default=6.0)

    # Skills (JSON)
    technical_skills = db.Column(db.Text, nullable=False)
    non_technical_skills = db.Column(db.Text, nullable=True)
    programming_languages = db.Column(db.Text, nullable=False)

    # Details
    internship_duration = db.Column(db.String(50), nullable=True)
    stipend_range = db.Column(db.String(50), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    vtu_approved = db.Column(db.Boolean, default=True)

    # Analytics
    view_count = db.Column(db.Integer, default=0)
    application_count = db.Column(db.Integer, default=0)

    # Timestamps
    created_at = db.Column(db.DateTime, default=utc_now)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)

    def get_technical_skills(self):
        return _safe_json_loads(self.technical_skills, [])

    def get_non_technical_skills(self):
        return _safe_json_loads(self.non_technical_skills, [])

    def get_programming_languages(self):
        return _safe_json_loads(self.programming_languages, [])

    def set_technical_skills(self, skills_list):
        self.technical_skills = json.dumps(list(skills_list or []))

    def set_non_technical_skills(self, skills_list):
        self.non_technical_skills = json.dumps(list(skills_list or []))

    def set_programming_languages(self, languages_list):
        self.programming_languages = json.dumps(list(languages_list or []))

    def get_apply_url(self):
        return self.internyet_url or (
            'https://vtu.internyet.in/companies' if self.vtu_approved else self.website
        )

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'location': self.location,
            'email': self.email,
            'phone': self.phone,
            'website': self.website,
            'internyet_url': self.internyet_url,
            'apply_url': self.get_apply_url(),
            'min_cgpa': float(self.min_cgpa or 0),
            'min_sgpa': float(self.min_sgpa or 0),
            'technical_skills': self.get_technical_skills(),
            'non_technical_skills': self.get_non_technical_skills(),
            'programming_languages': self.get_programming_languages(),
            'duration': self.internship_duration,
            'stipend_range': self.stipend_range,
            'is_active': bool(self.is_active),
            'vtu_approved': bool(self.vtu_approved),
            'view_count': self.view_count or 0,
            'application_count': self.application_count or 0,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f'<Company {self.name}>'


class StudentProfileExtended(db.Model):
    """Extended student profile with authentication and full portfolio details"""
    __tablename__ = 'student_profiles_extended'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(100), unique=True, nullable=False, index=True)

    # Personal Information & Authentication
    full_name = db.Column(db.String(200), nullable=True)
    email = db.Column(db.String(120), unique=True, nullable=True, index=True)
    password_hash = db.Column(db.String(255), nullable=True)
    phone = db.Column(db.String(20), nullable=True)
    avatar_url = db.Column(db.String(500), nullable=True)

    # Academic Information
    cgpa = db.Column(db.Float, nullable=False)
    sgpa = db.Column(db.Float, nullable=True)
    branch = db.Column(db.String(100), nullable=True)
    semester = db.Column(db.Integer, nullable=True)
    college = db.Column(db.String(200), nullable=True)
    usn = db.Column(db.String(50), nullable=True)

    # Skills (JSON)
    technical_skills = db.Column(db.Text, nullable=False)
    non_technical_skills = db.Column(db.Text, nullable=True)
    programming_languages = db.Column(db.Text, nullable=False)

    # Portfolio
    github_url = db.Column(db.String(200), nullable=True)
    linkedin_url = db.Column(db.String(200), nullable=True)
    portfolio_url = db.Column(db.String(200), nullable=True)
    resume_url = db.Column(db.String(500), nullable=True)

    # Projects (JSON array)
    projects = db.Column(db.Text, nullable=True)

    # Certifications (JSON array)
    certifications = db.Column(db.Text, nullable=True)

    # Achievements (JSON array)
    achievements = db.Column(db.Text, nullable=True)

    # Analytics
    profile_views = db.Column(db.Integer, default=0)
    applications_sent = db.Column(db.Integer, default=0)
    applications_accepted = db.Column(db.Integer, default=0)
    profile_completeness = db.Column(db.Float, default=0.0)

    # Preferences
    preferred_locations = db.Column(db.Text, nullable=True)
    preferred_stipend_min = db.Column(db.Integer, nullable=True)

    # Timestamps
    created_at = db.Column(db.DateTime, default=utc_now)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)
    last_active = db.Column(db.DateTime, default=utc_now)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        if not self.password_hash:
            return False
        return check_password_hash(self.password_hash, password)

    def get_technical_skills(self):
        return _safe_json_loads(self.technical_skills, [])

    def set_technical_skills(self, skills):
        self.technical_skills = json.dumps(list(skills or []))

    def get_non_technical_skills(self):
        return _safe_json_loads(self.non_technical_skills, [])

    def set_non_technical_skills(self, skills):
        self.non_technical_skills = json.dumps(list(skills or []))

    def get_programming_languages(self):
        return _safe_json_loads(self.programming_languages, [])

    def set_programming_languages(self, langs):
        self.programming_languages = json.dumps(list(langs or []))

    def get_projects(self):
        return _safe_json_loads(self.projects, [])

    def set_projects(self, projects_list):
        self.projects = json.dumps(list(projects_list or []))

    def get_certifications(self):
        return _safe_json_loads(self.certifications, [])

    def set_certifications(self, cert_list):
        self.certifications = json.dumps(list(cert_list or []))

    def get_achievements(self):
        return _safe_json_loads(self.achievements, [])

    def set_achievements(self, achievements_list):
        self.achievements = json.dumps(list(achievements_list or []))

    def get_preferred_locations(self):
        return _safe_json_loads(self.preferred_locations, [])

    def set_preferred_locations(self, locations_list):
        self.preferred_locations = json.dumps(list(locations_list or []))

    def calculate_completeness(self):
        """Calculate profile completeness percentage across 18 fields."""
        total_fields = 18
        filled_fields = 0

        if self.full_name: filled_fields += 1
        if self.email: filled_fields += 1
        if self.phone: filled_fields += 1
        if self.avatar_url: filled_fields += 1
        if self.cgpa and self.cgpa > 0: filled_fields += 1
        if self.branch: filled_fields += 1
        if self.college: filled_fields += 1
        if self.usn: filled_fields += 1
        if len(self.get_technical_skills()) > 0: filled_fields += 1
        if len(self.get_programming_languages()) > 0: filled_fields += 1
        if self.github_url: filled_fields += 1
        if self.linkedin_url: filled_fields += 1
        if self.resume_url: filled_fields += 1
        if len(self.get_projects()) > 0: filled_fields += 1
        if len(self.get_certifications()) > 0: filled_fields += 1
        if self.portfolio_url: filled_fields += 1
        if len(self.get_non_technical_skills()) > 0: filled_fields += 1
        if len(self.get_achievements()) > 0: filled_fields += 1

        self.profile_completeness = round((filled_fields / total_fields) * 100, 2)
        return self.profile_completeness

    def to_dict(self):
        return {
            'user_id': self.user_id,
            'full_name': self.full_name,
            'email': self.email,
            'phone': self.phone,
            'avatar_url': self.avatar_url,
            'cgpa': self.cgpa,
            'sgpa': self.sgpa,
            'branch': self.branch,
            'semester': self.semester,
            'college': self.college,
            'usn': self.usn,
            'technical_skills': self.get_technical_skills(),
            'non_technical_skills': self.get_non_technical_skills(),
            'programming_languages': self.get_programming_languages(),
            'github_url': self.github_url,
            'linkedin_url': self.linkedin_url,
            'portfolio_url': self.portfolio_url,
            'resume_url': self.resume_url,
            'projects': self.get_projects(),
            'certifications': self.get_certifications(),
            'achievements': self.get_achievements(),
            'preferred_locations': self.get_preferred_locations(),
            'preferred_stipend_min': self.preferred_stipend_min,
            'profile_views': self.profile_views or 0,
            'applications_sent': self.applications_sent or 0,
            'applications_accepted': self.applications_accepted or 0,
            'profile_completeness': self.profile_completeness or 0.0,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_active': self.last_active.isoformat() if self.last_active else None,
        }

    def __repr__(self):
        return f'<StudentProfileExtended {self.user_id}>'


class Application(db.Model):
    """Track student applications to companies"""
    __tablename__ = 'applications'

    VALID_STATUSES = {'applied', 'viewed', 'shortlisted', 'interview', 'rejected', 'accepted'}

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(100), nullable=False, index=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id'), nullable=False)

    # Application Status
    status = db.Column(db.String(50), default='applied')

    # Match Score
    match_score = db.Column(db.Float, nullable=True)

    # Notes
    notes = db.Column(db.Text, nullable=True)

    # Timestamps
    applied_at = db.Column(db.DateTime, default=utc_now)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)
    viewed_at = db.Column(db.DateTime, nullable=True)

    # Relationship
    company = db.relationship('Company', backref='applications')

    def __repr__(self):
        return f'<Application {self.student_id} -> {self.company_id}>'


class SkillTrend(db.Model):
    """Track trending skills and technologies"""
    __tablename__ = 'skill_trends'

    id = db.Column(db.Integer, primary_key=True)
    skill_name = db.Column(db.String(100), unique=True, nullable=False, index=True)
    category = db.Column(db.String(50), nullable=False)  # technical, programming, soft_skill

    # Trend Data
    demand_count = db.Column(db.Integer, default=0)
    student_count = db.Column(db.Integer, default=0)
    growth_rate = db.Column(db.Float, default=0.0)
    trend_status = db.Column(db.String(20), default='stable')  # emerging, hot, stable, declining

    # Impact
    avg_salary_boost = db.Column(db.Float, default=0.0)
    difficulty_level = db.Column(db.String(20), default='medium')  # easy, medium, hard

    # Metadata
    description = db.Column(db.Text, nullable=True)
    icon = db.Column(db.String(50), nullable=True)
    color = db.Column(db.String(20), nullable=True)

    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)

    def __repr__(self):
        return f'<SkillTrend {self.skill_name}>'


class LearningPath(db.Model):
    """Skill learning paths and recommendations"""
    __tablename__ = 'learning_paths'

    id = db.Column(db.Integer, primary_key=True)
    skill_name = db.Column(db.String(100), nullable=False, index=True)

    # Path Information
    difficulty = db.Column(db.String(20), nullable=False)
    estimated_time = db.Column(db.String(50), nullable=True)
    prerequisites = db.Column(db.Text, nullable=True)  # JSON array

    # Learning Resources (JSON)
    resources = db.Column(db.Text, nullable=False)

    # Steps (JSON)
    learning_steps = db.Column(db.Text, nullable=True)

    # Success metrics
    completion_rate = db.Column(db.Float, default=0.0)
    avg_time_to_learn = db.Column(db.String(50), nullable=True)

    created_at = db.Column(db.DateTime, default=utc_now)

    def get_resources(self):
        return _safe_json_loads(self.resources, {})

    def set_resources(self, resources_dict):
        self.resources = json.dumps(resources_dict or {})

    def get_prerequisites(self):
        return _safe_json_loads(self.prerequisites, [])

    def set_prerequisites(self, prereq_list):
        self.prerequisites = json.dumps(list(prereq_list or []))

    def get_learning_steps(self):
        return _safe_json_loads(self.learning_steps, [])

    def set_learning_steps(self, steps_list):
        self.learning_steps = json.dumps(list(steps_list or []))

    def __repr__(self):
        return f'<LearningPath {self.skill_name}>'


class LearningProgress(db.Model):
    """Tracks per-student progress on a learning path."""
    __tablename__ = 'learning_progress'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(100), nullable=False, index=True)
    learning_path_id = db.Column(db.Integer, db.ForeignKey('learning_paths.id'), nullable=False)
    completed_steps = db.Column(db.Text, default='[]')  # JSON list of step integers
    status = db.Column(db.String(30), default='in_progress')  # not_started, in_progress, completed
    started_at = db.Column(db.DateTime, default=utc_now)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)
    completed_at = db.Column(db.DateTime, nullable=True)

    learning_path = db.relationship('LearningPath', backref='progress_records')

    __table_args__ = (
        db.UniqueConstraint('student_id', 'learning_path_id', name='uq_student_learning_path'),
    )

    def get_completed_steps(self):
        return _safe_json_loads(self.completed_steps, [])

    def set_completed_steps(self, steps):
        clean_steps = sorted({int(s) for s in (steps or [])})
        self.completed_steps = json.dumps(clean_steps)

    def __repr__(self):
        return f'<LearningProgress {self.student_id} -> path {self.learning_path_id}>'


class PlatformAnalytics(db.Model):
    """Platform-wide analytics and statistics"""
    __tablename__ = 'platform_analytics'

    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, unique=True, nullable=False, index=True)

    # Daily Stats
    total_students = db.Column(db.Integer, default=0)
    active_students = db.Column(db.Integer, default=0)
    new_registrations = db.Column(db.Integer, default=0)

    total_companies = db.Column(db.Integer, default=0)
    active_companies = db.Column(db.Integer, default=0)

    total_applications = db.Column(db.Integer, default=0)
    successful_placements = db.Column(db.Integer, default=0)

    # Engagement
    avg_match_score = db.Column(db.Float, default=0.0)
    avg_profile_completeness = db.Column(db.Float, default=0.0)

    created_at = db.Column(db.DateTime, default=utc_now)

    def __repr__(self):
        return f'<PlatformAnalytics {self.date}>'
