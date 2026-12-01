import json
import tempfile
import unittest
from pathlib import Path

from app.core.task_planner import TaskPlanner
from app.services.coding_task_executor import (
    CodingTaskExecutor
)


class MockCodeGenerationService:

    def __init__(self, responses):
        self.responses = list(responses)

    def generate_response(self, prompt):
        return self.responses.pop(0)


class TestCodingTaskExecutor(unittest.TestCase):

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp_directory.name)

    def tearDown(self):
        self.temp_directory.cleanup()

    def test_create_directory_and_file(self):
        ai = MockCodeGenerationService([
            json.dumps({
                "operations": [
                    {"type": "create_directory", "path": "src"},
                    {
                        "type": "create_file",
                        "path": "src/app.py",
                        "content": "print('hello')\n"
                    }
                ]
            })
        ])
        executor = CodingTaskExecutor(
            self.workspace,
            ai
        )
        plan = TaskPlanner().create_plan(
            "Create a Python app",
            [{
                "id": 1,
                "description": "Create application",
                "action": "Create src/app.py",
                "risk": "low",
                "expected_result": "Application file exists"
            }]
        )

        result = executor.execute(plan)

        self.assertEqual(result["status"], "completed")
        self.assertTrue(
            (self.workspace / "src" / "app.py").is_file()
        )

    def test_reject_invalid_ai_operations_json(self):
        ai = MockCodeGenerationService(["not json"])
        executor = CodingTaskExecutor(
            self.workspace,
            ai
        )
        plan = TaskPlanner().create_plan(
            "Create a file",
            ["Create file"]
        )

        result = executor.execute(plan)

        self.assertEqual(result["status"], "failed")
        self.assertIn(
            "invalid JSON",
            result["error"]
        )

    def test_reject_path_outside_workspace(self):
        ai = MockCodeGenerationService([
            json.dumps({
                "operations": [
                    {
                        "type": "create_file",
                        "path": "../outside.py",
                        "content": "bad"
                    }
                ]
            })
        ])
        executor = CodingTaskExecutor(
            self.workspace,
            ai
        )
        plan = TaskPlanner().create_plan(
            "Create a file",
            ["Create file"]
        )

        result = executor.execute(plan)

        self.assertEqual(result["status"], "failed")

    def test_command_requires_executor_configuration(self):
        ai = MockCodeGenerationService([
            json.dumps({
                "operations": [
                    {
                        "type": "command",
                        "command": ["python", "-V"],
                        "approved": True
                    }
                ]
            })
        ])
        executor = CodingTaskExecutor(
            self.workspace,
            ai
        )
        plan = TaskPlanner().create_plan(
            "Check Python",
            ["Run Python"]
        )

        result = executor.execute(plan)

        self.assertEqual(result["status"], "failed")
        self.assertIn(
            "Terminal command",
            result["error"]
        )


if __name__ == "__main__":
    unittest.main()
