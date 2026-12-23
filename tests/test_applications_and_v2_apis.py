import io
import os
import tempfile
import unittest

from app import create_app, db
from app.models import Admin, Company, LearningPath, SkillTrend


class TestApplicationsAndV2Apis(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        db_path = os.path.join(self.tmpdir.name, 'test_v2.db')
        self.app = create_app({
            'TESTING': True,
            'SQLALCHEMY_DATABASE_URI': f'sqlite:///{db_path}',
            'SECRET_KEY': 'test-secret-v2',
            'ADMIN_EMAIL': 'admin@skillzen.com',
        })
        self.client = self.app.test_client()

        with self.app.app_context():
            admin = Admin(username='admin@skillzen.com', email='admin@skillzen.com')
            admin.set_password('adminskillzen@123')
            db.session.add(admin)

            c = Company(
                name='CloudScale',
                description='Cloud backend internship',
                location='Bangalore',
                website='https://cloudscale.example.com',
                min_cgpa=7.0,
                min_sgpa=7.0,
                internship_duration='6 months',
                stipend_range='20,000 - 25,000',
                is_active=True,
                vtu_approved=True,
            )
            c.set_technical_skills(['Python', 'Docker', 'AWS'])
            c.set_programming_languages(['Python'])
            c.set_non_technical_skills(['Communication'])
            db.session.add(c)

            lp = LearningPath(
                skill_name='AWS',
                difficulty='intermediate',
                estimated_time='8 weeks',
                completion_rate=60.0,
            )
            lp.set_prerequisites(['Linux'])
            lp.set_resources({'courses': []})
            lp.set_learning_steps([
                {'step': 1, 'title': 'IAM', 'duration': '1w', 'topics': ['Roles']},
                {'step': 2, 'title': 'EC2 & S3', 'duration': '2w', 'topics': ['EC2', 'S3']},
            ])
            db.session.add(lp)

            trend = SkillTrend(
                skill_name='AWS',
                category='technical',
                demand_count=12,
                student_count=4,
                growth_rate=55.0,
                trend_status='hot',
            )
            db.session.add(trend)
            db.session.commit()

            self.company_id = c.id
            self.path_id = lp.id

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.engine.dispose()
        self.tmpdir.cleanup()

    def test_all_pages_and_skills_catalog(self):
        for route in (
            '/', '/login', '/student-dashboard', '/student', '/dashboard',
            '/profile', '/applications', '/skill-trends', '/learning-paths',
        ):
            res = self.client.get(route)
            self.assertEqual(res.status_code, 200, f"Route {route} failed")

        # /admin redirects to /login when unauthenticated
        admin_anon = self.client.get('/admin')
        self.assertEqual(admin_anon.status_code, 302)
        self.assertIn('/login', admin_anon.headers.get('Location', ''))

        # Confirm public home navbar has no admin toggle/link when unauthenticated
        home_html = self.client.get('/').get_data(as_text=True)
        self.assertNotIn('href="/admin"', home_html)

        # Verify expanded multi-domain skills catalog
        skills = self.client.get('/student/skills/all').get_json()
        cats = skills.get('technical_categories', {})
        for domain in (
            'Software, AI & Data',
            'Cloud, Security & IT',
            'Design, Product & Business Tools',
            'Industry-Specific Skills',
        ):
            self.assertIn(domain, cats)
        self.assertIn('Generative AI', skills['technical_skills'])
        self.assertIn('Zero-Trust Security', skills['technical_skills'])
        self.assertIn('Electronic Health Records', skills['technical_skills'])
        self.assertIn('Financial Modeling', skills['technical_skills'])
        self.assertIn('CAD/Design Tools', skills['technical_skills'])
        self.assertIn('HTML/CSS', skills['programming_languages'])
        self.assertIn('Stakeholder Management', skills['non_technical_skills'])
        self.assertGreaterEqual(len(skills.get('track_presets', [])), 5)

        # Malformed pagination values fall back safely without 500 error
        bad_page_rec = self.client.post('/student/recommend', json={
            'cgpa': 8.2,
            'technical_skills': ['Python'],
            'programming_languages': ['Python'],
            'page': 'not-a-number',
            'per_page': 'oops',
        })
        self.assertEqual(bad_page_rec.status_code, 200)

    def test_recommendation_application_and_admin_pipeline(self):
        # Register student
        reg = self.client.post('/auth/student/register', json={
            'full_name': 'Karthik N',
            'email': 'karthik@vtu.ac.in',
            'cgpa': 8.2,
            'password': 'secret123',
            'technical_skills': ['Python', 'Docker'],
            'programming_languages': ['Python'],
        })
        self.assertEqual(reg.status_code, 201)
        student_id = reg.get_json()['student']['user_id']

        # Get AI recommendations
        rec_res = self.client.post('/student/recommend', json={
            'cgpa': 8.2,
            'sgpa': 8.2,
            'technical_skills': ['Python', 'Docker'],
            'programming_languages': ['Python'],
            'non_technical_skills': ['Communication'],
        })
        self.assertEqual(rec_res.status_code, 200)
        rec_json = rec_res.get_json()
        self.assertEqual(rec_json['eligible_companies'], 1)
        top_score = rec_json['recommendations'][0]['scores']['total_score']

        # Apply to company
        app_res = self.client.post('/api/applications', json={
            'company_id': self.company_id,
            'match_score': top_score,
        })
        self.assertEqual(app_res.status_code, 201)
        app_id = app_res.get_json()['application_id']

        # Duplicate application handled cleanly
        dup_app = self.client.post('/api/applications', json={'company_id': self.company_id})
        self.assertEqual(dup_app.status_code, 200)
        self.assertTrue(dup_app.get_json()['already_applied'])

        # Student updates notes
        note_res = self.client.put(f'/api/applications/{app_id}/notes', json={'notes': 'Interview next week'})
        self.assertEqual(note_res.status_code, 200)

        # Student cannot self-accept
        self.assertEqual(
            self.client.put(f'/api/applications/{app_id}/status', json={'status': 'accepted'}).status_code,
            401,
        )

        # Admin logs in via admin@skillzen.com and accepts application
        self.assertEqual(
            self.client.post('/auth/login', json={'username': 'admin@skillzen.com', 'password': 'adminskillzen@123'}).status_code,
            200,
        )
        admin_apps = self.client.get('/admin/applications')
        self.assertEqual(admin_apps.status_code, 200)
        self.assertEqual(len(admin_apps.get_json()['applications']), 1)

        accept_res = self.client.put(
            f'/admin/applications/{app_id}/status',
            json={'status': 'accepted', 'notes': 'Selected'},
        )
        self.assertEqual(accept_res.status_code, 200)
        self.assertEqual(
            self.client.get(f'/profile/{student_id}').get_json()['profile']['applications_accepted'],
            1,
        )

        # Invalid status rejected
        self.assertEqual(
            self.client.put(f'/admin/applications/{app_id}/status', json={'status': 'bogus'}).status_code,
            400,
        )

        # Track view & withdraw application
        view_res = self.client.post(f'/api/companies/{self.company_id}/view')
        self.assertEqual(view_res.status_code, 200)
        self.assertEqual(view_res.get_json()['view_count'], 1)

        del_res = self.client.delete(f'/api/applications/{app_id}')
        self.assertEqual(del_res.status_code, 200)
        self.assertEqual(
            self.client.get(f'/profile/{student_id}').get_json()['profile']['applications_accepted'],
            0,
        )

        # Admin CSV bulk import
        csv_data = (
            'Name,Location,Email,Phone,Website,Min CGPA,Min SGPA,Duration,Stipend,'
            'Technical Skills,Programming Languages,Active,VTU Approved\n'
            'DataNova,Bangalore,hi@datanova.in,9999999999,https://datanova.in,7.5,7.5,6 months,30000,'
            '"Python, SQL",Python,True,True\n'
        ).encode('utf-8')
        imp = self.client.post(
            '/admin/companies/import-csv',
            data={'file': (io.BytesIO(csv_data), 'companies.csv')},
            content_type='multipart/form-data',
        )
        self.assertEqual(imp.status_code, 201)
        self.assertEqual(imp.get_json()['imported'], 1)

    def test_analytics_learning_progress_and_trends(self):
        # Verify previously unregistered analytics blueprint endpoints return 200
        self.assertEqual(self.client.get('/analytics/platform-stats').status_code, 200)
        self.assertEqual(self.client.get('/analytics/trending-skills').status_code, 200)
        self.assertEqual(self.client.get('/analytics/skill-gap-summary').status_code, 200)
        self.assertEqual(self.client.get('/analytics/timeline?days=30').status_code, 200)
        self.assertEqual(self.client.get('/api/skill-trends').status_code, 200)
        self.assertEqual(self.client.get('/api/learning-paths/aws').status_code, 200)

        # Register student and complete a learning path with add_to_profile=True
        reg = self.client.post('/auth/student/register', json={
            'full_name': 'Divya M',
            'email': 'divya@vtu.ac.in',
            'cgpa': 8.0,
            'password': 'secret123',
            'technical_skills': ['Python'],
            'programming_languages': ['Python'],
        })
        user_id = reg.get_json()['student']['user_id']

        prog = self.client.post(f'/api/learning-paths/{self.path_id}/progress', json={
            'completed_steps': [1, 2],
            'add_to_profile': True,
        })
        self.assertEqual(prog.status_code, 200)
        self.assertEqual(prog.get_json()['learning_path']['progress']['status'], 'completed')

        prof = self.client.get(f'/profile/{user_id}').get_json()['profile']
        self.assertIn('AWS', prof['technical_skills'])

        # Unified login routes student -> /student-dashboard and dashboard bundle loads
        self.client.post('/auth/student/logout')
        self.assertEqual(self.client.get('/api/student/dashboard').status_code, 401)

        uni_stu = self.client.post('/auth/unified-login', json={
            'identifier': 'divya@vtu.ac.in',
            'password': 'secret123',
        })
        self.assertEqual(uni_stu.status_code, 200)
        self.assertEqual(uni_stu.get_json()['role'], 'student')
        self.assertEqual(uni_stu.get_json()['redirect'], '/student-dashboard')

        sd = self.client.get('/api/student/dashboard')
        self.assertEqual(sd.status_code, 200)
        sd_json = sd.get_json()
        self.assertEqual(sd_json['student']['full_name'], 'Divya M')
        self.assertGreaterEqual(len(sd_json['top_recommendations']), 1)
        self.assertGreaterEqual(len(sd_json['recommended_paths']), 1)


if __name__ == '__main__':
    unittest.main()
