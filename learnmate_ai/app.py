from __future__ import annotations
import streamlit as st
import pandas as pd
from core.database import init_db, connect, audit
from core.services import answer_question, make_feedback_draft, approve_feedback, submit_assignment, authenticate

st.set_page_config(page_title="LearnMate AI | MYAIGURU", page_icon="🎓", layout="wide", initial_sidebar_state="expanded")
init_db()
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
html, body, [class*="css"] {font-family:'DM Sans',sans-serif;}
.stApp {background:#f5f7fc;color:#17233d;}
[data-testid="stSidebar"] {background:#101d3a;}
[data-testid="stSidebar"] * {color:#edf3ff !important;}
[data-testid="stSidebar"] .stRadio label {padding:8px 10px;border-radius:9px;}
h1,h2,h3 {font-family:'Manrope',sans-serif;color:#172b50;}
.hero {background:linear-gradient(115deg,#10234a,#1b4385);padding:26px 30px;border-radius:18px;color:white;margin-bottom:18px;box-shadow:0 10px 28px #173b7020;}
.hero h1 {color:white;font-size:30px;margin:0 0 4px 0;}
.hero p {color:#dbe8ff;margin:0;}
.metric {background:white;border:1px solid #e5eaf4;border-radius:14px;padding:17px 18px;box-shadow:0 4px 15px #172b5008;}
.metric .label {font-size:12px;color:#6b7892;font-weight:700;text-transform:uppercase;letter-spacing:.05em;}
.metric .value {font-family:'Manrope';font-size:29px;font-weight:800;color:#172b50;margin-top:3px;}
.metric .hint {font-size:12px;color:#73819a;margin-top:3px;}
.panel {background:white;border:1px solid #e5eaf4;border-radius:14px;padding:18px 20px;margin-bottom:14px;}
.tag {display:inline-block;padding:4px 9px;border-radius:20px;background:#eaf1ff;color:#2856a2;font-size:11px;font-weight:700;}
div.stButton>button {border-radius:9px;font-weight:600;}
footer {visibility:hidden;}
</style>
""", unsafe_allow_html=True)

with connect() as db:
    learners=db.execute("SELECT id,name,batch FROM learners ORDER BY id").fetchall()
    assignments=db.execute("SELECT * FROM assignments ORDER BY id").fetchall()

st.sidebar.markdown("## 🎓 MYAIGURU")
st.sidebar.caption("LEARNMATE AI · LEARNING DELIVERY")
if "user" not in st.session_state:
    st.session_state.user = None

if st.session_state.user is None:
    st.title("Welcome to LearnMate AI")
    st.caption("Sign in to open your role-specific learning workspace.")
    with st.form("login_form"):
        email = st.text_input("Email", placeholder="trainer@demo.learnmate.ai")
        password = st.text_input("Password", type="password")
        login = st.form_submit_button("Sign in", type="primary")
    st.info("Demo accounts are listed in the README. Use synthetic demo records only.")
    if login:
        user = authenticate(email, password)
        if user:
            st.session_state.user = user
            audit(user["email"], "login", "user", user["id"])
            st.rerun()
        else:
            st.error("Email or password is incorrect.")
    st.stop()

user = st.session_state.user
role = user["role"]
learner_id = user["learner_id"]
selected = next((x for x in learners if x["id"] == learner_id), None) if learner_id else None
st.sidebar.markdown(f"**{user['name']}**")
st.sidebar.caption(f"{role} · {user['email']}")
if st.sidebar.button("Sign out"):
    audit(user["email"], "logout", "user", user["id"])
    st.session_state.user = None
    st.session_state.pop("last_answer", None)
    st.rerun()
all_pages = ["Dashboard", "AI Learning Assistant", "Assignments & Feedback", "My Learners", "Course Library", "Audit & Settings"]
allowed_pages = all_pages if role == "Trainer" else (["Dashboard", "AI Learning Assistant", "My Learners", "Course Library", "Audit & Settings"] if role == "Administrator" else ["Dashboard", "AI Learning Assistant", "Assignments & Feedback"])
page = st.sidebar.radio("WORKSPACE", allowed_pages, index=0)
st.sidebar.divider()
st.sidebar.caption("Demo environment · Synthetic learner records")
st.sidebar.caption("Human approval required for all learner-facing feedback.")

def header(title, subtitle):
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>',unsafe_allow_html=True)
def metric(label,value,hint):
    st.markdown(f'<div class="metric"><div class="label">{label}</div><div class="value">{value}</div><div class="hint">{hint}</div></div>',unsafe_allow_html=True)
def dataframe(rows):
    if rows: st.dataframe(pd.DataFrame([dict(r) for r in rows]),use_container_width=True,hide_index=True)

if page=="Dashboard":
    header("Trainer Dashboard" if role=="Trainer" else ("Learner Workspace" if role=="Learner" else "Program Overview"),"A clear view of learning progress, pending work and the next useful action.")
    with connect() as db:
        total=db.execute("SELECT COUNT(*) FROM learners WHERE active=1").fetchone()[0]
        attendance=db.execute("SELECT AVG(CASE WHEN status IN ('Present','Late') THEN 1.0 ELSE 0.0 END)*100 FROM attendance").fetchone()[0] or 0
        pending=db.execute("SELECT COUNT(*) FROM submissions WHERE status!='Published'").fetchone()[0]
        batch=db.execute("SELECT l.batch, ROUND(AVG(CASE WHEN a.status IN ('Present','Late') THEN 100.0 ELSE 0.0 END),1) attendance_rate FROM learners l JOIN attendance a ON a.learner_id=l.id GROUP BY l.batch ORDER BY l.batch").fetchall()
        queue=db.execute("SELECT s.id,l.name,a.title,s.status,s.submitted_at FROM submissions s JOIN learners l ON l.id=s.learner_id JOIN assignments a ON a.id=s.assignment_id WHERE s.status!='Published' ORDER BY s.id DESC LIMIT 6").fetchall()
        if role=="Learner":
            mine=db.execute("SELECT a.title,a.module,a.due_date,COALESCE(s.status,'Not submitted') status FROM assignments a LEFT JOIN submissions s ON s.assignment_id=a.id AND s.learner_id=?",(learner_id,)).fetchall()
    if role=="Learner":
        c1,c2,c3=st.columns(3)
        with c1: metric("My batch",selected["batch"],"Your current learning group")
        with c2: metric("Assignments",len(assignments),"Available course tasks")
        with c3: metric("Pending trainer reviews",sum(1 for x in mine if x["status"]=="Pending trainer review"),"Feedback awaiting review")
        st.subheader("My assignments"); dataframe(mine)
        st.info("Use AI Learning Assistant for approved course questions, or Assignments & Feedback to submit your work.")
    else:
        c1,c2,c3,c4=st.columns(4)
        with c1: metric("Active learners",total,"Across four demo batches")
        with c2: metric("Attendance",f"{attendance:.0f}%","Calculated from synthetic demo records")
        with c3: metric("Pending reviews",pending,"Trainer action required")
        with c4: metric("Course modules",5,"Approved learning documents")
        left,right=st.columns([1.05,1])
        with left:
            st.subheader("Batch overview")
            bdf=pd.DataFrame([dict(x) for x in batch])
            if not bdf.empty: st.bar_chart(bdf.set_index("batch")["attendance_rate"],height=230)
            st.caption("Attendance is calculated from synthetic attendance records.")
        with right:
            st.subheader("AI recommendations · Human review")
            st.markdown('<div class="panel"><span class="tag">REVIEW SUGGESTION</span><h4>Check learners with repeated absences</h4><p>Review attendance context before contacting learners. Do not infer motivation or label individuals.</p></div>',unsafe_allow_html=True)
            st.markdown('<div class="panel"><span class="tag">REVIEW SUGGESTION</span><h4>Clear the feedback queue</h4><p>Generate rubric-linked drafts, verify them and publish only after trainer approval.</p></div>',unsafe_allow_html=True)
        st.subheader("Pending trainer reviews"); dataframe(queue)

elif page=="AI Learning Assistant":
    header("AI Learning Assistant","Ask a course question and receive an answer grounded in approved course material.")
    st.info("Approved-source retrieval runs first. An optional server-side LLM can draft an answer from retrieved excerpts. Weak evidence is escalated.")
    if role=="Learner": st.caption(f"Signed in as: {selected['name']} · {selected['batch']}")
    with st.form("question_form"):
        question=st.text_area("What would you like to understand?",placeholder="Example: What is overfitting and how can we detect it?",height=100)
        ask=st.form_submit_button("Search approved course material",type="primary")
    if ask:
        if not question.strip(): st.warning("Enter a question first.")
        else: st.session_state["last_answer"]=answer_question(question,learner_id)
    if st.session_state.get("last_answer"):
        result=st.session_state["last_answer"]
        st.markdown("### Answer"); st.markdown(result["answer"]); st.caption("Status: "+result["status"])
        if result["sources"]:
            st.markdown("**Sources used**")
            for source in result["sources"]: st.markdown(f"- {source}")
        if result["status"]=="Needs trainer review":
            if st.button("Flag for trainer follow-up"):
                with connect() as db: db.execute("UPDATE questions SET status='Escalated to trainer' WHERE id=?",(result["id"],)); db.commit()
                audit(user["email"],"escalated_question","question",result["id"]); st.success("Question added to trainer follow-up.")
    st.divider(); st.subheader("Approved course modules")
    with connect() as db: docs=db.execute("SELECT title,module,version FROM course_documents WHERE approved=1").fetchall()
    dataframe(docs)

elif page=="Assignments & Feedback":
    header("Assignments & Feedback","Learners submit work. Trainers control feedback publication.")
    if role=="Learner":
        st.subheader("Submit an assignment")
        assignment=st.selectbox("Choose assignment",assignments,format_func=lambda a:f"{a['title']} · due {a['due_date']}")
        with st.form("submit_form"):
            content=st.text_area("Your submission",height=180,placeholder="Write or paste your assignment response...")
            submitted=st.form_submit_button("Submit work",type="primary")
        if submitted:
            try: submit_assignment(learner_id,assignment["id"],content); st.success("Submission saved. Your trainer will review it.")
            except ValueError as e: st.error(str(e))
        with connect() as db: mine=db.execute("SELECT a.title,s.status,s.trainer_feedback,s.approved_at FROM submissions s JOIN assignments a ON a.id=s.assignment_id WHERE s.learner_id=? ORDER BY s.id DESC",(learner_id,)).fetchall()
        st.subheader("My submission status"); dataframe(mine)
        for item in mine:
            if item["trainer_feedback"]: st.markdown(f"**Published feedback — {item['title']}**\n\n{item['trainer_feedback']}")
    else:
        with connect() as db:
            subs=db.execute("SELECT s.id,l.name,l.batch,a.title,a.module,s.status,s.content,s.ai_draft,s.trainer_feedback FROM submissions s JOIN learners l ON l.id=s.learner_id JOIN assignments a ON a.id=s.assignment_id ORDER BY s.id DESC").fetchall()
        st.subheader("Trainer review queue")
        if not subs: st.info("No submissions yet.")
        for s in subs:
            with st.expander(f"#{s['id']} · {s['name']} · {s['title']} · {s['status']}",expanded=s["status"]!="Published"):
                st.caption(f"{s['batch']} · {s['module']}"); st.markdown("**Learner submission**"); st.write(s["content"])
                if s["status"]!="Published":
                    if st.button("Generate rubric-linked draft",key=f"draft{s['id']}"):
                        make_feedback_draft(s["id"],user["name"],role); st.success("Draft generated; not visible to learner."); st.rerun()
                    if s["ai_draft"]:
                        st.markdown("**AI draft — not published**")
                        edited=st.text_area("Review and edit before publishing",value=s["ai_draft"],height=220,key=f"edit{s['id']}")
                        if st.button("Approve and publish feedback",type="primary",key=f"approve{s['id']}"):
                            try: approve_feedback(s["id"],edited,user["name"],role); st.success("Feedback published with trainer approval."); st.rerun()
                            except ValueError as e: st.error(str(e))
                else: st.success(f"Published by trainer. {s['trainer_feedback']}")

elif page=="My Learners":
    header("Learners & Batch Insights","Use operational signals to decide where supportive human follow-up may help.")
    if role=="Learner": st.warning("This workspace is available to trainers and administrators.")
    else:
        with connect() as db:
            roster=db.execute("SELECT id,name,email,batch,active FROM learners ORDER BY batch,name").fetchall()
            questions=db.execute("SELECT q.id,l.name,q.question,q.status,q.created_at FROM questions q LEFT JOIN learners l ON l.id=q.learner_id ORDER BY q.id DESC LIMIT 20").fetchall()
        c1,c2=st.columns(2)
        with c1: st.subheader("Learner directory"); dataframe(roster)
        with c2: st.subheader("Questions needing attention"); dataframe(questions)
        st.caption("All learner and batch records are synthetic demonstration data.")

elif page=="Course Library":
    header("Approved Course Library","Only approved documents are searchable by the learner assistant.")
    with connect() as db: docs=db.execute("SELECT * FROM course_documents ORDER BY id").fetchall()
    for d in docs:
        with st.expander(f"{d['module']} · {d['title']} · v{d['version']}"):
            st.write(d["content"]); st.caption("Approved for learner retrieval" if d["approved"] else "Not approved")
    if role!="Learner":
        st.subheader("Add course material")
        with st.form("add_doc"):
            title=st.text_input("Document title"); module=st.text_input("Module name"); body=st.text_area("Approved content",height=140)
            ok=st.checkbox("I confirm this material is approved for learner use")
            add=st.form_submit_button("Add to course library")
        if add:
            if not title.strip() or not module.strip() or not body.strip(): st.error("Complete all fields.")
            elif not ok: st.warning("Approval confirmation is required before adding material.")
            else:
                with connect() as db: cur=db.execute("INSERT INTO course_documents(title,module,content,version,approved) VALUES(?,?,?,1,1)",(title.strip(),module.strip(),body.strip())); docid=cur.lastrowid; db.commit()
                audit(user["email"],"added_approved_course_document","course_document",docid); st.success("Approved course material added."); st.rerun()

elif page=="Audit & Settings":
    header("Governance & Audit","Traceable actions, access boundaries and operational controls.")
    st.subheader("Non-negotiable safeguards")
    st.markdown("- AI answers are limited to approved course documents and show source references.\n- Weak evidence results in abstention and trainer escalation.\n- AI feedback remains a draft until an authorized trainer approves it.\n- Learners see only their own submissions and published feedback in this local demo.\n- Demo authentication is not production authentication.\n- Use synthetic data until privacy, retention and deletion controls are defined.")
    with connect() as db: logs=db.execute("SELECT actor,action,entity_type,entity_id,details,created_at FROM audit_log ORDER BY id DESC LIMIT 100").fetchall()
    st.subheader("Recent audit events"); dataframe(logs)
    st.subheader("Pilot KPI definitions")
    st.markdown("| KPI | Case baseline | Proposed pilot target |\n|---|---:|---:|\n| Attendance | 78% | 85%+ |\n| On-time submissions | 62% | 75%+ |\n| Average feedback time | 4 days | 2 days or less |")
    st.caption("Targets are assessment proposals, not measured outcomes.")

st.markdown("<div style='text-align:center;color:#8b96aa;font-size:11px;padding:26px 0 8px'>MYAIGURU · LearnMate AI · Assessment prototype · Synthetic demonstration data</div>",unsafe_allow_html=True)
