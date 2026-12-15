import unittest
import tempfile
from pathlib import Path
from core import database
from core.services import retrieve, answer_question, make_feedback_draft, approve_feedback, authenticate

class LearnMateServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = database.DB_PATH
        cls.temp = tempfile.TemporaryDirectory()
        database.DB_PATH = Path(cls.temp.name) / "test.db"
        database.init_db()

    @classmethod
    def tearDownClass(cls):
        database.DB_PATH = cls.original
        cls.temp.cleanup()

    def test_retrieval_returns_approved_course_source(self):
        matches = retrieve("What is overfitting in machine learning?")
        self.assertTrue(matches)
        self.assertIn("Overfitting", matches[0][1]["title"])

    def test_unknown_question_abstains(self):
        result = answer_question("Explain quantum chromodynamics and black holes")
        self.assertEqual(result["status"], "Needs trainer review")
        self.assertIn("couldn't verify", result["answer"])

    def test_feedback_is_draft_until_human_approval(self):
        with database.connect() as db:
            submission_id = db.execute("SELECT id FROM submissions ORDER BY id LIMIT 1").fetchone()[0]
        draft = make_feedback_draft(submission_id, "Test Trainer", "Trainer")
        self.assertIn("Draft for trainer review", draft)
        with database.connect() as db:
            self.assertEqual(db.execute("SELECT status FROM submissions WHERE id=?", (submission_id,)).fetchone()[0], "Pending trainer review")
        approve_feedback(submission_id, "Good start. Please add a relevant example.", "Test Trainer", "Trainer")
        with database.connect() as db:
            row = db.execute("SELECT status,approved_by,trainer_feedback FROM submissions WHERE id=?", (submission_id,)).fetchone()
        self.assertEqual(row["status"], "Published")
        self.assertEqual(row["approved_by"], "Test Trainer")
        self.assertIn("Good start", row["trainer_feedback"])

    def test_non_trainer_cannot_publish_feedback(self):
        with database.connect() as db:
            submission_id = db.execute("SELECT id FROM submissions ORDER BY id LIMIT 1").fetchone()[0]
        with self.assertRaises(PermissionError):
            approve_feedback(submission_id, "Not allowed", "Aisha Khan", "Learner")

    def test_demo_login_checks_password_hash(self):
        user = authenticate("trainer@demo.learnmate.ai", "Trainer@123")
        self.assertIsNotNone(user)
        self.assertEqual(user["role"], "Trainer")
        self.assertIsNone(authenticate("trainer@demo.learnmate.ai", "wrong-password"))

    def test_learner_login_is_bound_to_one_learner_record(self):
        user = authenticate("learner001@demo.learnmate.ai", "Learner@123")
        self.assertEqual(user["role"], "Learner")
        self.assertEqual(user["learner_id"], 1)

if __name__ == "__main__":
    unittest.main()
