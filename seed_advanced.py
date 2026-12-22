"""
SkillZen AI v2.0 - Advanced Seed Data
Non-destructive, idempotent seeder for skill trends, learning paths,
platform analytics, demo students, and demo applications.
"""

from datetime import timedelta
import random

from app import create_app, db
from app.analytics import AnalyticsEngine
from app.models import (
    Application,
    Company,
    LearningPath,
    PlatformAnalytics,
    SkillTrend,
    StudentProfileExtended,
    utc_now,
)

SKILL_TRENDS_DATA = [
    {
        'skill_name': 'Python',
        'category': 'programming',
        'demand_count': 45,
        'student_count': 320,
        'growth_rate': 65.5,
        'trend_status': 'hot',
        'avg_salary_boost': 25000,
        'difficulty_level': 'medium',
        'description': 'General-purpose programming language widely used in AI, backend engineering, and data science.',
        'icon': 'fab fa-python',
        'color': '#3776ab',
    },
    {
        'skill_name': 'Machine Learning',
        'category': 'technical',
        'demand_count': 38,
        'student_count': 210,
        'growth_rate': 82.3,
        'trend_status': 'hot',
        'avg_salary_boost': 40000,
        'difficulty_level': 'hard',
        'description': 'Predictive modeling, supervised/unsupervised learning, and neural pipelines.',
        'icon': 'fas fa-brain',
        'color': '#ff6f00',
    },
    {
        'skill_name': 'React',
        'category': 'technical',
        'demand_count': 42,
        'student_count': 285,
        'growth_rate': 58.2,
        'trend_status': 'hot',
        'avg_salary_boost': 22000,
        'difficulty_level': 'medium',
        'description': 'Component-driven JavaScript library for modern web applications.',
        'icon': 'fab fa-react',
        'color': '#61dafb',
    },
    {
        'skill_name': 'AWS',
        'category': 'technical',
        'demand_count': 35,
        'student_count': 195,
        'growth_rate': 72.1,
        'trend_status': 'hot',
        'avg_salary_boost': 35000,
        'difficulty_level': 'hard',
        'description': 'Amazon Web Services — cloud infrastructure, serverless, and storage.',
        'icon': 'fab fa-aws',
        'color': '#ff9900',
    },
    {
        'skill_name': 'Kubernetes',
        'category': 'technical',
        'demand_count': 28,
        'student_count': 145,
        'growth_rate': 95.7,
        'trend_status': 'emerging',
        'avg_salary_boost': 38000,
        'difficulty_level': 'hard',
        'description': 'Production container orchestration and automated scaling.',
        'icon': 'fas fa-dharmachakra',
        'color': '#326ce5',
    },
    {
        'skill_name': 'Rust',
        'category': 'programming',
        'demand_count': 18,
        'student_count': 85,
        'growth_rate': 125.4,
        'trend_status': 'emerging',
        'avg_salary_boost': 45000,
        'difficulty_level': 'hard',
        'description': 'Memory-safe systems programming language with high runtime performance.',
        'icon': 'fas fa-cog',
        'color': '#ce422b',
    },
    {
        'skill_name': 'Flutter',
        'category': 'technical',
        'demand_count': 25,
        'student_count': 165,
        'growth_rate': 88.3,
        'trend_status': 'emerging',
        'avg_salary_boost': 28000,
        'difficulty_level': 'medium',
        'description': 'Cross-platform mobile and desktop UI toolkit by Google.',
        'icon': 'fas fa-mobile-alt',
        'color': '#02569b',
    },
    {
        'skill_name': 'Java',
        'category': 'programming',
        'demand_count': 50,
        'student_count': 420,
        'growth_rate': 12.5,
        'trend_status': 'stable',
        'avg_salary_boost': 20000,
        'difficulty_level': 'medium',
        'description': 'Enterprise object-oriented language powering backend services and Android.',
        'icon': 'fab fa-java',
        'color': '#007396',
    },
    {
        'skill_name': 'SQL',
        'category': 'technical',
        'demand_count': 48,
        'student_count': 390,
        'growth_rate': 8.2,
        'trend_status': 'stable',
        'avg_salary_boost': 18000,
        'difficulty_level': 'easy',
        'description': 'Relational database querying, indexing, and data modeling.',
        'icon': 'fas fa-database',
        'color': '#00758f',
    },
    {
        'skill_name': 'Spring Boot',
        'category': 'technical',
        'demand_count': 34,
        'student_count': 160,
        'growth_rate': 41.0,
        'trend_status': 'hot',
        'avg_salary_boost': 26000,
        'difficulty_level': 'medium',
        'description': 'Production-ready Java backend framework for REST APIs and microservices.',
        'icon': 'fas fa-leaf',
        'color': '#6db33f',
    },
    {
        'skill_name': 'Git',
        'category': 'technical',
        'demand_count': 52,
        'student_count': 445,
        'growth_rate': 5.3,
        'trend_status': 'stable',
        'avg_salary_boost': 5000,
        'difficulty_level': 'easy',
        'description': 'Distributed version control for collaborative software development.',
        'icon': 'fab fa-git-alt',
        'color': '#f05032',
    },
    {
        'skill_name': 'Docker',
        'category': 'technical',
        'demand_count': 32,
        'student_count': 178,
        'growth_rate': 68.9,
        'trend_status': 'hot',
        'avg_salary_boost': 30000,
        'difficulty_level': 'medium',
        'description': 'Container packaging for reproducible development and cloud deployment.',
        'icon': 'fab fa-docker',
        'color': '#2496ed',
    },
    {
        'skill_name': 'Node.js',
        'category': 'technical',
        'demand_count': 40,
        'student_count': 265,
        'growth_rate': 45.2,
        'trend_status': 'hot',
        'avg_salary_boost': 24000,
        'difficulty_level': 'medium',
        'description': 'Event-driven JavaScript runtime for scalable APIs and real-time apps.',
        'icon': 'fab fa-node-js',
        'color': '#339933',
    },
    {
        'skill_name': 'TypeScript',
        'category': 'programming',
        'demand_count': 30,
        'student_count': 195,
        'growth_rate': 78.6,
        'trend_status': 'emerging',
        'avg_salary_boost': 26000,
        'difficulty_level': 'medium',
        'description': 'Statically typed JavaScript for maintainable large-scale frontend/backend apps.',
        'icon': 'fas fa-code',
        'color': '#3178c6',
    },
    {
        'skill_name': 'MongoDB',
        'category': 'technical',
        'demand_count': 27,
        'student_count': 185,
        'growth_rate': 52.1,
        'trend_status': 'hot',
        'avg_salary_boost': 22000,
        'difficulty_level': 'medium',
        'description': 'Document-oriented NoSQL database for flexible JSON schemas.',
        'icon': 'fas fa-leaf',
        'color': '#47a248',
    },
    {
        'skill_name': 'GraphQL',
        'category': 'technical',
        'demand_count': 22,
        'student_count': 125,
        'growth_rate': 92.4,
        'trend_status': 'emerging',
        'avg_salary_boost': 28000,
        'difficulty_level': 'medium',
        'description': 'Strongly typed API query language enabling exact data fetching.',
        'icon': 'fas fa-project-diagram',
        'color': '#e10098',
    },
    {
        'skill_name': 'Generative AI',
        'category': 'technical',
        'demand_count': 46,
        'student_count': 140,
        'growth_rate': 142.0,
        'trend_status': 'hot',
        'avg_salary_boost': 45000,
        'difficulty_level': 'medium',
        'description': 'LLMs, RAG pipelines, prompt engineering, and workflow automation.',
        'icon': 'fas fa-wand-magic-sparkles',
        'color': '#a78bfa',
    },
    {
        'skill_name': 'Prompt Engineering',
        'category': 'technical',
        'demand_count': 33,
        'student_count': 160,
        'growth_rate': 118.5,
        'trend_status': 'hot',
        'avg_salary_boost': 28000,
        'difficulty_level': 'easy',
        'description': 'Structured prompting, evaluation, and AI workflow orchestration.',
        'icon': 'fas fa-terminal',
        'color': '#38bdf8',
    },
    {
        'skill_name': 'Cybersecurity',
        'category': 'technical',
        'demand_count': 36,
        'student_count': 115,
        'growth_rate': 89.0,
        'trend_status': 'hot',
        'avg_salary_boost': 38000,
        'difficulty_level': 'hard',
        'description': 'Threat detection, zero-trust security, encryption, and system defense.',
        'icon': 'fas fa-shield-alt',
        'color': '#ef4444',
    },
    {
        'skill_name': 'Data Engineering',
        'category': 'technical',
        'demand_count': 34,
        'student_count': 120,
        'growth_rate': 74.5,
        'trend_status': 'emerging',
        'avg_salary_boost': 34000,
        'difficulty_level': 'hard',
        'description': 'Scalable ETL pipelines, warehouse modeling, and streaming analytics.',
        'icon': 'fas fa-stream',
        'color': '#10b981',
    },
    {
        'skill_name': 'UI/UX Design',
        'category': 'technical',
        'demand_count': 31,
        'student_count': 155,
        'growth_rate': 61.0,
        'trend_status': 'hot',
        'avg_salary_boost': 24000,
        'difficulty_level': 'medium',
        'description': 'User research, wireframing, interactive prototyping, and Figma systems.',
        'icon': 'fas fa-pen-nib',
        'color': '#f472b6',
    },
    {
        'skill_name': 'Financial Modeling',
        'category': 'technical',
        'demand_count': 24,
        'student_count': 95,
        'growth_rate': 49.0,
        'trend_status': 'emerging',
        'avg_salary_boost': 26000,
        'difficulty_level': 'medium',
        'description': 'Forecasting, valuation, FinOps, and ERP spreadsheet automation.',
        'icon': 'fas fa-chart-pie',
        'color': '#fbbf24',
    },
    {
        'skill_name': 'CAD/Design Tools',
        'category': 'technical',
        'demand_count': 26,
        'student_count': 130,
        'growth_rate': 32.0,
        'trend_status': 'stable',
        'avg_salary_boost': 22000,
        'difficulty_level': 'medium',
        'description': '3D mechanical modeling, tolerance design, and industrial engineering.',
        'icon': 'fas fa-drafting-compass',
        'color': '#60a5fa',
    },
]

