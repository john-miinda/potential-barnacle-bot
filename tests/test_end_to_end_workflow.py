import json
import tempfile
import unittest
from pathlib import Path

from app.core.agent_controller import AgentController
from app.ai.response_parser import (
    PlanStep,
    ParsedPlanningResponse
)
from app.services.coding_task_executor import CodingTaskExecutor
from app.services.safe_command_executor import SafeCommandExecutor
from app.services.review_engine import ReviewEngine


class MockPlanningService:

    def __init__(self, response):
        self.response = response

    def create_plan(self, task, clarification_history=None):
        return self.response


class MockCodeService:

    def __init__(self, responses):
        self.responses = list(responses)

    def generate_response(self, prompt):
        return self.responses.pop(0)


class TestEndToEndWorkflow(unittest.TestCase):

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp_directory.name)

    def tearDown(self):
        self.temp_directory.cleanup()

    def ready_response(self, task_summary):
        return ParsedPlanningResponse(
            status="ready",
            task_summary=task_summary,
            clarification_question=None,
            steps=(
                PlanStep(
                    id=1,
                    description="Create application",
                    action="Create the source and test files",
                    risk="low",
                    expected_result="Application and tests exist"
                ),
            )
        )

    def test_create_python_app_then_run_tests_and_review(self):
        planning = MockPlanningService(
            self.ready_response("Create a Python application")
        )
        controller = AgentController(planning_service=planning)
        controller.start_task("Create a Python application")

        response = controller.create_ai_plan()
        self.assertEqual(
            controller.get_agent_state().value,
            "Waiting for approval"
        )

        controller.approve_plan()
        self.assertTrue(controller.begin_execution())

        code_service = MockCodeService([
            json.dumps({
                "operations": [
                    {"type": "create_directory", "path": "src"},
                    {
                        "type": "create_file",
                        "path": "src/app.py",
                        "content": (
                            "def add(a, b):\n"
                            "    return a + b\n"
                        )
                    },
                    {
                        "type": "create_file",
                        "path": "test_app.py",
                        "content": (
                            "import unittest\n"
                            "from src.app import add\n\n"
                            "class TestApp(unittest.TestCase):\n"
                            "    def test_add(self):\n"
                            "        self.assertEqual(add(2, 3), 5)\n"
                        )
                    }
                ]
            })
        ])
        command_executor = SafeCommandExecutor(
            self.workspace
        )
        executor = CodingTaskExecutor(
            self.workspace,
            code_service,
            command_executor=command_executor
        )

        execution = executor.execute(
            controller.get_current_plan()
        )
        self.assertEqual(execution["status"], "completed")

        command_result = command_executor.execute(
            ["python", "-m", "unittest", "test_app.py"],
            approved=True
        )
        self.assertTrue(command_result["success"])

        review = ReviewEngine(
            self.workspace,
            command_executor=command_executor
        ).review(
            source_paths=["src/app.py", "test_app.py"],
            test_commands=[
                ["python", "-m", "unittest", "test_app.py"]
            ]
        )

        self.assertEqual(review.status, "passed")
        self.assertTrue(
            (self.workspace / "src" / "app.py").is_file()
        )
        self.assertTrue(
            (self.workspace / "test_app.py").is_file()
        )

    def test_modify_existing_project_with_backup_and_review(self):
        source = self.workspace / "app.py"
        source.write_text(
            "def add(a, b):\n    return a\n",
            encoding="utf-8"
        )

        code_service = MockCodeService([
            json.dumps({
                "operations": [
                    {
                        "type": "modify_file",
                        "path": "app.py",
                        "content": (
                            "def add(a, b):\n"
                            "    return a + b\n"
                        )
                    }
                ]
            })
        ])
        plan = MockPlanningService(
            self.ready_response("Fix the add function")
        )
        controller = AgentController(
            planning_service=plan
        )
        controller.start_task("Fix the add function")
        response = controller.create_ai_plan()
        controller.approve_plan()

        executor = CodingTaskExecutor(
            self.workspace,
            code_service
        )
        execution = executor.execute(
            controller.get_current_plan()
        )

        self.assertEqual(execution["status"], "completed")
        self.assertIn(
            "return a + b",
            source.read_text(encoding="utf-8")
        )
        self.assertTrue(
            (self.workspace / "app.py.bak").is_file()
        )

        review = ReviewEngine(self.workspace).review(
            source_paths=["app.py"]
        )
        self.assertEqual(review.status, "passed")

    def test_clarification_replanning_then_approval(self):
        clarification = ParsedPlanningResponse(
            status="clarification_required",
            task_summary="Create an application",
            clarification_question="Which language?",
            steps=()
        )
        ready = self.ready_response(
            "Create a Python application"
        )

        class SequentialPlanningService:
            def __init__(self):
                self.responses = [
                    clarification,
                    ready
                ]

            def create_plan(self, task, clarification_history=None):
                return self.responses.pop(0)

        controller = AgentController(
            planning_service=SequentialPlanningService()
        )
        controller.start_task("Create an application")

        first_response = controller.create_ai_plan()
        self.assertEqual(
            first_response.status,
            "clarification_required"
        )

        controller.provide_clarification("Python")
        revised_response = controller.create_ai_plan()

        self.assertEqual(revised_response.status, "ready")
        controller.approve_plan()
        self.assertTrue(controller.begin_execution())


if __name__ == "__main__":
    unittest.main()
