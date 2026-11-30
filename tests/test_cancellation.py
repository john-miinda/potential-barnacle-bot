
import unittest
import time

from PySide6.QtCore import (
    QCoreApplication,
    QEventLoop,
    QTimer
)

from app.core.thread_manager import ThreadManager
from app.core.task_planner import TaskPlanner
from app.core.task_executor import ExecutionStatus


class TestCancellation(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance()

        if cls.app is None:
            cls.app = QCoreApplication([])

    def wait_for_thread_cleanup(self, manager):

        thread = manager._thread

        if thread is not None:
            self.assertTrue(thread.wait(3000))

        self.app.processEvents()

    def test_cancel_execution(self):

        manager = ThreadManager()
        planner = TaskPlanner()

        plan = planner.create_plan(
            "Test cancellation",
            [
                "Step 1",
                "Step 2",
                "Step 3",
                "Step 4"
            ]
        )

        executed_steps = []
        results = []
        loop = QEventLoop()

        def handler(step):
            time.sleep(0.3)
            executed_steps.append(step)

        manager.completed.connect(
            lambda result: (
                results.append(result),
                loop.quit()
            )
        )

        # Cancel while the first step is running.
        QTimer.singleShot(100, manager.cancel)

        manager.start(plan, handler)

        QTimer.singleShot(5000, loop.quit)
        loop.exec()

        self.assertEqual(len(results), 1)

        self.assertEqual(
            results[0].status,
            ExecutionStatus.CANCELLED
        )

        self.assertLess(
            len(executed_steps),
            len(plan.steps)
        )

        self.wait_for_thread_cleanup(manager)

    def test_cancel_while_paused(self):

        manager = ThreadManager()
        planner = TaskPlanner()

        plan = planner.create_plan(
            "Test cancellation while paused",
            [
                "Step 1",
                "Step 2",
                "Step 3"
            ]
        )

        executed_steps = []
        results = []
        loop = QEventLoop()

        def handler(step):
            time.sleep(0.3)
            executed_steps.append(step)

        manager.completed.connect(
            lambda result: (
                results.append(result),
                loop.quit()
            )
        )

        # Pause while the first step is executing.
        QTimer.singleShot(100, manager.pause)

        # Cancel while execution is paused.
        QTimer.singleShot(700, manager.cancel)

        manager.start(plan, handler)

        QTimer.singleShot(5000, loop.quit)
        loop.exec()

        self.assertEqual(len(results), 1)

        self.assertEqual(
            results[0].status,
            ExecutionStatus.CANCELLED
        )

        # No additional steps should execute.
        self.assertEqual(
            executed_steps,
            ["Step 1"]
        )

        self.wait_for_thread_cleanup(manager)


if __name__ == "__main__":
    unittest.main()
