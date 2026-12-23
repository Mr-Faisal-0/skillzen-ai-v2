"""
SkillZen AI - Standard AI Recommendation Engine, Skill Taxonomy & Shared Utilities
"""

import re

# Structured multi-domain VTU skill taxonomy (Engineering B.E./B.Tech, MCA, MBA)
TECHNICAL_SKILL_CATEGORIES = {
    'Software, AI & Data': {
        'Programming & Development': [
            'Web Development', 'Mobile Development', 'APIs', 'REST API', 'GraphQL',
            'Microservices', 'System Design', 'HTML', 'CSS', 'React', 'Angular',
            'Vue.js', 'Next.js', 'Node.js', 'Express.js', 'Django', 'Flask',
            'FastAPI', 'Spring Boot', 'ASP.NET', 'Android Development',
            'iOS Development', 'React Native', 'Flutter', 'Git', 'GitHub',
            'GitLab', 'Testing', 'Software Testing', 'Selenium', 'Playwright',
        ],
        'AI & Automation': [
            'Machine Learning', 'Deep Learning', 'Generative AI', 'Agentic AI',
            'Prompt Engineering', 'RAG & Vector DBs', 'LangChain', 'LLM Fine-Tuning',
            'Workflow Automation', 'NLP', 'Computer Vision', 'OpenCV', 'Edge AI',
            'TensorFlow', 'PyTorch', 'Scikit-learn',
        ],
        'Data & Databases': [
            'SQL', 'MySQL', 'PostgreSQL', 'MongoDB', 'Redis', 'Oracle',
            'SQL Server', 'Firebase', 'Cassandra', 'DynamoDB', 'Pandas',
            'NumPy', 'Apache Spark', 'Airflow', 'Power BI', 'Tableau',
            'Data Analysis', 'Data Engineering',
            'Business Intelligence', 'Data Visualization',
        ],
    },
    'Cloud, Security & IT': {
        'Cloud & DevOps': [
            'Cloud Computing', 'Cloud Architecture', 'Multi-Cloud', 'FinOps',
            'AWS', 'AWS Lambda', 'Azure', 'Google Cloud', 'CI/CD',
            'Containerization', 'Docker', 'Kubernetes', 'Jenkins',
            'Infrastructure as Code', 'Terraform', 'Linux Administration',
        ],
        'Cybersecurity': [
            'Cybersecurity', 'Threat Detection', 'Zero-Trust Security',
            'Encryption', 'Network & System Defense', 'Ethical Hacking',
            'Penetration Testing', 'Cyber Risk Assessment',
        ],
        'IT & Systems': [
            'Networking', 'Operating Systems', 'Hardware Troubleshooting',
            'IT Governance',
        ],
    },
    'Core Engineering, IoT & Hardware': {
        'Embedded, VLSI & IoT': [
            'Embedded Systems', 'IoT', 'VLSI Design', 'Verilog & VHDL',
            'FPGA Design', 'PCB Design', 'Arduino & ESP32', 'Raspberry Pi',
            'Microcontrollers', 'AUTOSAR & CAN Bus', 'PLC & SCADA',
            'MATLAB & Simulink', 'Signal Processing', 'Power Electronics',
            'EV Technology',
        ],
        'Mechanical, Robotics & Civil': [
            'AutoCAD', 'SolidWorks', 'CATIA', 'ANSYS', 'CAD/Design Tools',
            '3D Printing', 'Robotics & ROS', 'STAAD.Pro', 'Revit & BIM',
            'CNC & Manufacturing', 'Equipment Maintenance', 'Safety Compliance',
        ],
    },
    'Design, Product & Business Tools': {
        'Design & UX': [
            'UI/UX Design', 'Wireframing', 'Prototyping', 'Figma', 'Adobe XD',
            'Graphic Design', 'Video Editing', '3D Modeling & Blender',
        ],
        'Marketing & Analytics': [
            'SEO', 'Digital Marketing Analytics', 'Campaign Tracking',
            'CRM Platforms',
        ],
        'Project & Office Productivity': [
            'Agile/Scrum Tools', 'Agile', 'Scrum', 'Product Management',
            'Spreadsheets', 'Microsoft Excel', 'Presentations',
            'PowerPoint & Reporting', 'Technical Documentation',
        ],
    },
    'Industry-Specific Skills': {
        'Finance, MBA & Operations': [
            'Accounting Software', 'Financial Modeling',
            'Supply Chain & ERP Systems', 'HR & Talent Acquisition',
            'Operations Management', 'Business Analytics', 'Business Strategy',
        ],
        'Healthcare & BioTech': [
            'Operating Medical Equipment', 'Taking Vital Signs',
            'Electronic Health Records', 'Bioinformatics',
        ],
    },
}

TECHNICAL_SKILLS_CATALOG = sorted({
    skill
    for domain in TECHNICAL_SKILL_CATEGORIES.values()
    for skills in domain.values()
    for skill in skills
})

PROGRAMMING_LANGUAGES_CATALOG = sorted([
    'Python', 'Java', 'JavaScript', 'TypeScript', 'C++', 'C', 'C#',
    'Go', 'Rust', 'Kotlin', 'Swift', 'Dart', 'SQL', 'R', 'MATLAB',
    'Scala', 'Ruby', 'PHP', 'Perl', 'Shell Script', 'HTML/CSS',
    'Julia', 'SAS', 'VBA', 'Solidity', 'Verilog', 'VHDL',
    'Embedded C', 'Assembly', 'PL/SQL',
])

