import tempfile
import unittest
from pathlib import Path

from app.services.safe_command_executor import (
    SafeCommandExecutor,
    CommandError,
    CommandApprovalRequired
)


class TestSafeCommandExecutor(unittest.TestCase):

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp_directory.name)

    def tearDown(self):
        self.temp_directory.cleanup()

    def test_rejects_unsafe_executable(self):
        executor = SafeCommandExecutor(self.workspace)

        with self.assertRaises(CommandError):
            executor.validate(["curl", "https://example.com"])

    def test_rejects_shell_arguments(self):
        executor = SafeCommandExecutor(self.workspace)

        with self.assertRaises(CommandError):
            executor.validate(["python", "-c", "print('x')\nexit()"])

    def test_requires_approval(self):
        executor = SafeCommandExecutor(self.workspace)

        with self.assertRaises(CommandApprovalRequired):
            executor.execute(["python", "-V"])

    def test_executes_approved_python_command(self):
        executor = SafeCommandExecutor(self.workspace)

        result = executor.execute(
            ["python", "-V"],
            approved=True
        )

        self.assertTrue(result["success"])
        self.assertIn("Python", result["stdout"] + result["stderr"])

    def test_approval_callback(self):
        approvals = []
        executor = SafeCommandExecutor(
            self.workspace,
            approval_callback=lambda command: (
                approvals.append(command) or True
            )
        )

        result = executor.execute(["python", "-V"])

        self.assertTrue(result["success"])
        self.assertEqual(approvals, ["python -V"])


if __name__ == "__main__":
    unittest.main()
