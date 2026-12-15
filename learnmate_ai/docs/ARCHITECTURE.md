# Architecture

## Current prototype

```text
Browser
  └── Streamlit UI
        ├── Local demo sign-in (PBKDF2 password hashes)
        ├── Role-specific workspaces
        └── core/services.py
              ├── lexical retrieval over approved course documents
              ├── optional server-side OpenAI-compatible answer drafting
              ├── abstention and trainer escalation
              ├── learner assignment submission
              └── trainer-only feedback draft / publication
                    └── core/database.py → SQLite
                          ├── users and learner records
                          ├── attendance and assignments
                          ├── submissions and questions
                          ├── versioned course documents
                          └── audit log
```

## AI request path

1. Token-overlap retrieval ranks only approved course documents.
2. If no document passes the minimum evidence threshold, the service abstains and creates a trainer-review question.
3. If evidence exists and `OPENAI_API_KEY` is configured, the backend sends the question and retrieved excerpts to an OpenAI-compatible chat-completions endpoint. The browser never receives the API key.
4. If the provider is not configured or the call fails, the service returns retrieved approved-source excerpts.
5. The response records source titles, modules and versions.

This is a prototype RAG pattern, not embedding/vector retrieval. The LLM path requires live evaluation before use.

## Authorization boundaries

- The learner demo identity is linked to a fixed learner record.
- Learner navigation exposes only the learner workspace.
- Trainer review functions require the Trainer role in the service layer.
- Administrator navigation is operational/read-only for feedback publication.
- These controls are suitable for a local demonstration only. Production needs a backend API, managed identity, server-side batch authorization and secure sessions.

## Production architecture proposed in the assessment

- Responsive frontend for trainer dashboard, learner workspace and review queues.
- Python FastAPI or equivalent backend for identity, roles, batches, attendance, assignments, feedback, notifications and audit events.
- PostgreSQL for structured records and private object storage for curriculum files.
- LLM + embeddings + vector search for RAG, with citations, abstention and output checks.
- Secret management, monitoring, backups, retention and incident visibility.
