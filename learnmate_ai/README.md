# MYAIGURU — LearnMate AI

**A trainer-first learning delivery prototype** built for the S3K Internship 2026 Round 1 case study.

## Features
- Role-specific demo sign-in for trainer, learner and administrator. Passwords use salted PBKDF2 hashes.
- Approved-course retrieval for learner Q&A, with abstention and trainer escalation when evidence is weak.
- Optional server-side OpenAI-compatible LLM answer drafting using retrieved approved excerpts.
- Rubric-linked feedback drafts that remain unpublished until a trainer edits and approves them.
- Learner assignment submission, synthetic attendance dashboard, approved course library and audit trail.
- Automated tests for login, learner binding, retrieval, abstention and trainer-only publication.

## Demo accounts

| Role | Email | Password |
|---|---|---|
| Trainer | `trainer@demo.learnmate.ai` | `Trainer@123` |
| Learner | `learner001@demo.learnmate.ai` | `Learner@123` |
| Administrator | `admin@demo.learnmate.ai` | `Admin@123` |

These are public demo credentials. Use synthetic data only and do not expose them on a public production deployment.

## Windows setup
1. Install Python 3.10+.
2. Open this `learnmate_ai` folder in VS Code.
3. In the terminal run:

```powershell
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Open `http://localhost:8501`.

## Optional LLM
Set `OPENAI_API_KEY` in the server environment before starting the app. Optionally set `OPENAI_BASE_URL` and `OPENAI_MODEL`. Never commit real API keys. Without a key, the app shows approved-source excerpts; if provider calls fail, it falls back to those excerpts.

## Tests
```powershell
python -m unittest discover -s tests -v
python -m compileall -q app.py core tests
```

## Limitations
This is an assessment prototype, not production software. Retrieval is lexical token-overlap matching, not embeddings/vector search. SQLite and local demo login are not suitable for multi-user production deployment. Data is synthetic. The LLM path has not been live-tested with a provider key. KPI targets are proposals, not achieved outcomes. See `docs/ARCHITECTURE.md` and `docs/UAT_CHECKLIST.md`.
