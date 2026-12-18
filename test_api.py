import os
import tempfile
import unittest

import database
from app import app


class TestAppAPI(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.created_session_ids = []

    def tearDown(self):
        for sid in self.created_session_ids:
            self.client.delete(f"/api/history/{sid}")

    def test_index_route(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"SpeakSmart", response.data)
        self.assertIn(b"AI Mock Interviewer", response.data)

    def test_prompts_api(self):
        response = self.client.get("/api/prompts")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "success")
        self.assertGreater(len(data["scenarios"]), 0)

    def test_analyze_and_history_flow(self):
        payload = {
            "text": "Um, hello everyone. I am basically very happy to discuss about this project because he do not know it.",
            "duration_seconds": 15,
            "scenario": "Self Introduction in a Job Interview",
            "student_name": "Test Student"
        }
        response = self.client.post("/api/analyze", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "success")
        eval_data = data["data"]
        self.assertIn("overall_score", eval_data)
        self.assertIn("rewritten_text", eval_data)
        self.assertIn("confidence", eval_data)
        self.assertIn("annotated_segments", eval_data)

        sid = eval_data.get("session_id")
        self.assertIsNotNone(sid)
        self.created_session_ids.append(sid)

        hist_res = self.client.get("/api/history?limit=10")
        self.assertEqual(hist_res.status_code, 200)
        hist_data = hist_res.get_json()
        self.assertEqual(hist_data["status"], "success")
        self.assertTrue(any(s["id"] == sid for s in hist_data["sessions"]))

        csv_res = self.client.get("/api/export/csv")
        self.assertEqual(csv_res.status_code, 200)
        self.assertIn(b"Test Student", csv_res.data)

    def test_interview_endpoints(self):
        start_res = self.client.post("/api/interview/start", json={"track_id": "technical_viva", "count": 3})
        self.assertEqual(start_res.status_code, 200)
        track = start_res.get_json()["track"]
        self.assertEqual(len(track["questions"]), 3)

        q0 = track["questions"][0]
        ans_res = self.client.post(
            "/api/interview/answer",
            json={
                "track_id": "technical_viva",
                "question": q0["question"],
                "keywords": q0["keywords"],
                "answer": "Our automated solution solves the manual checking problem for users by providing instant feedback.",
                "duration_seconds": 12,
                "student_name": "Test Candidate"
            }
        )
        self.assertEqual(ans_res.status_code, 200)
        ans_data = ans_res.get_json()["data"]
        self.assertIn("interview_score", ans_data)
        self.assertIn("follow_up_question", ans_data)

        # Clean up the auto-saved interview answer row from history
        hist_res = self.client.get("/api/history?limit=5").get_json()
        for s in hist_res["sessions"]:
            if s["student_name"] == "Test Candidate":
                self.created_session_ids.append(s["id"])

    def test_vocab_endpoints(self):
        bank_res = self.client.get("/api/vocab/bank")
        self.assertEqual(bank_res.status_code, 200)
        self.assertGreater(len(bank_res.get_json()["items"]), 5)

        quiz_res = self.client.get("/api/vocab/quiz?count=4")
        self.assertEqual(quiz_res.status_code, 200)
        self.assertEqual(len(quiz_res.get_json()["questions"]), 4)

    def test_isolated_sqlite_module(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_db = os.path.join(tmpdir, "test.db")
            database.init_db(db_path=tmp_db)
            row_id = database.save_session(
                {
                    "scenario": "Unit Test",
                    "original_text": "Hello world.",
                    "rewritten_text": "Hello world.",
                    "overall_score": 88.5,
                    "grade": "A",
                    "scores": {"grammar": 90, "vocabulary": 85, "filler_control": 100, "fluency": 80},
                    "confidence": {"score": 82, "label": "Balanced"},
                    "metrics": {"word_count": 2, "total_fillers": 0, "wpm": 135, "readability": 80},
                },
                student_name="IsolatedUser",
                db_path=tmp_db,
            )
            self.assertGreater(row_id, 0)
            summary = database.get_analytics_summary(db_path=tmp_db)
            self.assertEqual(summary["total_sessions"], 1)
            self.assertEqual(summary["best_score"], 88.5)
            prog = database.record_vocab_attempt("Articulate", True, db_path=tmp_db)
            self.assertEqual(prog["correct_count"], 1)


if __name__ == "__main__":
    unittest.main()
