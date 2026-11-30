
import unittest
from threading import Event

from PySide6.QtCore import (
    QCoreApplication,
    QEventLoop,
    QTimer
)

from app.core.thread_manager import ThreadManager
from app.core.task_planner import TaskPlanner
from app.core.task_executor import ExecutionStatus


class TestThreadManager(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance()

        if cls.app is None:
            cls.app = QCoreApplication([])

    def test_background_execution(self):

        manager = ThreadManager()
        planner = TaskPlanner()

        plan = planner.create_plan(
            "Test background execution",
            [
                "First step",
                "Second step",
                "Third step"
            ]
        )

        executed_steps = []
        received_results = []
        received_progress = []

        loop = QEventLoop()

        manager.completed.connect(
            lambda result: (
                received_results.append(result),
                loop.quit()
            )
        )

        manager.progress.connect(
            lambda step, current, total:
            received_progress.append(
                (step, current, total)
            )
        )

        manager.start(
            plan,
            lambda step: executed_steps.append(step)
        )

        QTimer.singleShot(5000, loop.quit)
        loop.exec()

        self.assertEqual(len(received_results), 1)

        result = received_results[0]

        self.assertEqual(
            result.status,
            ExecutionStatus.COMPLETED
        )

        self.assertEqual(len(executed_steps), 3)
        self.assertEqual(len(received_progress), 3)

        thread = manager._thread

        if thread is not None:
            self.assertTrue(thread.wait(3000))

        self.app.processEvents()

        self.assertFalse(manager.is_running())

    def test_reject_second_execution(self):

        manager = ThreadManager()
        planner = TaskPlanner()

        plan = planner.create_plan(
            "Test concurrent execution",
            [
                "First step",
                "Second step"
            ]
        )

        handler_started = Event()
        release_handler = Event()

        results = []
        loop = QEventLoop()

        def handler(step):

            handler_started.set()

            # Keep the first execution busy until
            # the test explicitly releases it.
            release_handler.wait(timeout=3)

        manager.completed.connect(
            lambda result: (
                results.append(result),
                loop.quit()
            )
        )

        manager.start(plan, handler)

        try:

            self.assertTrue(
                handler_started.wait(timeout=2),
                "First execution did not start."
            )

            # A second execution must be rejected.
            with self.assertRaises(RuntimeError):
                manager.start(
                    plan,
                    lambda step: None
                )

        finally:
            # Always release the first execution.
            release_handler.set()

        QTimer.singleShot(5000, loop.quit)
        loop.exec()

        self.assertEqual(len(results), 1)

        self.assertEqual(
            results[0].status,
            ExecutionStatus.COMPLETED
        )

        thread = manager._thread

        if thread is not None:
            self.assertTrue(thread.wait(3000))

        self.app.processEvents()


if __name__ == "__main__":
    unittest.main()