NON_TECHNICAL_SKILLS_CATALOG = sorted([
    'Communication', 'Leadership', 'Teamwork', 'Problem Solving',
    'Critical Thinking', 'Time Management', 'Adaptability', 'Creativity',
    'Presentation Skills', 'Project Management', 'Research', 'Documentation',
    'Technical Writing', 'Analytical Skills', 'Decision Making',
    'Conflict Resolution', 'Innovation', 'Negotiation',
    'Stakeholder Management', 'Client Communication', 'Strategic Thinking',
    'Attention to Detail', 'Mentoring', 'Cross-Functional Collaboration',
    'Cross-Cultural Teamwork', 'Emotional Intelligence', 'Agile Mindset',
    'Design Thinking', 'Interview Readiness', 'Financial Acumen',
    'Patient Care & Empathy', 'Safety & Compliance Mindset',
])

# Canonical skill mapping -> list of recognized synonyms (all lowercase)
SKILL_SYNONYMS = {
    # Software, AI & Data
    'web development': ['web dev', 'web and mobile development', 'frontend', 'full stack', 'fullstack'],
    'mobile development': ['mobile app development', 'mobile apps'],
    'apis': ['api', 'api integration', 'web apis'],
    'rest api': ['restful', 'rest apis', 'restful api', 'api development'],
    'graphql': ['graph ql'],
    'microservices': ['microservice', 'micro-services'],
    'system design': ['distributed systems', 'architecture'],
    'react': ['reactjs', 'react.js', 'react js', 'react-js'],
    'vue.js': ['vue', 'vuejs', 'vue js', 'vue-js'],
    'angular': ['angularjs', 'angular.js', 'angular js'],
    'next.js': ['next', 'nextjs', 'next js'],
    'html': ['html5'],
    'css': ['css3'],
    'node.js': ['node', 'nodejs', 'node js'],
    'express.js': ['express', 'expressjs', 'express js'],
    'django': ['django framework'],
    'flask': ['flask framework'],
    'fastapi': ['fast api'],
    'spring boot': ['spring', 'springboot', 'spring framework'],
    'asp.net': ['aspnet', '.net', 'dotnet'],
    'react native': ['react-native', 'reactnative', 'rn'],
    'flutter': ['flutter framework'],
    'android development': ['android', 'android studio'],
    'ios development': ['ios'],
    'git': ['version control'],
    'testing': ['qa', 'unit testing', 'automation testing'],
    'software testing': ['manual testing', 'qa testing', 'test automation'],
    'selenium': ['selenium webdriver'],
    'playwright': ['playwright testing'],

    'machine learning': ['ml', 'artificial intelligence', 'ai'],
    'deep learning': ['dl', 'neural networks', 'nn'],
    'generative ai': ['genai', 'gen ai', 'llm', 'llms', 'large language models'],
    'agentic ai': ['ai agents', 'multi-agent', 'autonomous agents'],
    'rag & vector dbs': ['rag', 'retrieval augmented generation', 'vector db', 'pinecone', 'chromadb', 'faiss'],
    'prompt engineering': ['prompting', 'prompt design'],
    'workflow automation': ['automation', 'rpa', 'zapier', 'n8n', 'make'],
    'nlp': ['natural language processing', 'text processing'],
    'computer vision': ['cv', 'image processing'],
    'opencv': ['open cv'],
    'edge ai': ['tinyml', 'edge computing ai'],
    'scikit-learn': ['sklearn', 'scikit learn'],
    'tensorflow': ['tf'],
    'pytorch': ['torch'],

    'sql': ['structured query language'],
    'mysql': ['my sql'],
    'postgresql': ['postgres', 'psql'],
    'mongodb': ['mongo', 'mongo db'],
    'sql server': ['mssql', 'microsoft sql server'],
    'apache spark': ['spark', 'pyspark'],
    'power bi': ['powerbi'],
    'data analysis': ['data analytics', 'analytics'],
    'data engineering': ['etl', 'data pipelines', 'airflow', 'spark'],
    'business intelligence': ['bi', 'power bi', 'looker'],
    'data visualization': ['dataviz', 'tableau', 'charts', 'dashboards'],

    # Cloud, Security & IT
    'cloud computing': ['cloud', 'multi cloud'],
    'cloud architecture': ['cloud design', 'solutions architecture'],
    'multi-cloud': ['multi cloud', 'hybrid cloud'],
    'finops': ['cloud finops', 'cloud cost optimization'],
    'aws': ['amazon web services', 'amazon cloud'],
    'aws lambda': ['serverless', 'lambda'],
    'azure': ['microsoft azure', 'ms azure'],
    'google cloud': ['gcp', 'google cloud platform'],
    'ci/cd': ['cicd', 'continuous integration', 'continuous deployment'],
    'containerization': ['containers', 'container orchestration'],
    'docker': ['docker containers'],
    'kubernetes': ['k8s'],
    'infrastructure as code': ['iac', 'cloudformation', 'ansible'],
    'linux administration': ['linux admin', 'ubuntu', 'centos', 'rhel'],
    'cybersecurity': ['cyber security', 'security', 'infosec'],
    'threat detection': ['soc', 'siem', 'threat hunting'],
    'zero-trust security': ['zero trust', 'ztna'],
    'encryption': ['cryptography', 'tls', 'pki'],
    'network & system defense': ['network and system defense', 'endpoint security', 'firewall'],
    'ethical hacking': ['ceh', 'red teaming'],
    'penetration testing': ['pentest', 'pentesting', 'vapt'],
    'cyber risk assessment': ['risk assessment', 'security audit'],
    'networking': ['tcp/ip', 'dns', 'computer networks'],
    'operating systems': ['linux', 'unix', 'windows server'],
    'hardware troubleshooting': ['hardware repair', 'pc troubleshooting'],
    'it governance': ['cobit', 'itil', 'compliance governance'],

    # Core Engineering, IoT & Hardware (VTU ECE / EEE / Mech / Civil)
    'embedded systems': ['embedded', 'firmware', 'rtos'],
    'iot': ['internet of things', 'iot systems'],
    'vlsi design': ['vlsi', 'asic', 'rtl design', 'cmos'],
    'verilog & vhdl': ['verilog', 'vhdl', 'hdl'],
    'fpga design': ['fpga', 'xilinx', 'vivado'],
    'pcb design': ['pcb', 'kicad', 'altium', 'eagle'],
    'arduino & esp32': ['arduino', 'esp32', 'esp8266', 'nodemcu'],
    'raspberry pi': ['rpi'],
    'microcontrollers': ['arm cortex', 'stm32', '8051', 'pic', 'avr'],
    'autosar & can bus': ['autosar', 'can bus', 'automotive embedded'],
    'plc & scada': ['plc', 'scada', 'industrial automation'],
    'matlab & simulink': ['simulink', 'matlab simulink'],
    'signal processing': ['dsp', 'digital signal processing'],
    'power electronics': ['power systems', 'inverters', 'motor drives'],
    'ev technology': ['electric vehicles', 'ev', 'bms', 'battery management'],
    'autocad': ['auto cad'],
    'solidworks': ['solid works'],
    'catia': ['catia v5'],
    'ansys': ['fea', 'cfd', 'finite element analysis'],
    '3d printing': ['additive manufacturing', 'fdm'],
    'robotics & ros': ['robotics', 'ros', 'ros2'],
    'staad.pro': ['staad', 'staad pro', 'structural analysis'],
    'revit & bim': ['revit', 'bim', 'building information modeling'],
    'cnc & manufacturing': ['cnc', 'cam', 'manufacturing'],
    'cad/design tools': ['cad', 'autocad', 'solidworks', 'catia', 'fusion 360'],
    'equipment maintenance': ['preventive maintenance', 'machinery maintenance'],
    'safety compliance': ['osha', 'iso 45001', 'ehs'],

    # Design, Product & Business Tools
    'ui/ux design': ['ui/ux', 'ui ux', 'ux design', 'ui design'],
    'wireframing': ['wireframes', 'low-fidelity prototyping'],
    'prototyping': ['interactive prototypes', 'clickable prototypes'],
    'graphic design': ['illustrator', 'photoshop', 'canva'],
    'video editing': ['premiere pro', 'after effects', 'davinci resolve'],
    '3d modeling & blender': ['blender', '3d modeling'],
    'seo': ['search engine optimization'],
    'digital marketing analytics': ['google analytics', 'marketing analytics'],
    'campaign tracking': ['utm tracking', 'attribution', 'ad analytics'],
    'crm platforms': ['crm', 'salesforce', 'hubspot', 'zoho crm'],
    'agile/scrum tools': ['jira', 'trello', 'asana', 'linear'],
    'spreadsheets': ['excel', 'microsoft excel', 'google sheets'],
    'microsoft excel': ['ms excel', 'advanced excel'],
    'presentations': ['powerpoint', 'google slides', 'keynote'],
    'powerpoint & reporting': ['ms powerpoint', 'executive reporting'],
    'technical documentation': ['api docs', 'confluence', 'markdown docs'],
    'product management': ['product strategy', 'prd', 'roadmapping'],

    # Management, Finance & Healthcare
    'operating medical equipment': ['medical devices', 'clinical equipment'],
    'taking vital signs': ['patient vitals', 'clinical vitals'],
    'electronic health records': ['ehr', 'emr', 'hl7', 'fhir'],
    'bioinformatics': ['genomics', 'biotech analytics'],
    'accounting software': ['tally', 'quickbooks', 'xero'],
    'financial modeling': ['valuation', 'dcf', 'financial analysis'],
    'supply chain & erp systems': ['erp', 'sap', 'supply chain', 'oracle erp'],
    'hr & talent acquisition': ['hr', 'recruitment', 'talent acquisition'],
    'operations management': ['operations', 'six sigma', 'lean manufacturing'],
    'business analytics': ['business analysis', 'ba'],
    'business strategy': ['strategy consulting', 'go-to-market'],

    # Programming Languages
    'c++': ['cpp', 'c plus plus'],
    'c#': ['csharp', 'c sharp'],
    'javascript': ['js', 'ecmascript'],
    'typescript': ['ts'],
    'shell script': ['bash', 'shell', 'shell scripting'],
    'html/css': ['html css', 'html5/css3'],
    'embedded c': ['embedded-c'],
    'pl/sql': ['plsql'],

    # Soft Skills
    'communication': ['verbal communication', 'written communication'],
    'problem solving': ['problem-solving', 'analytical thinking'],
    'teamwork': ['team work', 'collaboration'],
    'presentation skills': ['presentation', 'public speaking'],
}

