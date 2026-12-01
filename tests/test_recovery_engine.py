import unittest

from app.services.recovery_engine import RecoveryEngine


class TestRecoveryEngine(unittest.TestCase):

    def test_recovers_safe_operation(self):
        attempts = []

        def operation():
            attempts.append(True)
            if len(attempts) == 1:
                raise RuntimeError("temporary failure")
            return "success"

        engine = RecoveryEngine(
            max_attempts=2,
            retry_delay=lambda attempt: None
        )

        report = engine.recover(
            operation,
            RuntimeError("temporary failure")
        )

        self.assertEqual(report.status, "recovered")
        self.assertEqual(len(report.attempts), 2)
        self.assertIn(
            "temporary failure",
            report.original_error
        )

    def test_stops_when_recovery_requires_unapproved_action(self):
        engine = RecoveryEngine(
            max_attempts=2
        )

        report = engine.recover(
            lambda: "should not run",
            RuntimeError("approval required")
        )

        self.assertEqual(report.status, "stopped")
        self.assertTrue(report.requires_approval)
        self.assertEqual(report.attempts, ())

    def test_retries_with_approval(self):
        engine = RecoveryEngine(
            max_attempts=1,
            approval_callback=lambda error, suggestion, context: True
        )

        report = engine.recover(
            lambda: "success",
            RuntimeError("approval required")
        )

        self.assertEqual(report.status, "recovered")
        self.assertTrue(report.requires_approval)

    def test_reports_unresolved_failure(self):
        engine = RecoveryEngine(
            max_attempts=2
        )

        report = engine.recover(
            lambda: (_ for _ in ()).throw(
                RuntimeError("still failing")
            ),
            RuntimeError("still failing")
        )

        self.assertEqual(report.status, "unresolved")
        self.assertEqual(len(report.attempts), 2)

    def test_diagnoses_workspace_escape(self):
        engine = RecoveryEngine()

        diagnosis, suggestion, approval = engine.diagnose(
            "Operation would leave the approved workspace"
        )

        self.assertIn("workspace", diagnosis)
        self.assertFalse(approval)

    def test_diagnoses_invalid_json(self):
        engine = RecoveryEngine()

        diagnosis, suggestion, approval = engine.diagnose(
            "Code generation returned invalid JSON"
        )

        self.assertIn("AI response", diagnosis)
        self.assertFalse(approval)


if __name__ == "__main__":
    unittest.main()
