import tempfile
import unittest
from pathlib import Path

from app.core.task_executor import (
    ExecutionStatus,
    ExecutionResult
)
from app.services.review_engine import ReviewEngine
from app.services.safe_command_executor import SafeCommandExecutor


class TestReviewEngine(unittest.TestCase):

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp_directory.name)

    def tearDown(self):
        self.temp_directory.cleanup()

    def test_passes_valid_python_syntax(self):
        source = self.workspace / "app.py"
        source.write_text(
            "def add(a, b):\n    return a + b\n",
            encoding="utf-8"
        )

        engine = ReviewEngine(self.workspace)
        report = engine.review(
            source_paths=["app.py"]
        )

        syntax = next(
            check for check in report.checks
            if check.name.startswith("syntax:")
        )
        self.assertEqual(syntax.status, "passed")

    def test_reports_invalid_python_syntax(self):
        source = self.workspace / "broken.py"
        source.write_text(
            "def broken(:\n    pass\n",
            encoding="utf-8"
        )

        engine = ReviewEngine(self.workspace)
        report = engine.review(
            source_paths=["broken.py"]
        )

        syntax = next(
            check for check in report.checks
            if check.name.startswith("syntax:")
        )
        self.assertEqual(syntax.status, "failed")
        self.assertEqual(report.status, "failed")

    def test_distinguishes_not_executed_checks(self):
        engine = ReviewEngine(self.workspace)

        report = engine.review()

        statuses = {
            check.name: check.status
            for check in report.checks
        }
        self.assertEqual(
            statuses["syntax"],
            "not_executed"
        )
        self.assertEqual(
            statuses["tests"],
            "not_executed"
        )

    def test_skips_tests_when_executor_is_missing(self):
        engine = ReviewEngine(self.workspace)

        report = engine.review(
            test_commands=[["python", "-m", "unittest"]]
        )

        test_check = next(
            check for check in report.checks
            if check.name == "tests"
        )
        self.assertEqual(test_check.status, "skipped")

    def test_runs_test_command_and_reports_success(self):
        source = self.workspace / "test_sample.py"
        source.write_text(
            "import unittest\n"
            "class TestSample(unittest.TestCase):\n"
            "    def test_passes(self):\n"
            "        self.assertTrue(True)\n",
            encoding="utf-8"
        )

        executor = SafeCommandExecutor(self.workspace)
        engine = ReviewEngine(
            self.workspace,
            command_executor=executor
        )

        report = engine.review(
            test_commands=[["python", "-m", "unittest", "test_sample.py"]],
            source_paths=["test_sample.py"]
        )

        test_check = next(
            check for check in report.checks
            if check.name == "tests"
        )
        self.assertEqual(test_check.status, "passed")

    def test_includes_execution_failure(self):
        engine = ReviewEngine(self.workspace)
        result = ExecutionResult(
            status=ExecutionStatus.FAILED,
            completed_steps=("Step 1",),
            failed_step="Step 2",
            error="Backend failed"
        )

        report = engine.review(
            execution_result=result
        )

        execution = next(
            check for check in report.checks
            if check.name == "execution"
        )
        self.assertEqual(execution.status, "failed")
        self.assertIn("Backend failed", execution.details)
        self.assertEqual(report.status, "failed")

    def test_rejects_source_outside_workspace(self):
        engine = ReviewEngine(self.workspace)

        with self.assertRaises(ValueError):
            engine.syntax_check("../outside.py")


if __name__ == "__main__":
    unittest.main()
