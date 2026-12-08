# SkillZen AI v2.0

Flask web application for VTU student internship recommendations, skill-gap analysis, student profiles & resume parsing, learning paths, application tracking, and placement analytics.

## Key Features

- **Unified Login Port (`/login`):** Single sign-in page for both students (Email or VTU USN) and the designated administrator (`ADMIN_EMAIL`, e.g., `admin@skillzen.com`). Student logins route directly to `/student-dashboard`; only the designated admin credentials route to the protected `/admin` placement console.
- **Student Dashboard (`/student-dashboard`):** Personalized KPIs, profile completeness tracking, top AI internship matches with 1-click **Apply & Track**, application pipeline chart, and recommended skill roadmaps.
- **Multi-Domain Hybrid AI Internship Matcher (`/student`):** Domain-grouped skill catalog across **Software, AI & Data**, **Cloud, Security & IT**, **Design, Product & Business Tools**, and **Industry-Specific Skills** (Healthcare, Finance & Operations, Engineering & Trades), alongside 25 programming languages and 28 non-technical skills. Uses normalized alias matching (`ReactJS` → `React`, `cpp` → `C++`, etc.), ontology-trained TF-IDF cosine similarity (or optional BERT embeddings via `USE_BERT=true`), CGPA/SGPA eligibility checks, stipend/location/search filters, Chart.js radar breakdowns, and an interactive **What-If Skill Simulator**.
- **Student Profile & Resume Parsing (`/profile`):** 18-field profile completeness tracker, project/certification CRUD, avatar upload, and PDF resume upload with automatic skill detection.
- **Application Pipeline (`/applications`, `/admin`):** Student application tracking with personal notes and withdrawal support, plus an admin console for company CRUD, CSV bulk import, and application status reviews.
- **Skill Trends & Interactive Roadmaps (`/skill-trends`, `/learning-paths`, `/dashboard`):** Demand vs. student supply charts across engineering & industry domains, 15 curated learning paths with step-by-step progress persistence, and multi-theme glassmorphism UI.

## Run Locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python seed_data.py
python seed_advanced.py
flask --app main train-ai
python run.py
```

Open <http://localhost:5001>. (`run.py` defaults to port `5001` to avoid macOS AirPlay Receiver on `5000`; override with `PORT=5002 python run.py`.)

* Demo Student login (after `python seed_advanced.py`): `rahul.sharma@vtu.ac.in` / `demo123` (or click **Quick Demo Student Sign-In**).
* Admin login: configure `ADMIN_EMAIL` and `ADMIN_PASSWORD` in `.env` (never commit `.env`), then sign in through `/login`.

## Run Tests

```bash
.venv/bin/python -m unittest discover -s tests -v
```

## Deployments

### Full-Stack Hosting on Render (`render.yaml`)

1. Push this repository to GitHub.
2. In Render, choose **New → Blueprint** and connect the repository.
3. Render automatically runs `python seed_data.py && python seed_advanced.py && gunicorn --bind 0.0.0.0:$PORT main:app`.
4. Set `ADMIN_PASSWORD` in Render's environment form. Note that Render's free tier sleeps after inactivity and local SQLite storage resets across deploys; connect a persistent PostgreSQL `DATABASE_URL` for durable production data.

### Web Portal on GitHub Pages (`docs/` + `.github/workflows/deploy-pages.yml`)

The `docs/` directory serves the complete interactive SkillZen AI frontend (Home, Student/Admin Login, Student Dashboard, 4-Step Multi-Domain Matcher, What-If Simulator, Learning Paths, Skill Trends, Analytics, and Admin Console) backed by browser persistence, deployed automatically via `.github/workflows/deploy-pages.yml`.
