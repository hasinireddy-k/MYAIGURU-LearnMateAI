# MYAIGURU — LearnMate AI

A trainer-first learning delivery prototype created for the **S3K Internship 2026 Round 1** case study.

LearnMate AI brings together approved-course Q&A, trainer-reviewed assignment feedback and batch-level learning signals while keeping educational decisions with human trainers.

## Project

The runnable Streamlit prototype and its source code are in **[`learnmate_ai/`](learnmate_ai/)**.

### Core workflows
- **Grounded learner support:** retrieve only approved course material, show source references and abstain when evidence is weak.
- **Trainer-reviewed feedback:** prepare rubric-linked drafts, allow trainer edits and require trainer approval before publication.
- **Batch insights:** show attendance calculated from synthetic demo records, with human-reviewed follow-up suggestions.
- **Governance:** role-specific demo workspaces, audit events and explicit prototype limitations.

## Run locally (Windows)

Open the `learnmate_ai` folder in VS Code and run:

```powershell
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Then open `http://localhost:8501`.

## Demo credentials

See the project [README](learnmate_ai/README.md) for trainer, learner and administrator demo accounts.

## Tests

From inside `learnmate_ai`:

```powershell
python -m unittest discover -s tests -v
python -m compileall -q app.py core tests
```

## Important scope note

This is an **assessment prototype**, not a production MYAIGURU platform. It uses SQLite, local demo authentication, synthetic learner data and lexical retrieval (not embedding-based vector search). The optional LLM path requires a provider key and has not been live-tested. Production identity, authorization, PostgreSQL, private storage, privacy controls and evaluation remain future work.

See [Architecture](learnmate_ai/docs/ARCHITECTURE.md), [UAT checklist](learnmate_ai/docs/UAT_CHECKLIST.md) and [test results](learnmate_ai/TEST_RESULTS.md).
