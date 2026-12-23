"""
SkillZen AI v2.0 - Advanced AI Engine
Trained Domain-Ontology TF-IDF / Optional BERT Hybrid Matcher
"""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.ai_engine import (
    NON_TECHNICAL_SKILLS_CATALOG,
    PROGRAMMING_LANGUAGES_CATALOG,
    SKILL_DOMAIN_MAP,
    SKILL_SUBCATEGORY_MAP,
    SKILL_SYNONYMS,
    TECHNICAL_SKILL_CATEGORIES,
    SkillZenAI,
    filter_companies,
    format_skill_display,
    get_domain_tags,
    normalize_skill,
    parse_stipend_min,
    serialize_company_summary,
)

try:
    from sentence_transformers import SentenceTransformer
    BERT_AVAILABLE = True
except ImportError:
    BERT_AVAILABLE = False


class AdvancedAI:
    """Advanced AI Engine trained across the multi-domain skill ontology & company corpus."""

    def __init__(self, use_bert=False):
        self.use_bert = bool(use_bert and BERT_AVAILABLE)
        self._standard_engine = SkillZenAI()
        self.vectorizer = None
        self.is_trained = False
        self._company_corpus_signature = None

        if self.use_bert:
            try:
                self.bert_model = SentenceTransformer('all-MiniLM-L6-v2')
            except Exception:
                self.use_bert = False

        # Train TF-IDF vocabulary on the full multi-domain skill ontology at startup
        self.train_ontology()

    @staticmethod
    def normalize_skill(skill):
        return normalize_skill(skill)

    @staticmethod
    def _build_skill_document(skills_list, include_domain_tags=True):
        """Build an enriched normalized document preserving +, #, ., - tokens and domain tags."""
        normalized = [normalize_skill(s) for s in (skills_list or []) if s]
        seen = set()
        tokens = []
        for item in normalized:
            if item not in seen:
                seen.add(item)
                tokens.append(item)
                if include_domain_tags:
                    domain_tags = get_domain_tags(item)
                    if domain_tags:
                        tokens.append(domain_tags)
        return ' '.join(tokens)

    @staticmethod
    def _create_vectorizer():
        return TfidfVectorizer(
            ngram_range=(1, 2),
            token_pattern=r'(?u)[\w+#.-]+',
            lowercase=True,
            sublinear_tf=True,
        )

    @staticmethod
    def _calibrate_cosine(raw_sim):
        """Map raw TF-IDF cosine similarity (0-1) onto a calibrated 0-100 scale."""
        clamped = max(0.0, min(1.0, float(raw_sim)))
        if clamped <= 0.0:
            return 0.0
        # Sub-linear calibration preserves strict ordering while reflecting multi-token overlap intuitively
        return float(round(min(100.0, (clamped ** 0.58) * 100.0), 2))

    @classmethod
    def _build_company_document(cls, company):
        """Build a skill-focused company document without diluting TF-IDF weights in prose."""
        skills = (
            company.get_technical_skills()
            + company.get_programming_languages()
            + company.get_non_technical_skills()
        )
        skill_doc = cls._build_skill_document(skills, include_domain_tags=True)
        # Keep key description terms light (once) while repeating canonical skills (twice)
        desc = (company.description or '').lower()
        return f"{skill_doc} {skill_doc} {desc}".strip()

    def train_ontology(self, extra_companies=None):
        """Train the TF-IDF vectorizer across all domain clusters, synonym families, and companies."""
        corpus = []

        # Domain & subcategory training documents
        for domain_name, subcats in TECHNICAL_SKILL_CATEGORIES.items():
            for subcat_name, skills in subcats.items():
                corpus.append(self._build_skill_document(skills, include_domain_tags=True))
                corpus.append(f'{domain_name.lower()} {subcat_name.lower()} ' + ' '.join(s.lower() for s in skills))

        # Synonym-family documents
        for canonical, aliases in SKILL_SYNONYMS.items():
            corpus.append(' '.join([canonical] + aliases + [get_domain_tags(canonical)]))

        # Programming & soft skill documents
        corpus.append(self._build_skill_document(PROGRAMMING_LANGUAGES_CATALOG, include_domain_tags=False))
        corpus.append(self._build_skill_document(NON_TECHNICAL_SKILLS_CATALOG, include_domain_tags=False))

        # Company corpus documents if provided
        companies_list = list(extra_companies or [])
        for company in companies_list:
            doc = self._build_company_document(company)
            if doc:
                corpus.append(doc)

        vectorizer = self._create_vectorizer()
        vectorizer.fit(corpus)
        self.vectorizer = vectorizer
        self.is_trained = True
        self._company_corpus_signature = tuple(
            sorted((getattr(c, 'id', None), getattr(c, 'name', '')) for c in companies_list)
        )
        return len(vectorizer.vocabulary_)

    def calculate_semantic_similarity(self, student_skills, company_skills):
        """Calculate pairwise semantic similarity (0-100) using the trained model."""
        student_doc = self._build_skill_document(student_skills)
        company_doc = self._build_skill_document(company_skills)
        if not student_doc or not company_doc:
            return 0.0

        try:
            if self.use_bert:
                embeddings = self.bert_model.encode([student_doc, company_doc])
                sim = cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]
                return float(round(max(0.0, min(100.0, float(sim) * 100.0)), 2))
            if not self.is_trained or self.vectorizer is None:
                self.train_ontology()
            matrix = self.vectorizer.transform([student_doc, company_doc])
            if matrix.nnz == 0:
                fallback = self._create_vectorizer()
                matrix = fallback.fit_transform([student_doc, company_doc])
            sim = cosine_similarity(matrix[0:1], matrix[1:2])[0][0]
            return self._calibrate_cosine(sim)
        except Exception:
            return 0.0

    def _batch_semantic_similarities(self, all_student_skills, companies):
        """Compute semantic similarities across all companies using the trained TF-IDF/BERT space."""
        if not companies:
            return []

        student_doc = self._build_skill_document(all_student_skills)
        if not student_doc:
            return [0.0] * len(companies)

        company_docs = [self._build_company_document(company) for company in companies]
        if all(not doc for doc in company_docs):
            return [0.0] * len(companies)

        try:
            docs = [student_doc] + company_docs
            if self.use_bert:
                embeddings = self.bert_model.encode(docs)
                sims = cosine_similarity([embeddings[0]], embeddings[1:])[0]
                return [float(round(max(0.0, min(100.0, float(s) * 100.0)), 2)) for s in sims]

            sig = tuple(sorted((getattr(c, 'id', None), getattr(c, 'name', '')) for c in companies))
            if not self.is_trained or self.vectorizer is None or self._company_corpus_signature != sig:
                self.train_ontology(extra_companies=companies)

            matrix = self.vectorizer.transform(docs)
            if matrix[0:1].nnz == 0:
                fallback = self._create_vectorizer()
                matrix = fallback.fit_transform(docs)
            sims = cosine_similarity(matrix[0:1], matrix[1:])[0]
            return [self._calibrate_cosine(s) for s in sims]
        except Exception:
            return [0.0] * len(companies)

    @staticmethod
    def _domain_partial_tech_score(student_tech, req_tech_keys, base_tech_score):
        """Credit related skills in the same VTU subcategory/domain for smooth hybrid scoring."""
        if not req_tech_keys or base_tech_score >= 100.0:
            return base_tech_score
        student_subcats = {SKILL_SUBCATEGORY_MAP[k] for k in student_tech if k in SKILL_SUBCATEGORY_MAP}
        student_domains = {SKILL_DOMAIN_MAP[k] for k in student_tech if k in SKILL_DOMAIN_MAP}

        earned = 0.0
        for req in req_tech_keys:
            if req in student_tech:
                earned += 1.0
            elif req in SKILL_SUBCATEGORY_MAP and SKILL_SUBCATEGORY_MAP[req] in student_subcats:
                earned += 0.40
            elif req in SKILL_DOMAIN_MAP and SKILL_DOMAIN_MAP[req] in student_domains:
                earned += 0.22
        return min(100.0, round((earned / len(req_tech_keys)) * 100.0, 2))

    def recommend_with_advanced_ai(
        self, student_data, companies, filters=None, learning_path_skills=None
    ):
        filters = filters or {}
        learning_path_skills = learning_path_skills or set()

        candidate_companies = filter_companies(companies, filters)
        if not candidate_companies:
            return []

        all_student_skills = (
            list(student_data.get('technical_skills', []))
            + list(student_data.get('programming_languages', []))
            + list(student_data.get('non_technical_skills', []))
        )
        semantic_scores = self._batch_semantic_similarities(
            all_student_skills, candidate_companies
        )

        student_tech_norm = {normalize_skill(s) for s in student_data.get('technical_skills', []) if s}
        student_soft_count = len([s for s in student_data.get('non_technical_skills', []) if s])

        recommendations = []
        for company, semantic_score in zip(candidate_companies, semantic_scores):
            eligibility = self._standard_engine._check_eligibility_detail(student_data, company)
            if filters.get('eligible_only') and not eligibility['eligible']:
                continue

            traditional_scores = self._calculate_detailed_scores(student_data, company)
            req_tech_keys = [normalize_skill(s) for s in company.get_technical_skills() if s]
            eff_tech = self._domain_partial_tech_score(
                student_tech_norm, req_tech_keys, traditional_scores['technical_score']
            )
            eff_lang = traditional_scores['language_score']
            # Neutral baseline for soft skills so skipping soft-skill checkboxes doesn't unfairly penalize technical matches
            if student_soft_count == 0:
                eff_soft = 75.0
            else:
                eff_soft = max(traditional_scores['soft_skills_score'], min(100.0, 55.0 + traditional_scores['soft_skills_score'] * 0.45))
            cgpa_score = traditional_scores['cgpa_score']

            calibrated_trad = (
                cgpa_score * 0.25
                + eff_tech * 0.45
                + eff_lang * 0.20
                + eff_soft * 0.10
            )

            if self.use_bert:
                hybrid_score = (semantic_score * 0.55) + (calibrated_trad * 0.45)
            else:
                hybrid_score = (semantic_score * 0.35) + (calibrated_trad * 0.65)

            if not eligibility['eligible']:
                hybrid_score *= 0.80

            hybrid_score = float(round(max(0.0, min(99.5, hybrid_score)), 2))

            gap_analysis = self._generate_advanced_gap_analysis(
                student_data,
                company,
                hybrid_score,
                traditional_scores,
                learning_path_skills,
            )

            recommendations.append({
                'company': serialize_company_summary(company),
                'eligible': bool(eligibility['eligible']),
                'eligibility': eligibility,
                'scores': {
                    'total_score': hybrid_score,
                    'semantic_similarity': float(round(semantic_score, 2)),
                    'traditional_score': float(round(traditional_scores['total_score'], 2)),
                    'cgpa_score': float(round(cgpa_score, 2)),
                    'technical_score': float(round(eff_tech, 2)),
                    'technical_skills_score': float(round(eff_tech, 2)),
                    'language_score': float(round(eff_lang, 2)),
                    'programming_languages_score': float(round(eff_lang, 2)),
                    'soft_skills_score': float(round(eff_soft, 2)),
                    'non_technical_skills_score': float(round(eff_soft, 2)),
                    'tech_skills_matched': traditional_scores['tech_matched'],
                    'tech_skills_missing': traditional_scores['tech_missing'],
                    'lang_matched': traditional_scores['lang_matched'],
                    'lang_missing': traditional_scores['lang_missing'],
                    'non_tech_matched': traditional_scores['soft_matched'],
                    'non_tech_missing': traditional_scores['soft_missing'],
                },
                'gap_analysis': gap_analysis,
                'ai_engine': 'BERT' if self.use_bert else 'TF-IDF',
            })

        sort_by = filters.get('sort_by', 'match')
        eligible_first = filters.get('eligible_first', True)
        SkillZenAI._sort_recommendations(
            recommendations, sort_by=sort_by, eligible_first=eligible_first
        )
        return recommendations

    def _calculate_detailed_scores(self, student_data, company):
        detailed = self._standard_engine._calculate_match_scores(student_data, company)
        return {
            'total_score': detailed['total_score'],
            'cgpa_score': detailed['cgpa_score'],
            'technical_score': detailed['technical_score'],
            'language_score': detailed['language_score'],
            'soft_skills_score': detailed['soft_skills_score'],
            'tech_matched': detailed['tech_skills_matched'],
            'tech_missing': detailed['tech_skills_missing'],
            'lang_matched': detailed['lang_matched'],
            'lang_missing': detailed['lang_missing'],
            'soft_matched': detailed['non_tech_matched'],
            'soft_missing': detailed['non_tech_missing'],
        }

    def _generate_advanced_gap_analysis(
        self, student_data, company, final_score, detailed_scores, learning_path_skills=None
    ):
        learning_path_skills = learning_path_skills or set()
        priority_actions = []

        cgpa = float(student_data.get('cgpa', 0))
        if cgpa < float(company.min_cgpa or 0):
            gap = float(company.min_cgpa) - cgpa
            priority_actions.append({
                'priority': 'CRITICAL',
                'action': f'Improve CGPA by {gap:.1f} points to {company.min_cgpa}',
                'impact': 'Required for eligibility',
                'category': 'academic',
                'estimated_time': 'Next semester',
                'difficulty': 'high',
                'skill': None,
                'has_learning_path': False,
            })

        critical_tech_keys = {
            normalize_skill(x)
            for x in [
                'Python', 'Java', 'JavaScript', 'C++', 'SQL', 'AWS', 'React',
                'Machine Learning', 'Generative AI', 'Cybersecurity', 'Cloud Computing',
                'UI/UX Design', 'CAD/Design Tools', 'Financial Modeling',
                'Embedded Systems', 'IoT', 'VLSI Design', 'EV Technology', 'AutoCAD',
            ]
        }
        missing_critical = [
            s for s in detailed_scores['tech_missing']
            if normalize_skill(s) in critical_tech_keys
        ]
        missing_critical_set = {normalize_skill(s) for s in missing_critical}

        for skill in missing_critical[:3]:
            display = format_skill_display(normalize_skill(skill))
            priority_actions.append({
                'priority': 'HIGH',
                'action': f'Learn {display}',
                'impact': '+15-20% match score',
                'category': 'technical',
                'estimated_time': '2-4 weeks',
                'difficulty': 'medium',
                'skill': display,
                'has_learning_path': normalize_skill(skill) in learning_path_skills,
            })

        for lang in detailed_scores['lang_missing'][:2]:
            display = format_skill_display(normalize_skill(lang))
            priority_actions.append({
                'priority': 'MEDIUM',
                'action': f'Learn {display}',
                'impact': '+10-15% match score',
                'category': 'programming',
                'estimated_time': '3-6 weeks',
                'difficulty': 'medium',
                'skill': display,
                'has_learning_path': normalize_skill(lang) in learning_path_skills,
            })

        for skill in detailed_scores['tech_missing'][:3]:
            if normalize_skill(skill) not in missing_critical_set:
                display = format_skill_display(normalize_skill(skill))
                priority_actions.append({
                    'priority': 'MEDIUM',
                    'action': f'Learn {display}',
                    'impact': '+8-12% match score',
                    'category': 'technical',
                    'estimated_time': '1-3 weeks',
                    'difficulty': 'low-medium',
                    'skill': display,
                    'has_learning_path': normalize_skill(skill) in learning_path_skills,
                })

        for skill in detailed_scores['soft_missing'][:2]:
            display = format_skill_display(normalize_skill(skill))
            priority_actions.append({
                'priority': 'LOW',
                'action': f'Develop {display}',
                'impact': '+5% match score',
                'category': 'soft_skills',
                'estimated_time': '2-4 weeks',
                'difficulty': 'low',
                'skill': display,
                'has_learning_path': False,
            })

        return {
            'overall_match': float(round(final_score, 2)),
            'priority_actions': priority_actions[:8],
            'total_gaps': (
                len(detailed_scores['tech_missing'])
                + len(detailed_scores['lang_missing'])
                + len(detailed_scores['soft_missing'])
            ),
            'strengths': {
                'matched_skills': (
                    len(detailed_scores['tech_matched'])
                    + len(detailed_scores['lang_matched'])
                ),
                'cgpa_meets_requirement': cgpa >= float(company.min_cgpa or 0),
            },
            'recommendation': self._get_recommendation_text(final_score),
            'estimated_improvement_time': self._estimate_improvement_time(priority_actions),
        }

    def _get_recommendation_text(self, score):
        if score >= 90:
            return "Excellent match! Apply immediately - you're a strong fit."
        elif score >= 80:
            return "Great match! Strong candidate with high chances."
        elif score >= 70:
            return "Good match! Solid profile, consider applying."
        elif score >= 60:
            return "Fair match. Improve 2-3 key skills before applying."
        elif score >= 50:
            return "Below average match. Significant skill gap - focus on learning."
        else:
            return "Low match. Build foundational skills first."

    def _estimate_improvement_time(self, actions):
        if not actions:
            return "No improvements needed"
        high_priority = len([a for a in actions if a['priority'] in ('CRITICAL', 'HIGH')])
        if high_priority >= 3:
            return "2-3 months of focused learning"
        elif high_priority >= 1:
            return "1-2 months of learning"
        else:
            return "2-4 weeks of practice"
