
import unittest
from unittest.mock import Mock

from app.core.agent_controller import AgentController
from app.core.execution_state import AgentState
from app.ai.response_parser import (
    PlanStep,
    ParsedPlanningResponse
)


class TestAIAgentController(unittest.TestCase):

    def setUp(self):
        self.mock_service = Mock()

        self.controller = AgentController(
            planning_service=self.mock_service
        )

    def ready_response(self):
        return ParsedPlanningResponse(
            status="ready",
            task_summary="Build a Java application",
            clarification_question=None,
            steps=(
                PlanStep(
                    id=1,
                    description="Create project structure",
                    action="Create project folders",
                    risk="low",
                    expected_result="Folders created"
                ),
                PlanStep(
                    id=2,
                    description="Implement backend",
                    action="Create backend components",
                    risk="medium",
                    expected_result="Backend implemented"
                )
            )
        )

    def clarification_response(self):
        return ParsedPlanningResponse(
            status="clarification_required",
            task_summary="Build an application",
            clarification_question="Which programming language?",
            steps=()
        )

    def test_ai_plan_creation(self):

        self.mock_service.create_plan.return_value = (
            self.ready_response()
        )

        self.controller.start_task(
            "Build a Java application"
        )

        response = self.controller.create_ai_plan()

        self.assertEqual(response.status, "ready")

        self.assertEqual(
            self.controller.get_agent_state(),
            AgentState.WAITING_FOR_APPROVAL
        )

        self.assertIsNotNone(
            self.controller.get_current_plan()
        )

        plan_step = self.controller.get_current_plan().step_details[0]
        self.assertEqual(plan_step.id, 1)
        self.assertEqual(plan_step.action, "Create project folders")
        self.assertEqual(plan_step.risk, "low")
        self.assertEqual(plan_step.expected_result, "Folders created")

    def test_ai_clarification_required(self):

        self.mock_service.create_plan.return_value = (
            self.clarification_response()
        )

        self.controller.start_task(
            "Build an application"
        )

        response = self.controller.create_ai_plan()

        self.assertEqual(
            response.status,
            "clarification_required"
        )

        self.assertEqual(
            self.controller.get_agent_state(),
            AgentState.PLANNING
        )

        self.assertIsNone(
            self.controller.get_current_plan()
        )

    def test_clarification_answer_triggers_replanning(self):

        self.mock_service.create_plan.side_effect = [
            self.clarification_response(),
            self.ready_response()
        ]

        self.controller.start_task(
            "Build an application"
        )

        self.controller.create_ai_plan()

        self.controller.provide_clarification(
            "Java"
        )

        response = self.controller.create_ai_plan()

        self.assertEqual(response.status, "ready")
        self.assertEqual(
            self.controller.get_agent_state(),
            AgentState.WAITING_FOR_APPROVAL
        )
        self.assertEqual(
            self.controller.get_clarification_history(),
            (
                {
                    "question": "Which programming language?",
                    "answer": "Java"
                },
            )
        )
        self.assertIsNotNone(
            self.controller.get_current_plan()
        )

        _, kwargs = (
            self.mock_service.create_plan.call_args_list[1]
        )
        self.assertEqual(
            kwargs["clarification_history"],
            [{
                "question": "Which programming language?",
                "answer": "Java"
            }]
        )

    def test_cannot_answer_without_pending_question(self):

        self.controller.start_task(
            "Build an application"
        )

        with self.assertRaisesRegex(
            ValueError,
            "no pending clarification"
        ):
            self.controller.provide_clarification(
                "Java"
            )

    def test_plan_requires_approval(self):

        self.mock_service.create_plan.return_value = (
            self.ready_response()
        )

        self.controller.start_task(
            "Build a Java application"
        )

        self.controller.create_ai_plan()

        self.assertFalse(self.controller.plan_approved)

        self.controller.approve_plan()

        self.assertTrue(self.controller.plan_approved)

        self.assertEqual(
            self.controller.get_agent_state(),
            AgentState.READY_FOR_EXECUTION
        )

    def test_cannot_execute_without_approval(self):

        self.mock_service.create_plan.return_value = (
            self.ready_response()
        )

        self.controller.start_task(
            "Build a Java application"
        )

        self.controller.create_ai_plan()

        with self.assertRaises(ValueError):
            self.controller.begin_execution()

    def test_ai_planning_requires_active_task(self):

        with self.assertRaises(ValueError):
            self.controller.create_ai_plan()


if __name__ == "__main__":
    unittest.main()
