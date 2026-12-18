import unittest
from nlp_engine import NLPEngine, generate_vocab_quiz


class TestNLPEngine(unittest.TestCase):
    def setUp(self):
        self.engine = NLPEngine()

    def test_filler_detection(self):
        sample = "Um, I basically think this is, like, you know, a very good idea."
        res = self.engine.analyze_fillers(sample)
        self.assertGreaterEqual(res["total_fillers"], 4)
        self.assertIn("um", res["filler_counts"])
        self.assertIn("basically", res["filler_counts"])
        self.assertIn("like", res["filler_counts"])
        self.assertIn("you know", res["filler_counts"])

    def test_grammar_and_passive_detection(self):
        sample = "Please revert back and discuss about the problem because he do not have it. The app was built by us."
        res = self.engine.analyze_grammar(sample)
        self.assertGreaterEqual(res["total_issues"], 3)
        categories = [issue["category"] for issue in res["issues"]]
        self.assertIn("Redundancy", categories)
        self.assertIn("Preposition Misuse", categories)
        self.assertIn("Subject-Verb Agreement", categories)
        self.assertGreaterEqual(res["passive_count"], 1)

    def test_vocabulary_suggestions(self):
        sample = "This is a very good project to help people solve a big problem."
        res = self.engine.analyze_vocabulary(sample)
        self.assertGreater(res["total_suggestions"], 0)
        originals = [s["original"].lower() for s in res["suggestions"]]
        self.assertTrue(any("very good" in o or "help" in o or "problem" in o for o in originals))

    def test_confidence_and_pro_rewrite(self):
        sample = "Um, maybe i guess myself Alex will discuss about a very good project."
        eval_res = self.engine.full_evaluation(sample, duration_seconds=10.0, scenario_title="Self Intro")
        self.assertIn("confidence", eval_res)
        self.assertLess(eval_res["confidence"]["score"], 76.0)
        self.assertIn("rewritten_text", eval_res)
        rewritten_lower = eval_res["rewritten_text"].lower()
        self.assertNotIn("um", rewritten_lower.split())
        self.assertNotIn("discuss about", rewritten_lower)
        self.assertIn("my name is alex", rewritten_lower)
        self.assertGreater(len(eval_res["annotated_segments"]), 0)

    def test_vocab_quiz_generator(self):
        quiz = generate_vocab_quiz(count=5)
        self.assertEqual(len(quiz), 5)
        for q in quiz:
            self.assertIn(q["answer"], q["choices"])
            self.assertEqual(len(q["choices"]), 4)


if __name__ == "__main__":
    unittest.main()