# Semantic domain cluster tags for richer TF-IDF generalization
DOMAIN_CLUSTER_TAGS = {}
for _domain_name, _subcats in TECHNICAL_SKILL_CATEGORIES.items():
    _domain_token = re.sub(r'[^a-z0-9]+', '_', _domain_name.lower()).strip('_')
    for _subcat_name, _skills in _subcats.items():
        _sub_token = re.sub(r'[^a-z0-9]+', '_', _subcat_name.lower()).strip('_')
        for _sk in _skills:
            DOMAIN_CLUSTER_TAGS[_sk.lower()] = f'{_domain_token} {_sub_token}'

DISPLAY_OVERRIDES = {
    'html': 'HTML',
    'css': 'CSS',
    'html/css': 'HTML/CSS',
    'sql': 'SQL',
    'mysql': 'MySQL',
    'postgresql': 'PostgreSQL',
    'mongodb': 'MongoDB',
    'aws': 'AWS',
    'gcp': 'Google Cloud',
    'google cloud': 'Google Cloud',
    'ci/cd': 'CI/CD',
    'nlp': 'NLP',
    'apis': 'APIs',
    'rest api': 'REST API',
    'graphql': 'GraphQL',
    'ui/ux design': 'UI/UX Design',
    'asp.net': 'ASP.NET',
    'node.js': 'Node.js',
    'vue.js': 'Vue.js',
    'express.js': 'Express.js',
    'next.js': 'Next.js',
    'fastapi': 'FastAPI',
    'pytorch': 'PyTorch',
    'tensorflow': 'TensorFlow',
    'scikit-learn': 'Scikit-learn',
    'javascript': 'JavaScript',
    'typescript': 'TypeScript',
    'c++': 'C++',
    'c#': 'C#',
    'ios development': 'iOS Development',
    'github': 'GitHub',
    'gitlab': 'GitLab',
    'generative ai': 'Generative AI',
    'finops': 'FinOps',
    'seo': 'SEO',
    'crm platforms': 'CRM Platforms',
    'agile/scrum tools': 'Agile/Scrum Tools',
    'supply chain & erp systems': 'Supply Chain & ERP Systems',
    'cad/design tools': 'CAD/Design Tools',
    'it governance': 'IT Governance',
    'vba': 'VBA',
    'sas': 'SAS',
    'pl/sql': 'PL/SQL',
    'iot': 'IoT',
    'vlsi design': 'VLSI Design',
    'verilog & vhdl': 'Verilog & VHDL',
    'verilog': 'Verilog',
    'vhdl': 'VHDL',
    'fpga design': 'FPGA Design',
    'pcb design': 'PCB Design',
    'arduino & esp32': 'Arduino & ESP32',
    'autosar & can bus': 'AUTOSAR & CAN Bus',
    'plc & scada': 'PLC & SCADA',
    'matlab & simulink': 'MATLAB & Simulink',
    'ev technology': 'EV Technology',
    'autocad': 'AutoCAD',
    'solidworks': 'SolidWorks',
    'catia': 'CATIA',
    'ansys': 'ANSYS',
    'robotics & ros': 'Robotics & ROS',
    'staad.pro': 'STAAD.Pro',
    'revit & bim': 'Revit & BIM',
    'cnc & manufacturing': 'CNC & Manufacturing',
    'rag & vector dbs': 'RAG & Vector DBs',
    'llm fine-tuning': 'LLM Fine-Tuning',
    'opencv': 'OpenCV',
    'edge ai': 'Edge AI',
    'power bi': 'Power BI',
    'aws lambda': 'AWS Lambda',
    'hr & talent acquisition': 'HR & Talent Acquisition',
    '3d modeling & blender': '3D Modeling & Blender',
}

