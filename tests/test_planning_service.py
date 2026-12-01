
import unittest
import json
import os

from unittest.mock import Mock
from unittest.mock import patch

from app.ai.planning_service import AIPlanningService


class TestAIPlanningService(unittest.TestCase):

    def setUp(self):

        self.mock_gemini = Mock()

        self.service = AIPlanningService(
            ai_client=self.mock_gemini
        )

    def valid_ai_response(self):

        return json.dumps({
            "status": "ready",
            "task_summary": "Build a Java application",
            "clarification_question": None,
            "steps": [
                {
                    "id": 1,
                    "description": "Create project structure",
                    "action": "Create the project folders",
                    "risk": "low",
                    "expected_result": "Project folders exist"
                },
                {
                    "id": 2,
                    "description": "Implement backend",
                    "action": "Create backend components",
                    "risk": "medium",
                    "expected_result": "Backend components exist"
                }
            ]
        })

    def test_create_plan_successfully(self):

        self.mock_gemini.generate_response.return_value = (
            self.valid_ai_response()
        )

        result = self.service.create_plan(
            "Build a Java application"
        )

        self.assertEqual(result.status, "ready")
        self.assertEqual(len(result.steps), 2)

        self.mock_gemini.generate_response.assert_called_once()

    @patch("app.ai.planning_service.OpenAIClient")
    def test_select_openai_provider_from_environment(self, openai_client):
        with patch.dict(os.environ, {"AI_PROVIDER": "openai"}):
            service = AIPlanningService()

        openai_client.assert_called_once_with()
        self.assertIs(service.ai_client, openai_client.return_value)

    def test_reject_unknown_provider(self):
        with patch.dict(os.environ, {"AI_PROVIDER": "unknown"}):
            with self.assertRaisesRegex(ValueError, "Unsupported AI_PROVIDER"):
                AIPlanningService()

    def test_create_plan_with_clarification(self):

        response = json.dumps({
            "status": "clarification_required",
            "task_summary": "Build an application",
            "clarification_question": "Which language?",
            "steps": []
        })

        self.mock_gemini.generate_response.return_value = response

        result = self.service.create_plan(
            "Build an application"
        )

        self.assertEqual(
            result.status,
            "clarification_required"
        )

        self.assertEqual(
            result.clarification_question,
            "Which language?"
        )

    def test_clarification_context_is_added_to_prompt(self):

        self.mock_gemini.generate_response.return_value = (
            self.valid_ai_response()
        )

        history = [{
            "question": "Which language?",
            "answer": "Python"
        }]

        self.service.create_plan(
            "Build an application",
            clarification_history=history
        )

        prompt = (
            self.mock_gemini.generate_response
            .call_args.args[0]
        )

        self.assertIn("ORIGINAL USER TASK:", prompt)
        self.assertIn("Which language?", prompt)
        self.assertIn("Python", prompt)

    def test_reject_invalid_clarification_history(self):

        with self.assertRaises(ValueError):
            self.service.create_plan(
                "Build an application",
                clarification_history=["invalid"]
            )

        self.mock_gemini.generate_response.assert_not_called()

    def test_reject_empty_task(self):

        with self.assertRaises(ValueError):
            self.service.create_plan("")

        self.mock_gemini.generate_response.assert_not_called()

    def test_reject_invalid_ai_response(self):

        self.mock_gemini.generate_response.return_value = (
            "This is not valid JSON"
        )

        with self.assertRaises(ValueError):
            self.service.create_plan("Build an application")

    def test_propagate_gemini_error(self):

        self.mock_gemini.generate_response.side_effect = (
            RuntimeError("Gemini unavailable")
        )

        with self.assertRaisesRegex(
            RuntimeError,
            "Gemini unavailable"
        ):
            self.service.create_plan("Build an application")


if __name__ == "__main__":
    unittest.main()