LEARNING_PATHS_DATA = [
    {
        'skill_name': 'Python',
        'difficulty': 'beginner',
        'estimated_time': '8-12 weeks',
        'prerequisites': [],
        'resources': {
            'courses': [
                {'name': 'CS50P: Python Programming', 'platform': 'edX', 'url': 'https://cs50.harvard.edu/python/', 'type': 'free'},
                {'name': 'Complete Python Bootcamp', 'platform': 'Udemy', 'url': 'https://www.udemy.com', 'type': 'paid'},
                {'name': 'Official Python Tutorial', 'platform': 'Python.org', 'url': 'https://docs.python.org/3/tutorial/', 'type': 'free'},
            ],
            'videos': [
                {'name': 'Python Full Course for Beginners', 'creator': 'freeCodeCamp', 'url': 'https://www.youtube.com/watch?v=rfscVS0vtbw', 'duration': '4.5 hours'},
            ],
            'books': [
                {'name': 'Python Crash Course', 'author': 'Eric Matthes'},
                {'name': 'Automate the Boring Stuff', 'author': 'Al Sweigart'},
            ],
            'practice': [
                {'name': 'HackerRank Python', 'url': 'https://www.hackerrank.com/domains/python'},
                {'name': 'LeetCode Python', 'url': 'https://leetcode.com'},
            ],
        },
        'learning_steps': [
            {'step': 1, 'title': 'Syntax & Control Flow', 'duration': '2 weeks', 'topics': ['Variables', 'Lists & Dicts', 'Loops', 'Functions']},
            {'step': 2, 'title': 'Modules & Virtual Environments', 'duration': '2 weeks', 'topics': ['pip & venv', 'Standard Library', 'Error Handling']},
            {'step': 3, 'title': 'Object-Oriented Python', 'duration': '2 weeks', 'topics': ['Classes', 'Inheritance', 'Dataclasses']},
            {'step': 4, 'title': 'APIs, Files & Testing', 'duration': '2 weeks', 'topics': ['JSON & CSV', 'Requests', 'Pytest/Unittest']},
            {'step': 5, 'title': 'Capstone Projects', 'duration': '2-4 weeks', 'topics': ['Flask API', 'CLI Automation Tool']},
        ],
        'completion_rate': 78.5,
        'avg_time_to_learn': '10 weeks',
    },
    {
        'skill_name': 'Machine Learning',
        'difficulty': 'advanced',
        'estimated_time': '16-24 weeks',
        'prerequisites': ['Python', 'Linear Algebra', 'Statistics'],
        'resources': {
            'courses': [
                {'name': 'Machine Learning Specialization', 'platform': 'Coursera', 'url': 'https://www.coursera.org', 'type': 'free'},
                {'name': 'Practical Deep Learning for Coders', 'platform': 'fast.ai', 'url': 'https://course.fast.ai', 'type': 'free'},
            ],
            'videos': [
                {'name': 'Neural Networks Series', 'creator': '3Blue1Brown', 'url': 'https://www.youtube.com/playlist?list=PLZHQObOWTQDNU6R1_67000Dx_ZCJB-3pi', 'duration': '3 hours'},
            ],
            'books': [
                {'name': 'Hands-On Machine Learning', 'author': 'Aurelien Geron'},
            ],
            'practice': [
                {'name': 'Kaggle Competitions', 'url': 'https://www.kaggle.com'},
                {'name': 'Google Colab', 'url': 'https://colab.research.google.com'},
            ],
        },
        'learning_steps': [
            {'step': 1, 'title': 'Math Foundations', 'duration': '3 weeks', 'topics': ['Linear Algebra', 'Probability', 'Gradient Descent']},
            {'step': 2, 'title': 'Data Wrangling Stack', 'duration': '3 weeks', 'topics': ['NumPy', 'Pandas', 'Feature Engineering']},
            {'step': 3, 'title': 'Classical ML with Scikit-learn', 'duration': '4 weeks', 'topics': ['Regression', 'Random Forests', 'Cross-Validation']},
            {'step': 4, 'title': 'Deep Learning & NLP', 'duration': '4 weeks', 'topics': ['PyTorch/TensorFlow', 'CNNs', 'Transformers']},
            {'step': 5, 'title': 'Deployment & Portfolio', 'duration': '3-6 weeks', 'topics': ['Model Evaluation', 'Flask/FastAPI Serving']},
        ],
        'completion_rate': 45.2,
        'avg_time_to_learn': '20 weeks',
    },
    {
        'skill_name': 'React',
        'difficulty': 'intermediate',
        'estimated_time': '8-12 weeks',
        'prerequisites': ['HTML', 'CSS', 'JavaScript'],
        'resources': {
            'courses': [
                {'name': 'React Official Learn Guide', 'platform': 'react.dev', 'url': 'https://react.dev/learn', 'type': 'free'},
                {'name': 'Full Stack Open', 'platform': 'University of Helsinki', 'url': 'https://fullstackopen.com', 'type': 'free'},
            ],
            'videos': [
                {'name': 'React Beginner Course', 'creator': 'freeCodeCamp', 'url': 'https://www.youtube.com', 'duration': '10 hours'},
            ],
            'books': [
                {'name': 'Learning React', 'author': 'Alex Banks & Eve Porcello'},
            ],
            'practice': [
                {'name': 'Frontend Mentor', 'url': 'https://www.frontendmentor.io'},
            ],
        },
        'learning_steps': [
            {'step': 1, 'title': 'Modern JavaScript ES6+', 'duration': '2 weeks', 'topics': ['Destructuring', 'Modules', 'Async/Await']},
            {'step': 2, 'title': 'Components, Props & State', 'duration': '2 weeks', 'topics': ['JSX', 'useState', 'Lifting State']},
            {'step': 3, 'title': 'Hooks & Effects', 'duration': '2 weeks', 'topics': ['useEffect', 'useMemo', 'Custom Hooks']},
            {'step': 4, 'title': 'Routing & Data Fetching', 'duration': '2 weeks', 'topics': ['React Router', 'React Query']},
            {'step': 5, 'title': 'Production Projects', 'duration': '2-4 weeks', 'topics': ['Portfolio Dashboard', 'Testing & Deployment']},
        ],
        'completion_rate': 68.7,
        'avg_time_to_learn': '10 weeks',
    },
    {
        'skill_name': 'Java',
        'difficulty': 'beginner',
        'estimated_time': '8-10 weeks',
        'prerequisites': [],
        'resources': {
            'courses': [
                {'name': 'Java Programming MOOC', 'platform': 'University of Helsinki', 'url': 'https://java-programming.mooc.fi', 'type': 'free'},
            ],
            'videos': [
                {'name': 'Java Full Course', 'creator': 'freeCodeCamp', 'url': 'https://www.youtube.com', 'duration': '9 hours'},
            ],
            'books': [
                {'name': 'Effective Java', 'author': 'Joshua Bloch'},
            ],
            'practice': [
                {'name': 'HackerRank Java', 'url': 'https://www.hackerrank.com/domains/java'},
            ],
        },
        'learning_steps': [
            {'step': 1, 'title': 'Java Fundamentals', 'duration': '2 weeks', 'topics': ['JVM/JDK', 'Primitives', 'Control Flow']},
            {'step': 2, 'title': 'OOP & Interfaces', 'duration': '2 weeks', 'topics': ['Encapsulation', 'Polymorphism', 'Abstract Classes']},
            {'step': 3, 'title': 'Collections & Generics', 'duration': '2 weeks', 'topics': ['List/Map/Set', 'Streams', 'Lambdas']},
            {'step': 4, 'title': 'JDBC, Concurrency & Maven', 'duration': '2 weeks', 'topics': ['Threads', 'Maven/Gradle', 'JUnit']},
        ],
        'completion_rate': 74.0,
        'avg_time_to_learn': '9 weeks',
    },
    {
        'skill_name': 'Spring Boot',
        'difficulty': 'intermediate',
        'estimated_time': '6-8 weeks',
        'prerequisites': ['Java', 'SQL'],
        'resources': {
            'courses': [
                {'name': 'Spring Boot Guides', 'platform': 'spring.io', 'url': 'https://spring.io/guides', 'type': 'free'},
            ],
            'videos': [
                {'name': 'Spring Boot Tutorial', 'creator': 'Amigoscode', 'url': 'https://www.youtube.com', 'duration': '4 hours'},
            ],
            'books': [
                {'name': 'Spring in Action', 'author': 'Craig Walls'},
            ],
            'practice': [
                {'name': 'Spring Initializr', 'url': 'https://start.spring.io'},
            ],
        },
        'learning_steps': [
            {'step': 1, 'title': 'Spring Core & IoC', 'duration': '1.5 weeks', 'topics': ['Dependency Injection', 'Beans', 'Configuration']},
            {'step': 2, 'title': 'REST APIs with Spring Web', 'duration': '2 weeks', 'topics': ['Controllers', 'DTOs', 'Validation']},
            {'step': 3, 'title': 'Spring Data JPA & Security', 'duration': '2 weeks', 'topics': ['Repositories', 'JWT Auth', 'Migrations']},
            {'step': 4, 'title': 'Testing & Dockerizing', 'duration': '1.5 weeks', 'topics': ['MockMvc', 'Container Build']},
        ],
        'completion_rate': 63.0,
        'avg_time_to_learn': '7 weeks',
    },
    {
        'skill_name': 'SQL',
        'difficulty': 'beginner',
        'estimated_time': '4-6 weeks',
        'prerequisites': [],
        'resources': {
            'courses': [
                {'name': 'SQLBolt Interactive Lessons', 'platform': 'SQLBolt', 'url': 'https://sqlbolt.com', 'type': 'free'},
            ],
            'videos': [
                {'name': 'SQL Database Tutorial', 'creator': 'freeCodeCamp', 'url': 'https://www.youtube.com', 'duration': '4 hours'},
            ],
            'books': [
                {'name': 'Learning SQL', 'author': 'Alan Beaulieu'},
            ],
            'practice': [
                {'name': 'LeetCode SQL 50', 'url': 'https://leetcode.com/studyplan/top-sql-50/'},
            ],
        },
        'learning_steps': [
            {'step': 1, 'title': 'SELECT, Filtering & Sorting', 'duration': '1 week', 'topics': ['WHERE', 'ORDER BY', 'LIMIT']},
            {'step': 2, 'title': 'Joins & Aggregations', 'duration': '1.5 weeks', 'topics': ['INNER/LEFT JOIN', 'GROUP BY', 'HAVING']},
            {'step': 3, 'title': 'Subqueries & Window Functions', 'duration': '1.5 weeks', 'topics': ['CTEs', 'RANK()', 'ROW_NUMBER()']},
            {'step': 4, 'title': 'Schema Design & Indexing', 'duration': '1 week', 'topics': ['Normalization', 'Indexes', 'EXPLAIN']},
        ],
        'completion_rate': 84.0,
        'avg_time_to_learn': '5 weeks',
    },
    {
        'skill_name': 'AWS',
        'difficulty': 'intermediate',
        'estimated_time': '8-10 weeks',
        'prerequisites': ['Linux Basics', 'Networking'],
        'resources': {
            'courses': [
                {'name': 'AWS Skill Builder Cloud Essentials', 'platform': 'AWS', 'url': 'https://skillbuilder.aws', 'type': 'free'},
            ],
            'videos': [
                {'name': 'AWS Certified Cloud Practitioner', 'creator': 'freeCodeCamp', 'url': 'https://www.youtube.com', 'duration': '13 hours'},
            ],
            'books': [
                {'name': 'AWS Certified Solutions Architect Study Guide', 'author': 'Ben Piper'},
            ],
            'practice': [
                {'name': 'AWS Free Tier Labs', 'url': 'https://aws.amazon.com/free/'},
            ],
        },
        'learning_steps': [
            {'step': 1, 'title': 'IAM, VPC & Networking', 'duration': '2 weeks', 'topics': ['IAM Roles', 'Subnets', 'Security Groups']},
            {'step': 2, 'title': 'Compute & Storage', 'duration': '2 weeks', 'topics': ['EC2', 'S3', 'EBS', 'Lambda']},
            {'step': 3, 'title': 'Databases & Serverless', 'duration': '2 weeks', 'topics': ['RDS', 'DynamoDB', 'API Gateway']},
            {'step': 4, 'title': 'Monitoring & CI/CD', 'duration': '2 weeks', 'topics': ['CloudWatch', 'CodePipeline', 'IaC']},
        ],
        'completion_rate': 59.0,
        'avg_time_to_learn': '9 weeks',
    },
    {
        'skill_name': 'Docker',
        'difficulty': 'intermediate',
        'estimated_time': '3-4 weeks',
        'prerequisites': ['Linux CLI', 'Git'],
        'resources': {
            'courses': [
                {'name': 'Docker Getting Started', 'platform': 'Docker Docs', 'url': 'https://docs.docker.com/get-started/', 'type': 'free'},
            ],
            'videos': [
                {'name': 'Docker Tutorial for Beginners', 'creator': 'TechWorld with Nana', 'url': 'https://www.youtube.com', 'duration': '3 hours'},
            ],
            'books': [
                {'name': 'Docker Deep Dive', 'author': 'Nigel Poulton'},
            ],
            'practice': [
                {'name': 'Play with Docker', 'url': 'https://labs.play-with-docker.com'},
            ],
        },
        'learning_steps': [
            {'step': 1, 'title': 'Images & Containers', 'duration': '1 week', 'topics': ['docker run', 'Volumes', 'Port Mapping']},
            {'step': 2, 'title': 'Writing Dockerfiles', 'duration': '1 week', 'topics': ['Multi-stage Builds', 'Caching', '.dockerignore']},
            {'step': 3, 'title': 'Docker Compose', 'duration': '1 week', 'topics': ['Multi-container Apps', 'Networks', 'Env Vars']},
        ],
        'completion_rate': 76.0,
        'avg_time_to_learn': '3 weeks',
    },
    {
        'skill_name': 'Node.js',
        'difficulty': 'intermediate',
        'estimated_time': '6-8 weeks',
        'prerequisites': ['JavaScript'],
        'resources': {
            'courses': [
                {'name': 'The Odin Project — NodeJS', 'platform': 'Odin Project', 'url': 'https://www.theodinproject.com', 'type': 'free'},
            ],
            'videos': [
                {'name': 'Node.js and Express Full Course', 'creator': 'freeCodeCamp', 'url': 'https://www.youtube.com', 'duration': '8 hours'},
            ],
            'books': [
                {'name': 'Node.js Design Patterns', 'author': 'Mario Casciaro'},
            ],
            'practice': [
                {'name': 'Build a RESTful Auth API', 'url': 'https://expressjs.com'},
            ],
        },
        'learning_steps': [
            {'step': 1, 'title': 'Event Loop & Core Modules', 'duration': '1.5 weeks', 'topics': ['fs', 'path', 'Streams', 'npm']},
            {'step': 2, 'title': 'Express.js & Middleware', 'duration': '2 weeks', 'topics': ['Routing', 'Error Handling', 'Validation']},
            {'step': 3, 'title': 'Auth & Databases', 'duration': '2 weeks', 'topics': ['JWT', 'PostgreSQL/MongoDB', 'Rate Limiting']},
            {'step': 4, 'title': 'Testing & Deployment', 'duration': '1.5 weeks', 'topics': ['Supertest', 'PM2/Docker']},
        ],
        'completion_rate': 71.0,
        'avg_time_to_learn': '7 weeks',
    },
    {
        'skill_name': 'Kubernetes',
        'difficulty': 'advanced',
        'estimated_time': '8-10 weeks',
        'prerequisites': ['Docker', 'Linux Networking'],
        'resources': {
            'courses': [
                {'name': 'Introduction to Kubernetes', 'platform': 'Linux Foundation', 'url': 'https://training.linuxfoundation.org', 'type': 'free'},
            ],
            'videos': [
                {'name': 'Kubernetes Tutorial for Beginners', 'creator': 'TechWorld with Nana', 'url': 'https://www.youtube.com', 'duration': '4 hours'},
            ],
            'books': [
                {'name': 'Kubernetes Up & Running', 'author': 'Brendan Burns'},
            ],
            'practice': [
                {'name': 'Killercoda K8s Scenarios', 'url': 'https://killercoda.com'},
            ],
        },
        'learning_steps': [
            {'step': 1, 'title': 'Cluster Architecture', 'duration': '2 weeks', 'topics': ['Control Plane', 'Nodes', 'kubectl']},
            {'step': 2, 'title': 'Pods, Deployments & Services', 'duration': '2.5 weeks', 'topics': ['ReplicaSets', 'ClusterIP', 'Ingress']},
            {'step': 3, 'title': 'ConfigMaps, Secrets & Volumes', 'duration': '2 weeks', 'topics': ['PersistentVolumes', 'Env Injection']},
            {'step': 4, 'title': 'Helm & Autoscaling', 'duration': '2 weeks', 'topics': ['HPA', 'Probes', 'Helm Charts']},
        ],
        'completion_rate': 51.0,
        'avg_time_to_learn': '9 weeks',
    },
    {
        'skill_name': 'Generative AI',
        'difficulty': 'intermediate',
        'estimated_time': '6-8 weeks',
        'prerequisites': ['Python', 'APIs'],
        'resources': {
            'courses': [
                {'name': 'Generative AI with LLMs', 'platform': 'DeepLearning.AI', 'url': 'https://www.deeplearning.ai', 'type': 'free'},
            ],
            'videos': [
                {'name': 'Intro to Large Language Models', 'creator': 'Andrej Karpathy', 'url': 'https://www.youtube.com', 'duration': '1 hour'},
            ],
            'practice': [
                {'name': 'Prompt Engineering Guide', 'url': 'https://www.promptingguide.ai'},
            ],
        },
        'learning_steps': [
            {'step': 1, 'title': 'LLM Foundations & Prompt Engineering', 'duration': '1.5 weeks', 'topics': ['Zero/Few-shot', 'Structured Outputs']},
            {'step': 2, 'title': 'Embeddings & Retrieval (RAG)', 'duration': '2 weeks', 'topics': ['Vector Search', 'Chunking', 'Citations']},
            {'step': 3, 'title': 'Workflow Automation & Agents', 'duration': '2 weeks', 'topics': ['Tool Calling', 'Workflow Automation']},
            {'step': 4, 'title': 'Evaluation & Safety', 'duration': '1.5 weeks', 'topics': ['Latency', 'Guardrails', 'FinOps']},
        ],
        'completion_rate': 72.0,
        'avg_time_to_learn': '7 weeks',
    },
    {
        'skill_name': 'Cybersecurity',
        'difficulty': 'intermediate',
        'estimated_time': '10-12 weeks',
        'prerequisites': ['Networking', 'Operating Systems'],
        'resources': {
            'courses': [
                {'name': 'Google Cybersecurity Certificate', 'platform': 'Coursera', 'url': 'https://www.coursera.org', 'type': 'free'},
            ],
            'practice': [
                {'name': 'TryHackMe Security Labs', 'url': 'https://tryhackme.com'},
            ],
        },
        'learning_steps': [
            {'step': 1, 'title': 'Networking & OS Hardening', 'duration': '3 weeks', 'topics': ['TCP/IP', 'Linux Permissions', 'Firewalls']},
            {'step': 2, 'title': 'Encryption & Zero-Trust Security', 'duration': '3 weeks', 'topics': ['TLS/PKI', 'IAM', 'Zero-Trust']},
            {'step': 3, 'title': 'Threat Detection & Defense', 'duration': '4 weeks', 'topics': ['SIEM Logs', 'Incident Response']},
        ],
        'completion_rate': 61.5,
        'avg_time_to_learn': '11 weeks',
    },
    {
        'skill_name': 'UI/UX Design',
        'difficulty': 'beginner',
        'estimated_time': '6-8 weeks',
        'prerequisites': [],
        'resources': {
            'courses': [
                {'name': 'Figma Design Basics', 'platform': 'Figma Learn', 'url': 'https://help.figma.com', 'type': 'free'},
            ],
            'practice': [
                {'name': 'Daily UI Challenges', 'url': 'https://www.dailyui.co'},
            ],
        },
        'learning_steps': [
            {'step': 1, 'title': 'User Research & Wireframing', 'duration': '2 weeks', 'topics': ['Personas', 'User Flows', 'Wireframes']},
            {'step': 2, 'title': 'Visual Design & Design Systems', 'duration': '2 weeks', 'topics': ['Typography', 'Color Contrast', 'Components']},
            {'step': 3, 'title': 'Interactive Prototyping & Handoff', 'duration': '2 weeks', 'topics': ['Figma Prototypes', 'Usability Testing']},
        ],
        'completion_rate': 81.0,
        'avg_time_to_learn': '6 weeks',
    },
    {
        'skill_name': 'Data Engineering',
        'difficulty': 'advanced',
        'estimated_time': '10-12 weeks',
        'prerequisites': ['Python', 'SQL'],
        'resources': {
            'courses': [
                {'name': 'Data Engineering Zoomcamp', 'platform': 'DataTalks.Club', 'url': 'https://github.com/DataTalksClub/data-engineering-zoomcamp', 'type': 'free'},
            ],
        },
        'learning_steps': [
            {'step': 1, 'title': 'Data Warehousing & Modeling', 'duration': '3 weeks', 'topics': ['Star Schema', 'PostgreSQL', 'BigQuery']},
            {'step': 2, 'title': 'ETL & Workflow Orchestration', 'duration': '3 weeks', 'topics': ['Airflow', 'dbt', 'Data Quality']},
            {'step': 3, 'title': 'Distributed Processing & BI', 'duration': '4 weeks', 'topics': ['Spark', 'Data Visualization']},
        ],
        'completion_rate': 54.0,
        'avg_time_to_learn': '11 weeks',
    },
    {
        'skill_name': 'Cloud Computing',
        'difficulty': 'intermediate',
        'estimated_time': '8-10 weeks',
        'prerequisites': ['Operating Systems', 'Networking'],
        'resources': {
            'courses': [
                {'name': 'Cloud Computing Fundamentals', 'platform': 'AWS Skill Builder', 'url': 'https://skillbuilder.aws', 'type': 'free'},
            ],
        },
        'learning_steps': [
            {'step': 1, 'title': 'Multi-Cloud Core Services', 'duration': '2.5 weeks', 'topics': ['Compute', 'Storage', 'IAM']},
            {'step': 2, 'title': 'Containerization & CI/CD', 'duration': '2.5 weeks', 'topics': ['Docker', 'Kubernetes', 'Pipelines']},
            {'step': 3, 'title': 'Infrastructure as Code & FinOps', 'duration': '3 weeks', 'topics': ['Terraform', 'Cost Optimization']},
        ],
        'completion_rate': 65.0,
        'avg_time_to_learn': '9 weeks',
    },
]