VTU_INTERNYET_COMPANIES_URL = 'https://vtu.internyet.in/companies'

DOMAIN_DEFAULT_SKILLS = [
    (
        ('ai', 'ml', 'machine learning', 'deep learning', 'genai', 'data science', 'nlp'),
        ['Machine Learning', 'Deep Learning', 'Generative AI', 'Data Analysis', 'SQL'],
        ['Python', 'SQL'],
        ['Problem Solving', 'Research', 'Analytical Skills'],
    ),
    (
        ('data', 'analytics', 'bi', 'power bi', 'tableau', 'etl'),
        ['Data Analysis', 'Data Visualization', 'SQL', 'Power BI', 'Spreadsheets'],
        ['Python', 'SQL'],
        ['Analytical Skills', 'Communication', 'Attention to Detail'],
    ),
    (
        ('web', 'full stack', 'fullstack', 'frontend', 'backend', 'software', 'saas', 'it'),
        ['Web Development', 'React', 'Node.js', 'REST API', 'SQL', 'Git'],
        ['JavaScript', 'Python', 'Java'],
        ['Communication', 'Teamwork', 'Problem Solving'],
    ),
    (
        ('mobile', 'android', 'ios', 'flutter', 'react native'),
        ['Mobile Development', 'Android Development', 'Flutter', 'REST API', 'Git'],
        ['Kotlin', 'Dart', 'Java'],
        ['Teamwork', 'Problem Solving', 'Time Management'],
    ),
    (
        ('cloud', 'devops', 'sre', 'infrastructure', 'aws', 'azure', 'kubernetes'),
        ['Cloud Computing', 'AWS', 'Docker', 'Kubernetes', 'CI/CD', 'Linux Administration'],
        ['Python', 'Shell Script'],
        ['Problem Solving', 'Documentation', 'Agile Mindset'],
    ),
    (
        ('cyber', 'security', 'infosec', 'soc', 'vapt', 'network'),
        ['Cybersecurity', 'Network & System Defense', 'Ethical Hacking', 'Networking', 'Operating Systems'],
        ['Python', 'Shell Script'],
        ['Attention to Detail', 'Analytical Skills', 'Documentation'],
    ),
    (
        ('embedded', 'vlsi', 'iot', 'ece', 'eee', 'semiconductor', 'pcb', 'firmware', 'fpga'),
        ['Embedded Systems', 'IoT', 'VLSI Design', 'PCB Design', 'Microcontrollers', 'Arduino & ESP32'],
        ['Embedded C', 'C', 'C++', 'Verilog'],
        ['Problem Solving', 'Technical Writing', 'Teamwork'],
    ),
    (
        ('ev', 'automotive', 'electric vehicle', 'robotics', 'automation', 'plc', 'mechatronics'),
        ['EV Technology', 'Robotics & ROS', 'PLC & SCADA', 'MATLAB & Simulink', 'Embedded Systems'],
        ['C++', 'Python', 'MATLAB'],
        ['Innovation', 'Safety & Compliance Mindset', 'Teamwork'],
    ),
    (
        ('mech', 'cad', 'cae', 'manufacturing', 'cnc', 'solidworks', 'catia', 'ansys'),
        ['AutoCAD', 'SolidWorks', 'CATIA', 'ANSYS', 'CAD/Design Tools', 'Safety Compliance'],
        ['MATLAB', 'Python'],
        ['Attention to Detail', 'Safety & Compliance Mindset', 'Teamwork'],
    ),
    (
        ('civil', 'construction', 'bim', 'structural', 'revit', 'staad'),
        ['AutoCAD', 'STAAD.Pro', 'Revit & BIM', 'CAD/Design Tools', 'Safety Compliance'],
        ['MATLAB', 'Python'],
        ['Project Management', 'Safety & Compliance Mindset', 'Attention to Detail'],
    ),
    (
        ('ui', 'ux', 'design', 'figma', 'media', 'creative', 'graphic'),
        ['UI/UX Design', 'Wireframing', 'Prototyping', 'Figma', 'Graphic Design'],
        ['HTML/CSS', 'JavaScript'],
        ['Creativity', 'Communication', 'Design Thinking'],
    ),
    (
        ('finance', 'fintech', 'mba', 'bba', 'business', 'marketing', 'hr', 'erp', 'operations'),
        ['Financial Modeling', 'Business Analytics', 'Microsoft Excel', 'CRM Platforms', 'Supply Chain & ERP Systems'],
        ['SQL', 'VBA'],
        ['Communication', 'Leadership', 'Financial Acumen'],
    ),
    (
        ('health', 'medical', 'biotech', 'clinical', 'pharma'),
        ['Electronic Health Records', 'Operating Medical Equipment', 'Bioinformatics', 'Safety Compliance'],
        ['Python', 'R'],
        ['Patient Care & Empathy', 'Safety & Compliance Mindset', 'Attention to Detail'],
    ),
]


