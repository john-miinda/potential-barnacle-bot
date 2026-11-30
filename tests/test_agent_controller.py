
import unittest

from app.core.agent_controller import AgentController
from app.core.execution_state import AgentState, InvalidStateTransition


class TestAgentController(unittest.TestCase):

    def setUp(self):
        self.controller = AgentController()

    def test_initial_state(self):
        self.assertEqual(
            self.controller.get_agent_state(),
            AgentState.IDLE
        )

    def test_start_task(self):
        task = "Build a student management system"

        result = self.controller.start_task(task)

        self.assertEqual(result, task)
        self.assertEqual(
            self.controller.get_current_task(),
            task
        )
        self.assertEqual(
            self.controller.get_agent_state(),
            AgentState.PLANNING
        )

    def test_empty_task(self):
        with self.assertRaises(ValueError):
            self.controller.start_task("")

        self.assertEqual(
            self.controller.get_agent_state(),
            AgentState.IDLE
        )

    def test_start_second_task_while_busy(self):
        self.controller.start_task("Build a calculator")

        with self.assertRaises(InvalidStateTransition):
            self.controller.start_task("Build another application")

        self.assertEqual(
            self.controller.get_current_task(),
            "Build a calculator"
        )

    def test_create_plan(self):
        self.controller.start_task("Build a calculator")

        plan = self.controller.create_plan([
            "Create project structure",
            "Implement calculator operations",
            "Write tests"
        ])

        self.assertEqual(plan.task, "Build a calculator")
        self.assertEqual(len(plan.steps), 3)
        self.assertEqual(
            self.controller.get_agent_state(),
            AgentState.WAITING_FOR_APPROVAL
        )

    def test_approve_plan(self):
        self.controller.start_task("Build a calculator")
        self.controller.create_plan(["Implement calculator"])

        result = self.controller.approve_plan()

        self.assertTrue(result)
        self.assertEqual(
            self.controller.get_agent_state(),
            AgentState.READY_FOR_EXECUTION
        )

    def test_cannot_execute_without_approval(self):
        self.controller.start_task("Build a calculator")
        self.controller.create_plan(["Implement calculator"])

        with self.assertRaises(ValueError):
            self.controller.begin_execution()

    def test_begin_execution_after_approval(self):
        self.controller.start_task("Build a calculator")
        self.controller.create_plan(["Implement calculator"])
        self.controller.approve_plan()

        result = self.controller.begin_execution()

        self.assertTrue(result)
        self.assertEqual(
            self.controller.get_agent_state(),
            AgentState.EXECUTING
        )

    def test_cannot_create_plan_without_task(self):
        with self.assertRaises(ValueError):
            self.controller.create_plan(["Write code"])


if __name__ == "__main__":
    unittest.main()
