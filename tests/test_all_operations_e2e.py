import io
import json
import os
import tempfile
import unittest

from app import create_app, db
from app.ai_engine import (
    SkillZenAI,
    TECHNICAL_SKILL_CATEGORIES,
    filter_companies,
    format_skill_display,
    get_domain_tags,
    infer_skills_from_domain,
    normalize_skill,
    parse_stipend_min,
)
from app.ai_engine_advanced import AdvancedAI
from app.analytics import AnalyticsEngine
from app.models import (
    Admin,
    Application,
    Company,
    LearningPath,
    LearningProgress,
    PlatformAnalytics,
    SkillTrend,
    StudentProfileExtended,
    _safe_json_loads,
)
from seed_advanced import seed_all
from seed_data import seed_database


class AllOperationsE2ETestCase(unittest.TestCase):
    """Comprehensive function-by-function and route-by-route verification suite."""

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, 'e2e_test.db')
        self.upload_dir = os.path.join(self.tmpdir.name, 'uploads')
        os.makedirs(self.upload_dir, exist_ok=True)

        self.app = create_app({
            'TESTING': True,
            'SQLALCHEMY_DATABASE_URI': f'sqlite:///{self.db_path}',
            'UPLOAD_FOLDER': self.upload_dir,
            'WTF_CSRF_ENABLED': False,
            'SESSION_COOKIE_SECURE': False,
        })

        with self.app.app_context():
            db.create_all()
            admin_email = self.app.config['ADMIN_EMAIL']
            admin = Admin(username=admin_email, email=admin_email)
            admin.set_password(os.getenv('ADMIN_PASSWORD', 'adminskillzen@123'))
            db.session.add(admin)
            db.session.commit()
            seed_database()
            seed_all()

        self.client = self.app.test_client()
        self.admin_email = self.app.config['ADMIN_EMAIL']
        self.admin_password = os.getenv('ADMIN_PASSWORD', 'adminskillzen@123')

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.engine.dispose()
        self.tmpdir.cleanup()

    def _login_admin(self, client=None):
        c = client or self.client
        resp = c.post('/auth/login', json={
            'username': self.admin_email,
            'password': self.admin_password,
        })
        self.assertEqual(resp.status_code, 200)
        return resp

    # 1. AI Engine & Helper Functions
    def test_standard_ai_helpers_and_methods(self):
        self.assertEqual(normalize_skill('ML'), 'machine learning')
        self.assertEqual(normalize_skill('k8s'), 'kubernetes')
        self.assertEqual(normalize_skill('GenAI'), 'generative ai')
        self.assertEqual(normalize_skill('ReactJS'), 'react')
        self.assertEqual(normalize_skill('  '), '')
        self.assertEqual(normalize_skill(None), '')

        self.assertEqual(format_skill_display('html'), 'HTML')
        self.assertEqual(format_skill_display('ui/ux design'), 'UI/UX Design')
        self.assertEqual(format_skill_display('generative ai'), 'Generative AI')
        self.assertEqual(
            format_skill_display('custom tool', {'custom tool': 'CustomTool'}),
            'CustomTool',
        )
        self.assertEqual(format_skill_display('distributed systems'), 'Distributed Systems')
        self.assertEqual(format_skill_display(''), '')

        self.assertIn('ai', get_domain_tags('machine learning'))
        self.assertEqual(get_domain_tags('nonexistent_xyz_skill'), '')

        self.assertEqual(parse_stipend_min('15,000 - 20,000'), 15000)
        self.assertEqual(parse_stipend_min('50k'), 50000)
        self.assertEqual(parse_stipend_min('25k - 40k/month'), 25000)
        self.assertEqual(parse_stipend_min('Unpaid'), 0)
        self.assertEqual(parse_stipend_min(None), 0)

        engine = SkillZenAI()
        self.assertEqual(engine.normalize_skill('psql'), 'postgresql')
        self.assertEqual(engine._get_recommendation_text(95), 'Excellent match! Apply immediately.')
        self.assertEqual(engine._get_recommendation_text(80), 'Great match! Strong candidate.')
        self.assertEqual(engine._get_recommendation_text(65), 'Good match! Consider applying.')
        self.assertEqual(engine._get_recommendation_text(52), 'Fair match. Improve key skills first.')
        self.assertEqual(engine._get_recommendation_text(30), 'Low match. Significant skill gap exists.')

        with self.app.app_context():
            companies = Company.query.filter_by(is_active=True).all()
            bangalore = filter_companies(companies, {'location': 'Bangalore'})
            self.assertTrue(len(bangalore) > 0)
            self.assertTrue(all('bangalore' in (c.location or '').lower() for c in bangalore))

            high_stipend = filter_companies(companies, {'min_stipend': 40000})
            self.assertTrue(all(parse_stipend_min(c.stipend_range) >= 40000 for c in high_stipend))

            ai_filtered = filter_companies(companies, {'search': 'Sarvam'})
            self.assertTrue(any('Sarvam' in c.name for c in ai_filtered))

            low_gpa_student = {
                'cgpa': 5.0,
                'sgpa': 5.0,
                'technical_skills': ['Machine Learning', 'NLP'],
                'programming_languages': ['Python'],
                'non_technical_skills': ['Communication'],
            }
            recs_match = engine.recommend_companies(
                low_gpa_student,
                companies,
                filters={'sort_by': 'match'},
                learning_path_skills={'deep learning', 'docker'},
            )
            self.assertEqual(len(recs_match), len(companies))
            self.assertFalse(recs_match[0]['eligible'])
            self.assertEqual(recs_match[0]['gap_analysis']['priority_actions'][0]['priority'], 'CRITICAL')

            recs_stipend = engine.recommend_companies(
                {'cgpa': 9.2, 'sgpa': 9.2, 'technical_skills': ['Python'], 'programming_languages': ['Python']},
                companies,
                filters={'sort_by': 'stipend', 'eligible_only': True},
            )
            self.assertTrue(all(r['eligible'] for r in recs_stipend))
            stipends = [r['company']['stipend_min'] for r in recs_stipend]
            self.assertEqual(stipends, sorted(stipends, reverse=True))

            recs_score = engine.recommend_companies(
                {'cgpa': 9.2, 'sgpa': 9.2, 'technical_skills': ['Cloud Computing'], 'programming_languages': ['Java']},
                companies,
                filters={'sort_by': 'score'},
            )
            scores = [r['scores']['total_score'] for r in recs_score]
            self.assertEqual(scores, sorted(scores, reverse=True))

    def test_advanced_ai_engine_methods(self):
        adv = AdvancedAI(use_bert=False)
        self.assertEqual(adv.normalize_skill('tf'), 'tensorflow')
        doc = adv._build_skill_document(['ML', 'PostgreSQL'])
        self.assertIn('machine learning', doc)
        self.assertIn('postgresql', doc)

        sim_high = adv.calculate_semantic_similarity(['Machine Learning', 'NLP', 'Python'], ['Machine Learning', 'Deep Learning', 'Python'])
        sim_low = adv.calculate_semantic_similarity(['HTML', 'CSS'], ['Equipment Maintenance', 'Safety Compliance'])
        self.assertGreater(sim_high, sim_low)
        self.assertEqual(adv.calculate_semantic_similarity([], ['Python']), 0.0)

        with self.app.app_context():
            companies = Company.query.filter_by(is_active=True).all()
            vocab_size = adv.train_ontology(extra_companies=companies)
            self.assertGreater(vocab_size, 1000)

            batch_sims = adv._batch_semantic_similarities(['Python', 'React', 'SQL'], companies)
            self.assertEqual(len(batch_sims), len(companies))

            self.assertEqual(adv._estimate_improvement_time([]), 'No improvements needed')
            self.assertEqual(adv._estimate_improvement_time([{'priority': 'LOW'}] * 4), '2-4 weeks of practice')
            self.assertEqual(adv._estimate_improvement_time([{'priority': 'HIGH'}]), '1-2 months of learning')
            self.assertEqual(adv._estimate_improvement_time([{'priority': 'HIGH'}] * 3), '2-3 months of focused learning')

            recs = adv.recommend_with_advanced_ai(
                {
                    'cgpa': 8.7,
                    'sgpa': 8.9,
                    'technical_skills': ['UI/UX Design', 'Wireframing', 'Figma'],
                    'programming_languages': ['JavaScript'],
                    'non_technical_skills': ['Communication'],
                },
                companies,
                filters={'sort_by': 'match'},
                learning_path_skills={'react', 'prototyping'},
            )
            self.assertEqual(len(recs), len(companies))
            self.assertEqual(recs[0]['ai_engine'], 'TF-IDF')
            self.assertIn('semantic_similarity', recs[0]['scores'])
            self.assertIn('traditional_score', recs[0]['scores'])
            self.assertIn('estimated_improvement_time', recs[0]['gap_analysis'])
            self.assertIn('strengths', recs[0]['gap_analysis'])

    # 2. Models & Safe JSON Helpers
    def test_models_serialization_and_helpers(self):
        self.assertEqual(_safe_json_loads('not valid json', ['fallback']), ['fallback'])
        self.assertEqual(_safe_json_loads('["a", "b"]', []), ['a', 'b'])

        with self.app.app_context():
            admin = Admin(username='helper_admin', email='helper@skillzen.com')
            admin.set_password('Secret123!')
            self.assertTrue(admin.check_password('Secret123!'))
            self.assertFalse(admin.check_password('WrongPass'))
            self.assertEqual(admin.username, 'helper_admin')

            student = StudentProfileExtended(user_id='model_test_student', full_name='Model Student', cgpa=8.5)
            student.set_password('Student123!')
            self.assertTrue(student.check_password('Student123!'))
            student.set_technical_skills(['Python', 'Flask'])
            student.set_non_technical_skills(['Communication'])
            student.set_programming_languages(['Python'])
            student.set_projects([{'title': 'SkillZen'}])
            student.set_certifications([{'name': 'AWS'}])
            student.set_achievements(['Hackathon Winner'])
            student.set_preferred_locations(['Bengaluru'])
            score = student.calculate_completeness()
            self.assertGreater(score, 0)
            s_dict = student.to_dict()
            self.assertEqual(s_dict['projects'], [{'title': 'SkillZen'}])
            self.assertEqual(s_dict['preferred_locations'], ['Bengaluru'])

            lp = LearningPath.query.first()
            self.assertIsInstance(lp.get_learning_steps(), list)
            self.assertIsInstance(lp.get_resources(), dict)
            lp_prog = LearningProgress(student_id='student_demo_1', learning_path_id=lp.id)
            lp_prog.set_completed_steps([0, 1])
            self.assertEqual(lp_prog.get_completed_steps(), [0, 1])

            pa = PlatformAnalytics.query.first()
            self.assertIsNotNone(pa.date)
            st = SkillTrend.query.first()
            self.assertIsNotNone(st.skill_name)

    # 3. AnalyticsEngine Methods
    def test_analytics_engine_all_methods(self):
        engine = AnalyticsEngine()
        self.assertEqual(engine._calc_delta(10, 5), 100.0)
        self.assertEqual(engine._calc_delta(5, 0), 0.0)
        self.assertEqual(engine._calc_delta(0, 0), 0.0)
        self.assertEqual(engine._calc_delta(5, 10), -50.0)

        with self.app.app_context():
            stats = engine.get_platform_stats()
            self.assertEqual(stats['total_companies'], 15)
            self.assertGreaterEqual(stats['total_students'], 3)

            top = engine.get_top_skills(limit=5)
            self.assertLessEqual(len(top), 5)
            self.assertTrue(all('name' in item and 'demand_count' in item for item in top))

            trending = engine.get_trending_skills(limit=8)
            self.assertLessEqual(len(trending), 8)
            self.assertTrue(all('growth_rate' in item for item in trending))

            gaps = engine.get_skill_gap_market_data(limit=5)
            self.assertLessEqual(len(gaps), 5)
            self.assertTrue(all('gap' in item for item in gaps))

            student_stats = engine.get_student_analytics('student_demo_1')
            self.assertIsNotNone(student_stats)
            self.assertIn('status_breakdown', student_stats)
            self.assertIn('avg_match_score', student_stats)
            self.assertIsNone(engine.get_student_analytics('nonexistent_student_id'))

            company = Company.query.first()
            comp_stats = engine.get_company_analytics(company.id)
            self.assertIsNotNone(comp_stats)
            self.assertIn('acceptance_rate', comp_stats)
            self.assertIn('avg_match_score', comp_stats)
            self.assertIsNone(engine.get_company_analytics(999999))

            timeline = engine.get_timeline_data(days=7)
            self.assertGreaterEqual(len(timeline), 1)
            self.assertTrue(engine.record_daily_snapshot())
            self.assertTrue(engine.update_skill_trends())

    # 4. Page Routes, Auth Routes, Profiles & Uploads
    def test_pages_unified_login_profiles_and_uploads(self):
        # Verify every page route
        for path in ('/', '/login', '/student', '/profile', '/dashboard',
                     '/student-dashboard', '/applications', '/skill-trends', '/learning-paths'):
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, 200, f'Expected 200 for {path}')

        # Unauthenticated /admin redirects to /login
        admin_unauth = self.client.get('/admin', follow_redirects=False)
        self.assertEqual(admin_unauth.status_code, 302)

        # Unified login -> Admin
        resp = self.client.post('/auth/unified-login', json={
            'identifier': self.admin_email,
            'password': self.admin_password,
        })
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json()['redirect'], '/admin')
        self.assertEqual(self.client.get('/admin').status_code, 200)

        # Logout admin
        self.assertEqual(self.client.post('/auth/logout').status_code, 200)
        self.assertFalse(self.client.get('/auth/check').get_json()['authenticated'])

        # Verify demo login is disabled and removed credential cannot sign in
        self.assertEqual(self.client.post('/auth/student/demo').status_code, 403)
        self.assertEqual(self.client.post('/auth/unified-login', json={
            'identifier': 'rahul.sharma@vtu.ac.in',
            'password': os.getenv('DEMO_STUDENT_PASSWORD', 'demo123'),
        }).status_code, 401)

        # Register real student account and verify unified + USN login
        reg_resp = self.client.post('/auth/student/register', json={
            'full_name': 'E2E Registered Student',
            'email': 'e2e.student@vtu.ac.in',
            'usn': '1VT23CS088',
            'password': 'StudentPass123!',
            'cgpa': 8.5,
            'sgpa': 8.7,
        })
        self.assertEqual(reg_resp.status_code, 201)
        self.client.post('/auth/student/logout')

        resp = self.client.post('/auth/unified-login', json={
            'identifier': 'e2e.student@vtu.ac.in',
            'password': 'StudentPass123!',
        })
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json()['redirect'], '/student-dashboard')
        self.client.post('/auth/student/logout')

        # Student login by USN
        resp = self.client.post('/auth/student/login', json={
            'identifier': '1VT23CS088',
            'password': 'StudentPass123!',
        })
        self.assertEqual(resp.status_code, 200)
        self.client.post('/auth/student/logout')

        # Create profile via /profile/create
        create_resp = self.client.post('/profile/create', json={
            'full_name': 'E2E Created Student',
            'email': 'e2e.profile@vtu.ac.in',
            'usn': '1VT23CS099',
            'cgpa': 8.4,
            'sgpa': 8.6,
            'branch': 'CSE',
            'semester': 6,
            'technical_skills': ['Python', 'Flask'],
            'programming_languages': ['Python'],
            'non_technical_skills': ['Communication'],
        })
        self.assertEqual(create_resp.status_code, 201)
        user_id = create_resp.get_json()['user_id']

        # GET /profile/<user_id> and /analytics/student/<user_id> as owner
        prof_resp = self.client.get(f'/profile/{user_id}')
        self.assertEqual(prof_resp.status_code, 200)
        self.assertEqual(self.client.get(f'/analytics/student/{user_id}').status_code, 200)
        self.assertEqual(self.client.get(f'/api/applications/student/{user_id}').status_code, 200)

        # Reject invalid URL in PUT /profile/<user_id>
        bad_url = self.client.put(f'/profile/{user_id}', json={'github_url': 'ftp://bad-url'})
        self.assertEqual(bad_url.status_code, 400)

        # Upload avatar PNG and serve via /uploads/...
        png_bytes = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde'
        av_resp = self.client.post(
            f'/profile/{user_id}/avatar',
            data={'avatar': (io.BytesIO(png_bytes), 'avatar.png')},
            content_type='multipart/form-data',
        )
        self.assertEqual(av_resp.status_code, 200)
        avatar_url = av_resp.get_json()['avatar_url']
        self.assertTrue(avatar_url.startswith('/uploads/avatars/'))
        served_av = self.client.get(avatar_url)
        self.assertEqual(served_av.status_code, 200)
        served_av.close()

        # Upload invalid avatar extension
        bad_av = self.client.post(
            f'/profile/{user_id}/avatar',
            data={'avatar': (io.BytesIO(b'notpng'), 'bad.exe')},
            content_type='multipart/form-data',
        )
        self.assertEqual(bad_av.status_code, 400)

        # Upload resume PDF (with skill text embedded so resume scanner can extract skills) and serve via /uploads/...
        pdf_bytes = b'%PDF-1.4\nPython React Docker Kubernetes PostgreSQL\n%%EOF'
        res_resp = self.client.post(
            f'/profile/{user_id}/resume',
            data={'resume': (io.BytesIO(pdf_bytes), 'resume.pdf')},
            content_type='multipart/form-data',
        )
        self.assertEqual(res_resp.status_code, 200)
        res_data = res_resp.get_json()
        self.assertTrue(res_data['resume_url'].startswith('/uploads/resumes/'))
        served_res = self.client.get(res_data['resume_url'])
        self.assertEqual(served_res.status_code, 200)
        served_res.close()

    # 5. Admin Company CRUD, CSV Import, Skill Trends Update, Learning Paths, Views
    def test_admin_crud_csv_import_and_public_api_operations(self):
        self._login_admin()

        # GET /admin/companies
        list_resp = self.client.get('/admin/companies')
        self.assertEqual(list_resp.status_code, 200)
        initial_count = len(list_resp.get_json()['companies'])

        # POST /admin/companies (invalid URL first, then valid)
        bad_comp = self.client.post('/admin/companies', json={
            'name': 'Bad Corp',
            'website': 'javascript:alert(1)',
        })
        self.assertEqual(bad_comp.status_code, 400)

        add_resp = self.client.post('/admin/companies', json={
            'name': 'TestCorp AI',
            'location': 'Bengaluru',
            'website': 'https://testcorp.example.com',
            'min_cgpa': 7.0,
            'min_sgpa': 7.0,
            'duration': '6 months',
            'stipend_range': '30,000/month',
            'technical_skills': ['Python', 'Machine Learning'],
            'programming_languages': ['Python'],
            'non_technical_skills': ['Communication'],
        })
        self.assertEqual(add_resp.status_code, 201)
        comp_id = add_resp.get_json()['company_id']

        # PUT /admin/companies/<id>
        upd_resp = self.client.put(f'/admin/companies/{comp_id}', json={
            'stipend_range': '35,000/month',
            'technical_skills': ['Python', 'Machine Learning', 'Docker'],
        })
        self.assertEqual(upd_resp.status_code, 200)
        self.assertEqual(upd_resp.get_json()['company']['stipend_range'], '35,000/month')

        # POST /admin/companies/import-csv + GET /admin/companies/csv-template + upsert + domain inference
        tpl_resp = self.client.get('/admin/companies/csv-template')
        self.assertEqual(tpl_resp.status_code, 200)
        self.assertIn('Internyet URL', tpl_resp.get_data(as_text=True))

        csv_content = (
            'Name,Domain,Location,Min CGPA,Min SGPA,Duration,Stipend,Technical Skills,Programming Languages,Non-Technical Skills,Internyet URL\n'
            'CSV Imported Labs,Software,Mysuru,6.5,6.5,4 months,"20,000/month","Python, SQL","Python","Teamwork",https://vtu.internyet.in/companies/csv-labs\n'
            'VTU VLSI Core Tech,Embedded & VLSI,Bengaluru,6.5,6.5,6 months,"22,000/month",,,,https://vtu.internyet.in/companies/vtu-vlsi\n'
        )
        csv_resp = self.client.post(
            '/admin/companies/import-csv',
            data={'file': (io.BytesIO(csv_content.encode('utf-8')), 'companies.csv')},
            content_type='multipart/form-data',
        )
        self.assertEqual(csv_resp.status_code, 201)
        csv_json = csv_resp.get_json()
        self.assertEqual(csv_json['imported'], 2)
        self.assertGreater(csv_json['vocab_size'], 1500)

        # Re-importing same company updates cleanly (upsert) instead of duplicating
        csv_upsert = self.client.post(
            '/admin/companies/import-csv',
            data={'file': (io.BytesIO(csv_content.encode('utf-8')), 'companies.csv')},
            content_type='multipart/form-data',
        )
        self.assertEqual(csv_upsert.status_code, 201)
        self.assertEqual(csv_upsert.get_json()['imported'], 0)
        self.assertEqual(csv_upsert.get_json()['updated'], 2)

        # Paginated /admin/companies and search
        paged_admin = self.client.get('/admin/companies?page=1&per_page=5&search=VLSI').get_json()
        self.assertGreaterEqual(paged_admin['pagination']['total_items'], 2)
        vtu_vlsi = next(c for c in paged_admin['companies'] if c['name'] == 'VTU VLSI Core Tech')
        self.assertEqual(vtu_vlsi['internyet_url'], 'https://vtu.internyet.in/companies/vtu-vlsi')
        self.assertEqual(vtu_vlsi['apply_url'], 'https://vtu.internyet.in/companies/vtu-vlsi')

        # POST /api/skill-trends/update (admin)
        self.assertEqual(self.client.post('/api/skill-trends/update').status_code, 200)

        # DELETE /admin/companies/<id>
        del_resp = self.client.delete(f'/admin/companies/{comp_id}')
        self.assertEqual(del_resp.status_code, 200)
        after_count = len(self.client.get('/admin/companies').get_json()['companies'])
        self.assertEqual(after_count, initial_count + 2)  # +2 from CSV import

        # Paginated + domain-filtered /student/recommend
        rec_paged = self.client.post('/student/recommend', json={
            'cgpa': 8.0,
            'technical_skills': ['VLSI Design', 'Embedded Systems'],
            'programming_languages': ['Verilog', 'Embedded C'],
            'filters': {'domain': 'Core Engineering, IoT & Hardware'},
            'page': 1,
            'per_page': 2,
        }).get_json()
        self.assertEqual(len(rec_paged['recommendations']), 2)
        self.assertGreaterEqual(rec_paged['pagination']['total_items'], 2)
        self.assertTrue(rec_paged['recommendations'][0]['company']['apply_url'].startswith('https://vtu.internyet.in'))

        # VTU domain skills & infer_skills_from_domain sanity check
        self.assertEqual(len(TECHNICAL_SKILL_CATEGORIES), 5)
        inf_tech, inf_langs, _ = infer_skills_from_domain('Embedded & VLSI')
        self.assertIn('VLSI Design', inf_tech)
        self.assertIn('Verilog', inf_langs)

        # Public view tracking /api/companies/<id>/view
        with self.app.app_context():
            first_comp = Company.query.first()
            cid = first_comp.id
            before_views = first_comp.view_count or 0
        view_resp = self.client.post(f'/api/companies/{cid}/view')
        self.assertEqual(view_resp.status_code, 200)
        self.assertEqual(view_resp.get_json()['view_count'], before_views + 1)

        # Public learning path lookup by skill & alias + 404
        lp_py = self.client.get('/api/learning-paths/python')
        self.assertEqual(lp_py.status_code, 200)
        lp_alias = self.client.get('/api/learning-paths/genai')
        self.assertIn(lp_alias.status_code, (200, 404))
        lp_missing = self.client.get('/api/learning-paths/unknown_xyz_skill_999')
        self.assertEqual(lp_missing.status_code, 404)

        # Health & Stats
        health = self.client.get('/api/health').get_json()
        self.assertEqual(health['status'], 'healthy')
        self.assertEqual(health['database'], 'sqlite')
        self.assertEqual(self.client.get('/api/stats').status_code, 200)


if __name__ == '__main__':
    unittest.main()