def infer_skills_from_domain(domain_text):
    """Return sensible default (technical, languages, soft) skills from a company domain string."""
    lower = (domain_text or '').strip().lower()
    if lower:
        for keywords, tech, langs, soft in DOMAIN_DEFAULT_SKILLS:
            if any(kw in lower for kw in keywords):
                return list(tech), list(langs), list(soft)
    return (
        ['Web Development', 'SQL', 'Git', 'Testing'],
        ['Python', 'Java', 'SQL'],
        ['Communication', 'Teamwork', 'Problem Solving'],
    )


def get_domain_skills_set(domain_name):
    """Return set of normalized skill tokens belonging to a top-level skill category domain."""
    subcats = TECHNICAL_SKILL_CATEGORIES.get(domain_name)
    if not subcats:
        return set()
    return {
        normalize_skill(skill)
        for skills in subcats.values()
        for skill in skills
    }


def serialize_company_summary(company):
    """Build consistent company payload used across recommendation engines."""
    vtu_approved = bool(company.vtu_approved)
    internyet_url = getattr(company, 'internyet_url', None)
    apply_url = internyet_url or (VTU_INTERNYET_COMPANIES_URL if vtu_approved else company.website)
    return {
        'id': company.id,
        'name': company.name,
        'description': company.description,
        'location': company.location,
        'email': company.email,
        'phone': company.phone,
        'website': company.website,
        'internyet_url': internyet_url,
        'apply_url': apply_url,
        'min_cgpa': float(company.min_cgpa or 0),
        'min_sgpa': float(company.min_sgpa or 0),
        'technical_skills': company.get_technical_skills(),
        'non_technical_skills': company.get_non_technical_skills(),
        'programming_languages': company.get_programming_languages(),
        'duration': company.internship_duration,
        'stipend_range': company.stipend_range,
        'stipend_min': parse_stipend_min(company.stipend_range),
        'is_active': bool(company.is_active),
        'vtu_approved': vtu_approved,
        'view_count': company.view_count or 0,
        'application_count': company.application_count or 0,
    }

_SYNONYM_LOOKUP = {}
for _canonical, _aliases in SKILL_SYNONYMS.items():
    _canon_lower = str(_canonical).lower().strip()
    _SYNONYM_LOOKUP[_canon_lower] = _canon_lower
    for _alias in _aliases:
        _SYNONYM_LOOKUP[str(_alias).lower().strip()] = _canon_lower

