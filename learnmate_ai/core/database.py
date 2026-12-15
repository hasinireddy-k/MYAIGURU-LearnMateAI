from __future__ import annotations
import sqlite3
import hashlib
import secrets
from pathlib import Path
from datetime import datetime, date, timedelta

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "learnmate.db"

def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, display_name TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('Trainer','Learner','Administrator')),
            learner_id INTEGER REFERENCES learners(id), password_hash TEXT NOT NULL,
            password_salt TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS learners (
            id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
            batch TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY, learner_id INTEGER NOT NULL REFERENCES learners(id),
            session_date TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('Present','Absent','Late')),
            UNIQUE(learner_id, session_date)
        );
        CREATE TABLE IF NOT EXISTS assignments (
            id INTEGER PRIMARY KEY, title TEXT NOT NULL, module TEXT NOT NULL,
            due_date TEXT NOT NULL, rubric TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY, learner_id INTEGER NOT NULL REFERENCES learners(id),
            assignment_id INTEGER NOT NULL REFERENCES assignments(id), content TEXT NOT NULL,
            submitted_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Submitted',
            ai_draft TEXT, trainer_feedback TEXT, approved_by TEXT, approved_at TEXT,
            UNIQUE(learner_id, assignment_id)
        );
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY, learner_id INTEGER REFERENCES learners(id),
            question TEXT NOT NULL, answer TEXT, sources TEXT, status TEXT NOT NULL DEFAULT 'Open',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY, actor TEXT NOT NULL, action TEXT NOT NULL,
            entity_type TEXT NOT NULL, entity_id INTEGER, details TEXT, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS course_documents (
            id INTEGER PRIMARY KEY, title TEXT NOT NULL, module TEXT NOT NULL,
            content TEXT NOT NULL, version INTEGER NOT NULL DEFAULT 1,
            approved INTEGER NOT NULL DEFAULT 1
        );
        """)
        if db.execute("SELECT COUNT(*) FROM learners").fetchone()[0] == 0:
            names = ["Aisha Khan", "Rahul Verma", "Meera Nair", "Arjun Rao", "Sana Ali", "Kiran Reddy", "Nisha Patel", "Dev Shah", "Ananya Das", "Rohan Iyer", "Ishita Roy", "Kabir Joshi"]
            for i in range(120):
                name = names[i % len(names)] if i < len(names) else f"Learner {i+1:03d}"
                db.execute("INSERT INTO learners(name,email,batch) VALUES(?,?,?)", (name, f"learner{i+1:03d}@demo.learnmate.ai", f"Batch {chr(65+i%4)}"))
            for i in range(4):
                db.execute("INSERT INTO assignments(title,module,due_date,rubric) VALUES(?,?,?,?)", (
                    ["AI Foundations Reflection", "Python Basics Exercise", "Responsible AI Case Study", "Mini Project Proposal"][i],
                    ["Introduction to AI", "Python Basics", "AI Ethics", "Applied AI"][i],
                    (date.today()+timedelta(days=7+i*3)).isoformat(),
                    "Concept accuracy: 40%; explanation and reasoning: 30%; examples: 20%; clarity: 10%. Provide constructive, specific comments. Do not assign a grade automatically."
                ))
            learners = db.execute("SELECT id FROM learners").fetchall()
            for day in range(1, 6):
                d = (date.today()-timedelta(days=day)).isoformat()
                for row in learners:
                    n = row["id"] + day
                    status = "Present" if n % 100 < 78 else ("Late" if n % 100 < 82 else "Absent")
                    db.execute("INSERT OR IGNORE INTO attendance(learner_id,session_date,status) VALUES(?,?,?)", (row["id"], d, status))
            for learner_id, assignment_id, content in [(1,1,"AI helps computers perform tasks that normally need human intelligence. One example is image recognition."),(2,2,"A Python variable stores a value. Lists can store multiple values and loops repeat instructions."),(3,3,"Responsible AI should be fair, transparent and protect user privacy.")]:
                db.execute("INSERT OR IGNORE INTO submissions(learner_id,assignment_id,content,submitted_at) VALUES(?,?,?,?)", (learner_id, assignment_id, content, datetime.now().isoformat(timespec="minutes")))
        if db.execute("SELECT COUNT(*) FROM course_documents").fetchone()[0] == 0:
            docs = [
                ("Introduction to Artificial Intelligence", "Module 1", "Artificial intelligence (AI) is the field of building computer systems that perform tasks commonly associated with human intelligence. Examples include recognizing images, understanding language, recommending content and supporting decisions. Machine learning is a subset of AI in which systems learn patterns from data. A model is trained using examples and evaluated on data it has not seen before. Accuracy alone may not describe whether a model is fair or useful."),
                ("Overfitting and Model Evaluation", "Module 2", "Overfitting happens when a machine-learning model learns the training examples too closely, including noise, and performs poorly on new data. A common way to detect it is to compare training performance with validation performance. A large gap can be a warning sign. Possible responses include collecting more representative data, using regularization, simplifying the model, or applying cross-validation. A validation set is used during model development; a separate test set is reserved for final evaluation."),
                ("Python Fundamentals", "Module 3", "A Python variable is a name that refers to a value. Common built-in data types include integers, floating-point numbers, strings, booleans, lists, tuples and dictionaries. A list is an ordered, mutable collection. A for loop repeats a block for items in an iterable. A function groups reusable instructions and can accept parameters and return a result. Indentation defines code blocks in Python."),
                ("Responsible and Ethical AI", "Module 4", "Responsible AI considers fairness, accountability, transparency, privacy, safety and reliability. Training data can reflect historical bias, so teams should evaluate performance across relevant groups and document limitations. Personal data should be collected only for a clear purpose, protected with appropriate access controls and retained only as long as necessary. Human oversight is important when AI outputs may affect people. AI systems should communicate uncertainty and provide a route to human review."),
                ("Data Preparation", "Module 5", "Data preparation includes understanding the dataset, handling missing values, checking duplicates, correcting inconsistent formats and identifying outliers. Data should be split into training, validation and test sets before model evaluation. Preprocessing steps such as scaling should be fitted on training data only to avoid data leakage. The selected method depends on the meaning, quality and intended use of the data.")
            ]
            db.executemany("INSERT INTO course_documents(title,module,content) VALUES(?,?,?)", docs)
        demo_users = [
            ("trainer@demo.learnmate.ai", "Demo Trainer", "Trainer", None, "Trainer@123"),
            ("learner001@demo.learnmate.ai", "Aisha Khan", "Learner", 1, "Learner@123"),
            ("admin@demo.learnmate.ai", "Program Admin", "Administrator", None, "Admin@123"),
        ]
        for email, name, role, learner_id, password in demo_users:
            if not db.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
                salt = secrets.token_hex(16)
                digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 240000).hex()
                db.execute("INSERT INTO users(email,display_name,role,learner_id,password_hash,password_salt) VALUES(?,?,?,?,?,?)",
                           (email, name, role, learner_id, digest, salt))
        db.commit()

def audit(actor, action, entity_type, entity_id=None, details=""):
    with connect() as db:
        db.execute("INSERT INTO audit_log(actor,action,entity_type,entity_id,details,created_at) VALUES(?,?,?,?,?,?)",
                   (actor, action, entity_type, entity_id, details, datetime.now().isoformat(timespec="seconds")))
        db.commit()
