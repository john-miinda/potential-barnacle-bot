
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


class TestPauseResume(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance()

        if cls.app is None:
            cls.app = QCoreApplication([])

    def test_pause_and_resume_execution(self):

        manager = ThreadManager()
        planner = TaskPlanner()

        plan = planner.create_plan(
            "Test pause and resume",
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

        def check_paused_execution():

            # The first step should have completed.
            self.assertEqual(
                executed_steps,
                ["Step 1"]
            )

            # Execution should still be paused.
            self.assertEqual(
                manager._worker.engine.get_status(),
                ExecutionStatus.PAUSED
            )

        def resume_execution():
            manager.resume()

        manager.completed.connect(
            lambda result: (
                results.append(result),
                loop.quit()
            )
        )

        # Pause while the first step is running.
        QTimer.singleShot(100, manager.pause)

        # Check that no second step has started.
        QTimer.singleShot(600, check_paused_execution)

        # Resume execution.
        QTimer.singleShot(1000, resume_execution)

        manager.start(plan, handler)

        # Safety timeout.
        QTimer.singleShot(5000, loop.quit)

        loop.exec()

        self.assertEqual(len(results), 1)

        self.assertEqual(
            results[0].status,
            ExecutionStatus.COMPLETED
        )

        self.assertEqual(
            executed_steps,
            ["Step 1", "Step 2", "Step 3"]
        )

        thread = manager._thread

        if thread is not None:
            self.assertTrue(thread.wait(3000))

        self.app.processEvents()


if __name__ == "__main__":
    unittest.main()