# Map normalized skill -> (domain_name, subcategory_name) for domain-aware partial matching
SKILL_SUBCATEGORY_MAP = {}
SKILL_DOMAIN_MAP = {}
for _domain_name, _subcats in TECHNICAL_SKILL_CATEGORIES.items():
    for _subcat_name, _skills in _subcats.items():
        for _sk in _skills:
            _norm_sk = _SYNONYM_LOOKUP.get(_sk.lower().strip(), _sk.lower().strip())
            SKILL_SUBCATEGORY_MAP[_norm_sk] = (_domain_name, _subcat_name)
            SKILL_DOMAIN_MAP[_norm_sk] = _domain_name

# Curated VTU Quick-Start Career Tracks for effortless onboarding & instant demos
CAREER_TRACK_PRESETS = [
    {
        'id': 'ai_data',
        'label': 'AI & Data Science',
        'icon': 'fas fa-brain',
        'domain': 'Software, AI & Data',
        'cgpa': 8.2,
        'sgpa': 8.4,
        'programming_languages': ['Python', 'SQL', 'JavaScript'],
        'technical_skills': ['Machine Learning', 'Generative AI', 'Prompt Engineering', 'Data Analysis', 'APIs', 'FastAPI'],
        'non_technical_skills': ['Problem Solving', 'Research', 'Analytical Skills', 'Communication'],
    },
    {
        'id': 'fullstack',
        'label': 'Full-Stack Software',
        'icon': 'fas fa-code',
        'domain': 'Software, AI & Data',
        'cgpa': 7.8,
        'sgpa': 8.0,
        'programming_languages': ['Java', 'Python', 'JavaScript', 'SQL'],
        'technical_skills': ['Web Development', 'React', 'Node.js', 'APIs', 'Spring Boot', 'SQL', 'Git'],
        'non_technical_skills': ['Communication', 'Teamwork', 'Problem Solving', 'Agile Mindset'],
    },
    {
        'id': 'cloud_cyber',
        'label': 'Cloud & Cybersecurity',
        'icon': 'fas fa-shield-alt',
        'domain': 'Cloud, Security & IT',
        'cgpa': 7.8,
        'sgpa': 8.0,
        'programming_languages': ['Python', 'Go', 'Shell Script', 'C++'],
        'technical_skills': ['Cloud Computing', 'AWS', 'Docker', 'Kubernetes', 'Cybersecurity', 'Threat Detection', 'Zero-Trust Security'],
        'non_technical_skills': ['Critical Thinking', 'Attention to Detail', 'Documentation'],
    },
    {
        'id': 'embedded_vlsi',
        'label': 'Embedded, VLSI & IoT',
        'icon': 'fas fa-microchip',
        'domain': 'Core Engineering, IoT & Hardware',
        'cgpa': 7.6,
        'sgpa': 7.8,
        'programming_languages': ['C', 'C++', 'Embedded C', 'Verilog', 'Python'],
        'technical_skills': ['Embedded Systems', 'IoT', 'VLSI Design', 'Verilog & VHDL', 'Microcontrollers', 'Arduino & ESP32'],
        'non_technical_skills': ['Problem Solving', 'Technical Writing', 'Teamwork'],
    },
    {
        'id': 'mech_ev',
        'label': 'Mechanical, CAD & EV',
        'icon': 'fas fa-cogs',
        'domain': 'Core Engineering, IoT & Hardware',
        'cgpa': 7.5,
        'sgpa': 7.6,
        'programming_languages': ['MATLAB', 'Python', 'C++'],
        'technical_skills': ['AutoCAD', 'SolidWorks', 'ANSYS', 'CAD/Design Tools', 'EV Technology', 'Safety Compliance'],
        'non_technical_skills': ['Safety & Compliance Mindset', 'Attention to Detail', 'Teamwork'],
    },
    {
        'id': 'design_product',
        'label': 'UI/UX & Product',
        'icon': 'fas fa-pen-nib',
        'domain': 'Design, Product & Business Tools',
        'cgpa': 7.5,
        'sgpa': 7.7,
        'programming_languages': ['HTML/CSS', 'JavaScript'],
        'technical_skills': ['UI/UX Design', 'Wireframing', 'Prototyping', 'Figma', 'Product Management', 'Agile/Scrum Tools'],
        'non_technical_skills': ['Creativity', 'Design Thinking', 'Communication', 'Cross-Functional Collaboration'],
    },
    {
        'id': 'finance_mba',
        'label': 'Finance, MBA & HealthTech',
        'icon': 'fas fa-chart-line',
        'domain': 'Industry-Specific Skills',
        'cgpa': 7.6,
        'sgpa': 7.8,
        'programming_languages': ['SQL', 'Python', 'VBA'],
        'technical_skills': ['Financial Modeling', 'Business Analytics', 'Spreadsheets', 'Supply Chain & ERP Systems', 'FinOps'],
        'non_technical_skills': ['Financial Acumen', 'Presentation Skills', 'Stakeholder Management'],
    },
]


def normalize_skill(skill):
    """Normalize a skill string to its canonical lowercase representation."""
    if not skill:
        return ''
    cleaned = str(skill).lower().strip()
    return _SYNONYM_LOOKUP.get(cleaned, cleaned)


