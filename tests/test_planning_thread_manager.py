import unittest
import time

from PySide6.QtCore import QCoreApplication, QEventLoop, QTimer

from app.core.planning_thread_manager import PlanningThreadManager
from app.ai.response_parser import ParsedPlanningResponse


class TestPlanningThreadManager(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance()
        if cls.app is None:
            cls.app = QCoreApplication([])

    def test_background_planning(self):
        response = ParsedPlanningResponse(
            status="ready",
            task_summary="Test task",
            clarification_question=None,
            steps=()
        )

        class MockPlanningService:
            def create_plan(self, task, clarification_history=None):
                time.sleep(0.1)
                return response

        manager = PlanningThreadManager(MockPlanningService())
        results = []
        loop = QEventLoop()
        manager.completed.connect(
            lambda result: (results.append(result), loop.quit())
        )

        manager.start("Test task")
        QTimer.singleShot(3000, loop.quit)
        loop.exec()

        self.assertEqual(results, [response])
        thread = manager._thread
        if thread is not None:
            self.assertTrue(thread.wait(3000))
        self.app.processEvents()
        self.assertFalse(manager.is_running())

    def test_reject_second_planning_request(self):
        class BlockingPlanningService:
            def create_plan(self, task, clarification_history=None):
                time.sleep(0.5)
                return ParsedPlanningResponse(
                    status="ready",
                    task_summary="Test",
                    clarification_question=None,
                    steps=()
                )

        manager = PlanningThreadManager(BlockingPlanningService())
        loop = QEventLoop()
        manager.completed.connect(loop.quit)

        manager.start("First task")

        with self.assertRaisesRegex(
            RuntimeError,
            "already running"
        ):
            manager.start("Second task")

        QTimer.singleShot(3000, loop.quit)
        loop.exec()
        thread = manager._thread
        if thread is not None:
            self.assertTrue(thread.wait(3000))
        self.app.processEvents()

    def test_planning_timeout(self):
        class SlowPlanningService:
            def create_plan(self, task, clarification_history=None):
                time.sleep(0.5)
                return ParsedPlanningResponse(
                    status="ready",
                    task_summary="Test",
                    clarification_question=None,
                    steps=()
                )

        manager = PlanningThreadManager(
            SlowPlanningService(),
            timeout_seconds=0.05
        )
        timed_out = []
        loop = QEventLoop()
        manager.timed_out.connect(
            lambda: (timed_out.append(True), loop.quit())
        )

        manager.start("Slow task")
        QTimer.singleShot(3000, loop.quit)
        loop.exec()

        self.assertEqual(timed_out, [True])
        thread = manager._thread
        if thread is not None:
            self.assertTrue(thread.wait(3000))
        self.app.processEvents()


if __name__ == "__main__":
    unittest.main()