def seed_skill_trends():
    """Upsert skill trends data without wiping existing custom records."""
    print("\nSeeding Skill Trends...")
    added = 0
    for data in SKILL_TRENDS_DATA:
        existing = SkillTrend.query.filter_by(skill_name=data['skill_name']).first()
        if not existing:
            db.session.add(SkillTrend(**data))
            added += 1
        else:
            for key in ('category', 'description', 'icon', 'color', 'difficulty_level', 'avg_salary_boost'):
                if not getattr(existing, key):
                    setattr(existing, key, data[key])
    db.session.commit()
    print(f"Skill trends ready ({added} added, {SkillTrend.query.count()} total).")


def seed_learning_paths():
    """Upsert learning paths without wiping user progress."""
    print("\nSeeding Learning Paths...")
    added = 0
    for data in LEARNING_PATHS_DATA:
        existing = LearningPath.query.filter_by(skill_name=data['skill_name']).first()
        if not existing:
            path = LearningPath(
                skill_name=data['skill_name'],
                difficulty=data['difficulty'],
                estimated_time=data['estimated_time'],
                completion_rate=data['completion_rate'],
                avg_time_to_learn=data['avg_time_to_learn'],
            )
            path.set_prerequisites(data['prerequisites'])
            path.set_resources(data['resources'])
            path.set_learning_steps(data['learning_steps'])
            db.session.add(path)
            added += 1
    db.session.commit()
    print(f"Learning paths ready ({added} added, {LearningPath.query.count()} total).")