def format_skill_display(canonical_skill, original_candidates=None):
    """Return a clean human-readable skill label."""
    if not canonical_skill:
        return ''
    if canonical_skill in DISPLAY_OVERRIDES:
        return DISPLAY_OVERRIDES[canonical_skill]
    if original_candidates and canonical_skill in original_candidates:
        return original_candidates[canonical_skill]
    return canonical_skill.title()


def get_domain_tags(canonical_skill):
    """Return domain cluster tokens for a normalized skill."""
    return DOMAIN_CLUSTER_TAGS.get(canonical_skill, '')


def parse_stipend_min(stipend_range):
    """Extract the minimum monthly numeric stipend from strings like '15,000 - 20,000' or '50k'."""
    if not stipend_range:
        return 0
    text = str(stipend_range).lower().replace(',', '')
    matches = re.findall(r'(\d+(?:\.\d+)?)\s*(k)?', text)
    values = []
    for num_str, k_flag in matches:
        try:
            val = float(num_str)
            if k_flag == 'k':
                val *= 1000
            values.append(int(val))
        except ValueError:
            continue
    return min(values) if values else 0


def filter_companies(companies, filters):
    """Filter Company objects according to optional search/location/stipend/duration/domain filters."""
    if not filters:
        return list(companies)

    location = (filters.get('location') or '').strip().lower()
    duration = (filters.get('duration') or '').strip().lower()
    search = (filters.get('search') or '').strip().lower()
    domain = (filters.get('domain') or '').strip()
    domain_skills = get_domain_skills_set(domain) if domain and domain.lower() != 'all' else set()
    min_stipend = filters.get('min_stipend')
    try:
        min_stipend = int(min_stipend) if min_stipend not in (None, '') else 0
    except (TypeError, ValueError):
        min_stipend = 0

    filtered = []
    for company in companies:
        if location and location not in (company.location or '').lower():
            continue
        if duration and duration not in (company.internship_duration or '').lower():
            continue
        if min_stipend > 0 and parse_stipend_min(company.stipend_range) < min_stipend:
            continue
        if domain_skills:
            comp_norm = {normalize_skill(s) for s in company.get_technical_skills()}
            if not (comp_norm & domain_skills):
                continue
        if search:
            haystack = ' '.join([
                company.name or '',
                company.description or '',
                company.location or '',
                ' '.join(company.get_technical_skills()),
                ' '.join(company.get_programming_languages()),
                ' '.join(company.get_non_technical_skills()),
            ]).lower()
            if search not in haystack:
                continue
        filtered.append(company)
    return filtered


