
import unittest

from app.ai.response_parser import AIResponseParser


class TestAIResponseParser(unittest.TestCase):

    def setUp(self):
        self.parser = AIResponseParser()

    def valid_response(self):
        return """
        {
            "status": "ready",
            "task_summary": "Build a Java application",
            "clarification_question": null,
            "steps": [
                {
                    "id": 1,
                    "description": "Create project structure",
                    "action": "Create the necessary project folders",
                    "risk": "low",
                    "expected_result": "Project folders exist"
                },
                {
                    "id": 2,
                    "description": "Implement backend",
                    "action": "Create backend components",
                    "risk": "medium",
                    "expected_result": "Backend components are created"
                }
            ]
        }
        """

    def test_parse_valid_response(self):
        result = self.parser.parse(self.valid_response())

        self.assertEqual(result.status, "ready")
        self.assertEqual(len(result.steps), 2)
        self.assertEqual(result.steps[0].id, 1)

    def test_parse_clarification_response(self):
        response = """
        {
            "status": "clarification_required",
            "task_summary": "Build an application",
            "clarification_question": "Which programming language?",
            "steps": []
        }
        """

        result = self.parser.parse(response)

        self.assertEqual(
            result.status,
            "clarification_required"
        )

        self.assertEqual(
            result.clarification_question,
            "Which programming language?"
        )

        self.assertEqual(result.steps, ())

    def test_reject_empty_response(self):
        with self.assertRaises(ValueError):
            self.parser.parse("")

    def test_reject_invalid_json(self):
        with self.assertRaises(ValueError):
            self.parser.parse("{invalid json}")

    def test_reject_duplicate_step_ids(self):
        response = self.valid_response().replace(
            '"id": 2',
            '"id": 1'
        )

        with self.assertRaises(ValueError):
            self.parser.parse(response)

    def test_reject_invalid_risk_level(self):
        response = self.valid_response().replace(
            '"risk": "low"',
            '"risk": "dangerous"',
            1
        )

        with self.assertRaises(ValueError):
            self.parser.parse(response)

    def test_reject_ready_response_without_steps(self):
        response = """
        {
            "status": "ready",
            "task_summary": "Build an application",
            "clarification_question": null,
            "steps": []
        }
        """

        with self.assertRaises(ValueError):
            self.parser.parse(response)

    def test_parse_markdown_json_response(self):
        response = "```json\n" + self.valid_response() + "\n```"

        result = self.parser.parse(response)

        self.assertEqual(result.status, "ready")


if __name__ == "__main__":
    unittest.main()
