"""Local tests. Run: python -m unittest -v"""

import base64
import json
import pathlib
import unittest

import lambda_function as fn

EVENTS = pathlib.Path(__file__).parent / "events"


def load(name):
    return json.loads((EVENTS / name).read_text(encoding="utf-8"))


def call(event):
    response = fn.lambda_handler(event, None)
    return response["statusCode"], json.loads(response["body"])


class ValidInput(unittest.TestCase):
    def test_valid_event(self):
        status, body = call(load("valid.json"))
        self.assertEqual(status, 200)
        # (3*8.5 + 3*7.0 + 2*9.0 + 2*4.5) / 10 = 73.5 / 10
        self.assertEqual(body["weighted_average"], 7.35)
        self.assertEqual(body["total_credits"], 10)
        self.assertEqual(body["classification"], "Good")
        self.assertEqual(body["failed_courses"], ["Statistics"])

    def test_http_body(self):
        status, body = call({"body": json.dumps(load("valid.json"))})
        self.assertEqual((status, body["weighted_average"]), (200, 7.35))

    def test_base64_http_body(self):
        raw = base64.b64encode(json.dumps(load("valid.json")).encode()).decode()
        status, body = call({"body": raw, "isBase64Encoded": True})
        self.assertEqual((status, body["weighted_average"]), (200, 7.35))

    def test_classification_boundaries(self):
        cases = {10: "Excellent", 9: "Excellent", 8.99: "Very good", 8: "Very good",
                 7: "Good", 5: "Average", 4.99: "Below average", 0: "Below average"}
        for score, label in cases.items():
            with self.subTest(score=score):
                event = {"student_id": "S1",
                         "courses": [{"name": "A", "credits": 3, "score": score}]}
                self.assertEqual(call(event)[1]["classification"], label)


class InvalidInput(unittest.TestCase):
    def assert_rejected(self, event, fragment):
        status, body = call(event)
        self.assertEqual(status, 400)
        self.assertIn(fragment, body["error"])

    def test_score_out_of_range(self):
        self.assert_rejected(load("invalid_score.json"), "courses[0].score")

    def test_missing_courses(self):
        self.assert_rejected(load("missing_courses.json"), "'courses'")

    def test_missing_student_id(self):
        self.assert_rejected({"courses": []}, "'student_id'")

    def test_malformed_http_body(self):
        self.assert_rejected({"body": "{not json"}, "not valid JSON")

    def test_non_object_event(self):
        self.assert_rejected([1, 2, 3], "JSON object")

    def test_zero_credits(self):
        self.assert_rejected(
            {"student_id": "S1", "courses": [{"name": "A", "credits": 0, "score": 5}]},
            "credits")

    def test_boolean_score(self):
        self.assert_rejected(
            {"student_id": "S1", "courses": [{"name": "A", "credits": 3, "score": True}]},
            "score")


class Logging(unittest.TestCase):
    def test_log_has_no_student_data(self):
        with self.assertLogs(level="INFO") as captured:
            call(load("valid.json"))
        entry = json.loads(captured.records[0].getMessage())
        self.assertEqual(entry["message"], "processed")
        self.assertNotIn("SV001", captured.records[0].getMessage())


if __name__ == "__main__":
    unittest.main()
