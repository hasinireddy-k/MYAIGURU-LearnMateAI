from __future__ import annotations
import re
from datetime import datetime
from .database import connect, audit

STOP = {"what","when","where","which","with","from","that","this","does","have","your","about","into","there","their","then","than","them","they","will","would","could","should","explain","tell","give","please","help","define","how","why","the","and","for","are","was","were","can","you","is","a","an","of","to","in","on","or","it"}

def tokens(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2 and w not in STOP}

def retrieve(question, limit=3):
    q = tokens(question)
    if not q: return []
    with connect() as db:
        docs = db.execute("SELECT id,title,module,content,version FROM course_documents WHERE approved=1").fetchall()
    ranked=[]
    for d in docs:
        words=tokens(d["title"]+" "+d["module"]+" "+d["content"])
        overlap=len(q & words); score=overlap/max(len(q),1)
        if overlap: ranked.append((score,d))
    ranked.sort(key=lambda x:x[0], reverse=True)
    return [(score,dict(d)) for score,d in ranked[:limit]]

def answer_question(question, learner_id=None):
    matches=retrieve(question)
    if not matches or matches[0][0] < 0.12:
        answer="I couldn't verify this from the currently approved course materials. I don't want to guess. You can send this question to your trainer for a reliable answer."
        sources=[]; status="Needs trainer review"
    else:
        best=matches[:2]
        excerpts=[f"**{d['title']} ({d['module']})**\n{d['content'][:620]}" for score,d in best]
        generated = llm_answer(question, best)
        answer = generated or ("Here is what the approved course material says:\n\n"+"\n\n".join(excerpts)+"\n\nAsk your trainer for a worked example or clarification.")
        sources=[f"{d['title']} — {d['module']} (v{d['version']})" for _,d in best]
        status="Answered with grounded LLM + approved sources" if generated else "Answered from approved material (local retrieval mode)"
    with connect() as db:
        cur=db.execute("INSERT INTO questions(learner_id,question,answer,sources,status,created_at) VALUES(?,?,?,?,?,?)",
                       (learner_id,question,answer,"; ".join(sources),status,datetime.now().isoformat(timespec="seconds")))
        qid=cur.lastrowid; db.commit()
    audit(f"learner:{learner_id or 'demo'}","asked_question","question",qid,status)
    return {"id":qid,"answer":answer,"sources":sources,"status":status}

def make_feedback_draft(submission_id, trainer, role):
    if role != "Trainer": raise PermissionError("Only an authenticated trainer can create feedback drafts")
    with connect() as db:
        row=db.execute("""SELECT s.content,a.title,a.rubric,a.module,l.name FROM submissions s
        JOIN assignments a ON a.id=s.assignment_id JOIN learners l ON l.id=s.learner_id WHERE s.id=?""",(submission_id,)).fetchone()
    if not row: raise ValueError("Submission not found")
    content=row["content"].strip()
    draft=(f"Draft for trainer review — {row['title']} ({row['module']})\n\n"
           f"What is present: Your submission addresses the topic and includes this work: {content[:420]}\n\n"
           "Suggested review against the rubric:\n"
           "• Concept accuracy (40%): Verify each factual statement against the course material.\n"
           "• Explanation and reasoning (30%): Check whether the steps and reasoning are clearly explained.\n"
           "• Examples (20%): Check whether examples are relevant and correctly applied.\n"
           "• Clarity (10%): Check structure, language and readability.\n\n"
           "Suggested next step: Add one specific strength and one actionable improvement based on the submitted work.\n\n"
           "Trainer note: This is an AI-assisted draft, not a grade. Verify it, edit it and approve it before publication.")
    with connect() as db:
        db.execute("UPDATE submissions SET ai_draft=?,status='Pending trainer review' WHERE id=?",(draft,submission_id)); db.commit()
    audit(f"trainer:{trainer}","generated_feedback_draft","submission",submission_id,"Draft only; not published")
    return draft

def approve_feedback(submission_id, feedback, trainer, role):
    if role != "Trainer": raise PermissionError("Only an authenticated trainer can approve and publish feedback")
    if not feedback.strip(): raise ValueError("Feedback cannot be empty")
    with connect() as db:
        row=db.execute("SELECT id FROM submissions WHERE id=?",(submission_id,)).fetchone()
        if not row: raise ValueError("Submission not found")
        db.execute("UPDATE submissions SET trainer_feedback=?,status='Published',approved_by=?,approved_at=? WHERE id=?",
                   (feedback.strip(),trainer,datetime.now().isoformat(timespec="seconds"),submission_id))
        db.commit()
    audit(f"trainer:{trainer}","approved_and_published_feedback","submission",submission_id,"Human approval recorded")

def submit_assignment(learner_id, assignment_id, content):
    if not content.strip(): raise ValueError("Submission cannot be empty")
    with connect() as db:
        db.execute("INSERT INTO submissions(learner_id,assignment_id,content,submitted_at) VALUES(?,?,?,?) "
                   "ON CONFLICT(learner_id,assignment_id) DO UPDATE SET content=excluded.content,submitted_at=excluded.submitted_at,status='Submitted',ai_draft=NULL,trainer_feedback=NULL,approved_by=NULL,approved_at=NULL",
                   (learner_id,assignment_id,content.strip(),datetime.now().isoformat(timespec="minutes")))
        row=db.execute("SELECT id FROM submissions WHERE learner_id=? AND assignment_id=?",(learner_id,assignment_id)).fetchone(); db.commit()
    audit(f"learner:{learner_id}","submitted_assignment","submission",row["id"])
    return row["id"]

def authenticate(email, password):
    import hashlib, hmac
    with connect() as db:
        user = db.execute("SELECT * FROM users WHERE lower(email)=lower(?) AND active=1", (email.strip(),)).fetchone()
    if not user: return None
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(user["password_salt"]), 240000).hex()
    if not hmac.compare_digest(candidate, user["password_hash"]): return None
    return {"id": user["id"], "email": user["email"], "name": user["display_name"], "role": user["role"], "learner_id": user["learner_id"]}

def llm_answer(question, sources):
    import json, os
    from urllib.request import Request, urlopen
    from urllib.error import URLError, HTTPError
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key: return None
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    context = "\n\n".join(f"[{d['title']} | {d['module']} | v{d['version']}]\n{d['content']}" for _, d in sources)
    payload = {"model": model, "temperature": 0.1, "messages": [
        {"role": "system", "content": "You are LearnMate AI. Answer only from the supplied approved course excerpts. If the excerpts do not contain enough evidence, say you cannot verify the answer. Do not invent facts. Do not provide a grade or make decisions about a learner. Keep the explanation clear and educational."},
        {"role": "user", "content": f"Question: {question}\n\nApproved course excerpts:\n{context}"}
    ]}
    request = Request(f"{base_url}/chat/completions", data=json.dumps(payload).encode(),
                      headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(request, timeout=25) as response: result = json.loads(response.read().decode())
        return result["choices"][0]["message"]["content"].strip()
    except (URLError, HTTPError, TimeoutError, KeyError, IndexError, ValueError): return None
