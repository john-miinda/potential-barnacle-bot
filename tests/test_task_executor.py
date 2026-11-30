
import unittest

from app.core.task_executor import (
    TaskExecutionEngine,
    ExecutionStatus
)

from app.core.task_planner import TaskPlanner


class TestTaskExecutionEngine(unittest.TestCase):

    def setUp(self):
        self.engine = TaskExecutionEngine()
        self.planner = TaskPlanner()

    def create_plan(self):
        return self.planner.create_plan(
            "Build an application",
            [
                "Create project structure",
                "Implement backend",
                "Write tests"
            ]
        )

    def test_execute_plan(self):

        plan = self.create_plan()
        executed_steps = []

        def handler(step):
            executed_steps.append(step)

        result = self.engine.execute(plan, handler)

        self.assertEqual(
            result.status,
            ExecutionStatus.COMPLETED
        )

        self.assertEqual(len(executed_steps), 3)

    def test_completed_steps(self):

        plan = self.create_plan()

        result = self.engine.execute(
            plan,
            lambda step: None
        )

        self.assertEqual(len(result.completed_steps), 3)

    def test_execution_failure(self):

        plan = self.create_plan()

        def handler(step):
            if step == "Implement backend":
                raise RuntimeError("Backend implementation failed")

        result = self.engine.execute(plan, handler)

        self.assertEqual(
            result.status,
            ExecutionStatus.FAILED
        )

        self.assertEqual(
            result.failed_step,
            "Implement backend"
        )

        self.assertEqual(len(result.completed_steps), 1)

    def test_cancellation(self):

        plan = self.create_plan()
        executed_steps = []

        def handler(step):
            executed_steps.append(step)

            if len(executed_steps) == 1:
                self.engine.cancel()

        result = self.engine.execute(plan, handler)

        self.assertEqual(
            result.status,
            ExecutionStatus.CANCELLED
        )

        self.assertEqual(len(executed_steps), 1)

    def test_invalid_handler(self):

        plan = self.create_plan()

        with self.assertRaises(ValueError):
            self.engine.execute(plan, None)


if __name__ == "__main__":
    unittest.main()