def seed_platform_analytics():
    """Seed 30 days of historical platform analytics if table is empty."""
    print("\nSeeding Platform Analytics...")
    if PlatformAnalytics.query.count() > 0:
        AnalyticsEngine.record_daily_snapshot()
        print("Platform analytics already present; updated today's snapshot.")
        return

    end_date = utc_now().date()
    for i in range(29, -1, -1):
        date = end_date - timedelta(days=i)
        day_offset = 29 - i
        record = PlatformAnalytics(
            date=date,
            total_students=90 + (day_offset * 3) + random.randint(0, 4),
            active_students=65 + (day_offset * 2) + random.randint(0, 4),
            new_registrations=random.randint(2, 8),
            total_companies=6,
            active_companies=6,
            total_applications=25 + (day_offset * 2) + random.randint(0, 3),
            successful_placements=5 + (day_offset // 4),
            avg_match_score=round(72.0 + random.uniform(-2.0, 4.0), 2),
            avg_profile_completeness=round(68.0 + random.uniform(-2.0, 5.0), 2),
        )
        db.session.add(record)

    db.session.commit()
    print("Seeded 30 days of platform analytics.")


def seed_demo_students():
    """Upsert sample student analytics profiles (login disabled without password)."""
    print("\nSeeding Demo Students...")
    demo_students = [
        {
            'user_id': 'student_demo_1',
            'full_name': 'Rahul Sharma',
            'email': 'rahul.sharma@vtu.ac.in',
            'usn': '1BM22CS101',
            'cgpa': 8.5,
            'sgpa': 8.7,
            'branch': 'Computer Science',
            'semester': 6,
            'college': 'BMS College of Engineering',
            'technical_skills': ['Python', 'Java', 'React', 'Node.js', 'MongoDB', 'SQL'],
            'programming_languages': ['Python', 'Java', 'JavaScript', 'SQL'],
            'non_technical_skills': ['Leadership', 'Communication', 'Teamwork', 'Problem Solving'],
            'projects': [
                {
                    'name': 'Campus Placement Tracker',
                    'description': 'Full-stack portal connecting VTU students with placement drives.',
                    'technologies': ['React', 'Node.js', 'MongoDB'],
                    'link': 'https://github.com',
                }
            ],
            'certifications': [
                {'name': 'AWS Cloud Practitioner', 'issuer': 'Amazon Web Services', 'date': '2026'}
            ],
        },
        {
            'user_id': 'student_demo_2',
            'full_name': 'Priya Patel',
            'email': 'priya.patel@vtu.ac.in',
            'usn': '1RV22IS042',
            'cgpa': 9.2,
            'sgpa': 9.4,
            'branch': 'Information Science',
            'semester': 7,
            'college': 'RV College of Engineering',
            'technical_skills': ['Machine Learning', 'Python', 'TensorFlow', 'Data Analysis', 'Azure'],
            'programming_languages': ['Python', 'R', 'SQL'],
            'non_technical_skills': ['Research', 'Problem Solving', 'Presentation Skills'],
            'projects': [
                {
                    'name': 'Resume Skill Extractor NLP',
                    'description': 'Transformer-based classifier mapping student resumes to job specs.',
                    'technologies': ['Python', 'Scikit-learn', 'NLP'],
                    'link': 'https://github.com',
                }
            ],
            'certifications': [],
        },
        {
            'user_id': 'student_demo_3',
            'full_name': 'Arjun Krishnan',
            'email': 'arjun.k@vtu.ac.in',
            'usn': '1PE22EC018',
            'cgpa': 7.8,
            'sgpa': 8.0,
            'branch': 'Electronics & Communication',
            'semester': 5,
            'college': 'PES University',
            'technical_skills': ['C++', 'Git', 'MySQL', 'Docker'],
            'programming_languages': ['C++', 'C', 'Python'],
            'non_technical_skills': ['Time Management', 'Adaptability', 'Teamwork'],
            'projects': [],
            'certifications': [],
        },
    ]

    for data in demo_students:
        student = StudentProfileExtended.query.filter_by(user_id=data['user_id']).first()
        if not student:
            student = StudentProfileExtended(
                user_id=data['user_id'],
                full_name=data['full_name'],
                email=data['email'],
                usn=data['usn'],
                cgpa=data['cgpa'],
                sgpa=data['sgpa'],
                branch=data['branch'],
                semester=data['semester'],
                college=data['college'],
                profile_views=random.randint(12, 48),
            )
            student.set_technical_skills(data['technical_skills'])
            student.set_programming_languages(data['programming_languages'])
            student.set_non_technical_skills(data['non_technical_skills'])
            student.set_projects(data['projects'])
            student.set_certifications(data['certifications'])
            student.calculate_completeness()
            db.session.add(student)
        else:
            if student.password_hash and student.check_password('demo123'):
                student.password_hash = None
            if not student.usn:
                student.usn = data['usn']
            if not student.sgpa:
                student.sgpa = data['sgpa']

    db.session.commit()
    print(f"Demo students ready ({StudentProfileExtended.query.count()} total).")


def seed_demo_applications():
    """Seed realistic applications for student_demo_1 if none exist."""
    if Application.query.count() > 0:
        return
    student = StudentProfileExtended.query.filter_by(user_id='student_demo_1').first()
    companies = Company.query.limit(3).all()
    if not student or not companies:
        return

    statuses = ['shortlisted', 'viewed', 'applied']
    scores = [89.4, 84.2, 76.8]
    for company, status, score in zip(companies, statuses, scores):
        app_obj = Application(
            student_id=student.user_id,
            company_id=company.id,
            status=status,
            match_score=score,
            notes='Submitted through SkillZen AI matching portal.',
            viewed_at=utc_now() if status != 'applied' else None,
        )
        db.session.add(app_obj)
        company.application_count = (company.application_count or 0) + 1
    student.applications_sent = len(companies)
    db.session.commit()
    print("Seeded demo applications.")


def seed_all():
    seed_skill_trends()
    seed_learning_paths()
    seed_demo_students()
    seed_demo_applications()
    AnalyticsEngine.update_skill_trends()
    seed_platform_analytics()


def main():
    app = create_app()
    with app.app_context():
        print("\n" + "=" * 70)
        print("  SkillZen AI v2.0 - Advanced Seeding")
        print("=" * 70)
        seed_all()
        print("\n" + "=" * 70)
        print("  ALL ADVANCED DATA READY")
        print("=" * 70 + "\n")


if __name__ == '__main__':
    main()
