"""
SkillZen AI - Main Application Entry Point
Alternative to run.py - can be used for production deployment
"""

from app import create_app, db
from app.models import Admin, Company, StudentProfileExtended
import os
import sys

# Create Flask application
app = create_app()

@app.shell_context_processor
def make_shell_context():
    """
    Make database models available in Flask shell
    Usage: flask shell
    """
    return {
        'db': db,
        'Admin': Admin,
        'Company': Company,
        'StudentProfileExtended': StudentProfileExtended
    }


@app.cli.command()
def init_db():
    """
    Initialize database tables
    Usage: flask init-db
    """
    db.create_all()
    print("✅ Database tables created successfully!")


@app.cli.command()
def seed_db():
    """
    Seed database with sample companies and v2.0 data
    Usage: flask seed-db
    """
    from seed_data import seed_database
    from seed_advanced import seed_all
    seed_database()
    seed_all()
    print("✅ Database seeded successfully!")


@app.cli.command()
def create_admin():
    """
    Create admin user interactively
    Usage: flask create-admin
    """
    username = input("Enter admin username: ")
    password = input("Enter admin password: ")
    email = input("Enter admin email (optional): ")
    
    admin = Admin(username=username)
    admin.set_password(password)
    if email:
        admin.email = email
    
    db.session.add(admin)
    db.session.commit()
    
    print(f"✅ Admin user '{username}' created successfully!")


@app.cli.command()
def reset_db():
    """
    Reset database (drop all tables and recreate)
    Usage: flask reset-db
    """
    confirm = input("⚠️  This will delete all data. Are you sure? (yes/no): ")
    if confirm.lower() == 'yes':
        db.drop_all()
        db.create_all()
        print("✅ Database reset successfully!")
    else:
        print("❌ Database reset cancelled.")


@app.cli.command()
def routes():
    """
    Display all registered routes
    Usage: flask routes
    """
    print("\n" + "="*80)
    print("Registered Routes:")
    print("="*80)
    
    for rule in app.url_map.iter_rules():
        methods = ','.join(sorted(rule.methods - {'HEAD', 'OPTIONS'}))
        print(f"{rule.endpoint:50s} {methods:20s} {rule.rule}")
    
    print("="*80 + "\n")


@app.cli.command()
def train_ai():
    """
    Train and evaluate the SkillZen AI matcher across all domain clusters
    Usage: flask train-ai
    """
    from app.ai_engine import CAREER_TRACK_PRESETS
    from app.ai_engine_advanced import AdvancedAI

    companies = Company.query.filter_by(is_active=True).all()
    engine = AdvancedAI(use_bert=False)
    vocab_size = engine.train_ontology(extra_companies=companies)
    print(f"Trained AI ontology + {len(companies)} companies (vocabulary size: {vocab_size})")
    for preset in CAREER_TRACK_PRESETS:
        recs = engine.recommend_with_advanced_ai(
            {
                'cgpa': preset['cgpa'],
                'sgpa': preset['sgpa'],
                'technical_skills': preset['technical_skills'],
                'programming_languages': preset['programming_languages'],
                'non_technical_skills': preset['non_technical_skills'],
            },
            companies,
        )
        top = recs[0] if recs else None
        if top:
            print(
                f"  [{preset['label']}] -> Top Match: {top['company']['name']} "
                f"({top['scores']['total_score']}%, semantic {top['scores']['semantic_similarity']}%)"
            )


def sync_docs_seed(output_path=None):
    """Export updated VTU skills and active DB companies into docs/js/data.js for GitHub Pages."""
    import json
    import re
    from pathlib import Path
    from app.ai_engine import (
        CAREER_TRACK_PRESETS,
        NON_TECHNICAL_SKILLS_CATALOG,
        PROGRAMMING_LANGUAGES_CATALOG,
        SKILL_SYNONYMS,
        TECHNICAL_SKILL_CATEGORIES,
    )

    target = Path(output_path) if output_path else Path(__file__).resolve().parent / 'docs' / 'js' / 'data.js'
    existing_raw = target.read_text(encoding='utf-8')
    match = re.search(r'window\.SKILLZEN_SEED\s*=\s*(\{.*\})\s*;?\s*$', existing_raw, re.S)
    seed_obj = json.loads(match.group(1)) if match else {}

    seed_obj['technicalCategories'] = TECHNICAL_SKILL_CATEGORIES
    seed_obj['programmingLanguages'] = PROGRAMMING_LANGUAGES_CATALOG
    seed_obj['nonTechnicalSkills'] = NON_TECHNICAL_SKILLS_CATALOG
    seed_obj['skillSynonyms'] = SKILL_SYNONYMS
    seed_obj['trackPresets'] = CAREER_TRACK_PRESETS
    seed_obj.pop('demoStudent', None)

    active_companies = Company.query.filter_by(is_active=True).order_by(Company.id.asc()).all()
    if active_companies:
        seed_obj['companies'] = [c.to_dict() for c in active_companies]

    target.write_text(
        f'window.SKILLZEN_SEED = {json.dumps(seed_obj, indent=2, ensure_ascii=False)};\n',
        encoding='utf-8',
    )
    return len(seed_obj.get('companies', []))


@app.cli.command()
def sync_docs():
    """
    Sync VTU skills & DB companies into docs/js/data.js for GitHub Pages
    Usage: flask sync-docs
    """
    count = sync_docs_seed()
    print(f"✅ Synced VTU skills + {count} companies into docs/js/data.js!")


@app.cli.command()
def test():
    """
    Run tests
    Usage: flask test
    """
    import subprocess
    result = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'])
    sys.exit(result.returncode)


if __name__ == '__main__':
    # Get configuration from environment
    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', 5001))
    debug = os.getenv('DEBUG', 'True').lower() == 'true'
    
    print("\n" + "="*80)
    print("🚀 SkillZen AI Server Starting...")
    print("="*80)
    print(f"📍 Server: http://localhost:{port}")
    print(f"🔧 Debug: {debug}")
    print(f"📊 Database: {app.config['SQLALCHEMY_DATABASE_URI']}")
    print("="*80 + "\n")
    
    # Run the application
    app.run(host=host, port=port, debug=debug)