class SkillZenAI:
    """Standard AI Engine for matching students with companies."""

    @staticmethod
    def normalize_skill(skill):
        return normalize_skill(skill)

    def recommend_companies(self, student_data, companies, filters=None, learning_path_skills=None):
        filters = filters or {}
        learning_path_skills = learning_path_skills or set()
        candidate_companies = filter_companies(companies, filters)
        recommendations = []

        for company in candidate_companies:
            eligibility = self._check_eligibility_detail(student_data, company)
            if filters.get('eligible_only') and not eligibility['eligible']:
                continue

            scores = self._calculate_match_scores(student_data, company)
            gap_analysis = self._analyze_skill_gap(
                student_data, company, scores, learning_path_skills
            )

            recommendations.append({
                'company': serialize_company_summary(company),
                'eligible': bool(eligibility['eligible']),
                'eligibility': eligibility,
                'scores': scores,
                'gap_analysis': gap_analysis,
                'ai_engine': 'Standard AI',
            })

        sort_by = filters.get('sort_by', 'match')
        eligible_first = filters.get('eligible_first', True)
        self._sort_recommendations(recommendations, sort_by=sort_by, eligible_first=eligible_first)
        return recommendations

    @staticmethod
    def _sort_recommendations(recommendations, sort_by='match', eligible_first=True):
        if sort_by == 'stipend':
            recommendations.sort(
                key=lambda x: (
                    1 if (eligible_first and x['eligible']) else 0,
                    x['company']['stipend_min'],
                    x['scores']['total_score'],
                ),
                reverse=True,
            )
        elif sort_by == 'score':
            recommendations.sort(key=lambda x: x['scores']['total_score'], reverse=True)
        else:
            recommendations.sort(
                key=lambda x: (
                    1 if (eligible_first and x['eligible']) else 0,
                    x['scores']['total_score'],
                ),
                reverse=True,
            )

    def _check_eligibility(self, student_data, company):
        return self._check_eligibility_detail(student_data, company)['eligible']

    def _check_eligibility_detail(self, student_data, company):
        cgpa = float(student_data.get('cgpa', 0))
        sgpa = float(student_data.get('sgpa', cgpa))
        min_cgpa = float(company.min_cgpa or 0)
        min_sgpa = float(company.min_sgpa or 0)
        cgpa_ok = cgpa >= min_cgpa
        sgpa_ok = sgpa >= min_sgpa
        return {
            'eligible': bool(cgpa_ok and sgpa_ok),
            'cgpa_ok': bool(cgpa_ok),
            'sgpa_ok': bool(sgpa_ok),
            'cgpa_gap': round(max(0.0, min_cgpa - cgpa), 2),
            'sgpa_gap': round(max(0.0, min_sgpa - sgpa), 2),
        }

    def _calculate_match_scores(self, student_data, company):
        company_tech_raw = company.get_technical_skills()
        company_soft_raw = company.get_non_technical_skills()
        company_lang_raw = company.get_programming_languages()

        company_tech_map = {normalize_skill(s): s for s in company_tech_raw if s}
        company_soft_map = {normalize_skill(s): s for s in company_soft_raw if s}
        company_lang_map = {normalize_skill(s): s for s in company_lang_raw if s}

        student_tech = {normalize_skill(s) for s in student_data.get('technical_skills', []) if s}
        student_soft = {normalize_skill(s) for s in student_data.get('non_technical_skills', []) if s}
        student_lang = {normalize_skill(s) for s in student_data.get('programming_languages', []) if s}

        tech_matched_keys = [k for k in company_tech_map if k in student_tech]
        tech_missing_keys = [k for k in company_tech_map if k not in student_tech]
        tech_matched = [format_skill_display(k, company_tech_map) for k in tech_matched_keys]
        tech_missing = [format_skill_display(k, company_tech_map) for k in tech_missing_keys]
        tech_score = (len(tech_matched_keys) / len(company_tech_map) * 100.0) if company_tech_map else 100.0

        lang_matched_keys = [k for k in company_lang_map if k in student_lang]
        lang_missing_keys = [k for k in company_lang_map if k not in student_lang]
        lang_matched = [format_skill_display(k, company_lang_map) for k in lang_matched_keys]
        lang_missing = [format_skill_display(k, company_lang_map) for k in lang_missing_keys]
        lang_score = (len(lang_matched_keys) / len(company_lang_map) * 100.0) if company_lang_map else 100.0

        if company_soft_map:
            soft_matched_keys = [k for k in company_soft_map if k in student_soft]
            soft_missing_keys = [k for k in company_soft_map if k not in student_soft]
            non_tech_matched = [format_skill_display(k, company_soft_map) for k in soft_matched_keys]
            non_tech_missing = [format_skill_display(k, company_soft_map) for k in soft_missing_keys]
            non_tech_score = len(soft_matched_keys) / len(company_soft_map) * 100.0
        else:
            non_tech_matched = []
            non_tech_missing = []
            non_tech_score = 100.0

        cgpa = float(student_data.get('cgpa', 0))
        cgpa_score = min(100.0, max(0.0, (cgpa / 10.0) * 100.0))

        total_score = (
            cgpa_score * 0.30
            + tech_score * 0.40
            + lang_score * 0.20
            + non_tech_score * 0.10
        )

        return {
            'total_score': float(round(total_score, 2)),
            'cgpa_score': float(round(cgpa_score, 2)),
            'technical_skills_score': float(round(tech_score, 2)),
            'technical_score': float(round(tech_score, 2)),
            'programming_languages_score': float(round(lang_score, 2)),
            'language_score': float(round(lang_score, 2)),
            'non_technical_skills_score': float(round(non_tech_score, 2)),
            'soft_skills_score': float(round(non_tech_score, 2)),
            'tech_skills_matched': tech_matched,
            'tech_skills_missing': tech_missing,
            'lang_matched': lang_matched,
            'lang_missing': lang_missing,
            'non_tech_matched': non_tech_matched,
            'non_tech_missing': non_tech_missing,
        }

    def _analyze_skill_gap(self, student_data, company, scores, learning_path_skills=None):
        learning_path_skills = learning_path_skills or set()
        missing_tech = scores['tech_skills_missing']
        missing_lang = scores['lang_missing']
        missing_non_tech = scores['non_tech_missing']

        priority_actions = []

        if float(student_data.get('cgpa', 0)) < float(company.min_cgpa or 0):
            cgpa_gap = float(company.min_cgpa) - float(student_data.get('cgpa', 0))
            priority_actions.append({
                'priority': 'CRITICAL',
                'action': f'Improve CGPA by {cgpa_gap:.1f} points to {company.min_cgpa}',
                'impact': 'Required for eligibility',
                'category': 'academic',
                'skill': None,
                'has_learning_path': False,
            })

        for skill in missing_tech[:3]:
            priority_actions.append({
                'priority': 'HIGH',
                'action': f'Learn {skill}',
                'impact': '+15% match score',
                'category': 'technical',
                'skill': skill,
                'has_learning_path': normalize_skill(skill) in learning_path_skills,
            })

        for lang in missing_lang[:2]:
            priority_actions.append({
                'priority': 'MEDIUM',
                'action': f'Learn {lang}',
                'impact': '+10% match score',
                'category': 'programming',
                'skill': lang,
                'has_learning_path': normalize_skill(lang) in learning_path_skills,
            })

        for skill in missing_non_tech[:2]:
            priority_actions.append({
                'priority': 'LOW',
                'action': f'Improve {skill}',
                'impact': '+5% match score',
                'category': 'soft_skills',
                'skill': skill,
                'has_learning_path': normalize_skill(skill) in learning_path_skills,
            })

        return {
            'overall_match': float(scores['total_score']),
            'priority_actions': priority_actions,
            'total_gaps': len(missing_tech) + len(missing_lang) + len(missing_non_tech),
            'recommendation': self._get_recommendation_text(scores['total_score']),
        }

    def _get_recommendation_text(self, score):
        if score >= 90:
            return "Excellent match! Apply immediately."
        elif score >= 75:
            return "Great match! Strong candidate."
        elif score >= 60:
            return "Good match! Consider applying."
        elif score >= 50:
            return "Fair match. Improve key skills first."
        else:
            return "Low match. Significant skill gap exists."
