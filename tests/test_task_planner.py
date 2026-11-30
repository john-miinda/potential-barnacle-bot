
import unittest

from app.core.task_planner import TaskPlanner, TaskPlan


class TestTaskPlanner(unittest.TestCase):

    def setUp(self):
        self.planner = TaskPlanner()

    def test_create_plan(self):

        plan = self.planner.create_plan(
            "Build a calculator",
            [
                "Create project structure",
                "Implement calculator operations",
                "Write tests"
            ]
        )

        self.assertIsInstance(plan, TaskPlan)
        self.assertEqual(plan.task, "Build a calculator")
        self.assertEqual(len(plan.steps), 3)

    def test_empty_task(self):

        with self.assertRaises(ValueError):
            self.planner.create_plan("", ["Write code"])

    def test_empty_steps(self):

        with self.assertRaises(ValueError):
            self.planner.create_plan("Build an app", [])

    def test_invalid_step(self):

        with self.assertRaises(ValueError):
            self.planner.create_plan(
                "Build an app",
                ["Create project", ""]
            )

    def test_approval_required(self):

        plan = self.planner.create_plan(
            "Build an app",
            ["Create project"]
        )

        self.assertTrue(plan.requires_approval)


if __name__ == "__main__":
    unittest.main()
