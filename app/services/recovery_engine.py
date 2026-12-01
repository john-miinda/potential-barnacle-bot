from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class RecoveryAttempt:
    attempt_number: int
    action: str
    result: str
    timestamp: str


@dataclass(frozen=True)
class RecoveryReport:
    status: str
    original_error: str
    diagnosis: str
    suggested_correction: str
    requires_approval: bool
    attempts: tuple


class RecoveryEngine:

    def __init__(
        self,
        max_attempts=2,
        retry_delay=None,
        approval_callback=None
    ):
        if not isinstance(max_attempts, int) or max_attempts < 1:
            raise ValueError("max_attempts must be a positive integer.")

        self.max_attempts = max_attempts
        self.retry_delay = retry_delay
        self.approval_callback = approval_callback
        self.logs = []

    def diagnose(self, error):
        message = str(error).lower()

        if "timeout" in message or "timed out" in message:
            return (
                "The operation exceeded its configured time limit.",
                "Increase the timeout or retry a simpler command.",
                True
            )

        if "approval" in message:
            return (
                "The operation was blocked because approval is required.",
                "Obtain explicit user approval before retrying.",
                True
            )

        if (
            "outside the approved workspace" in message
            or "leave the approved workspace" in message
        ):
            return (
                "The operation attempted to access a path outside the workspace.",
                "Replace the path with a workspace-relative location.",
                False
            )

        if "invalid json" in message or "empty response" in message:
            return (
                "The AI response could not be parsed safely.",
                "Regenerate the step response and require strict JSON.",
                False
            )

        if "file exists" in message or "already exists" in message:
            return (
                "The operation conflicts with an existing file or directory.",
                "Inspect the existing item before modifying or creating it.",
                True
            )

        if "not found" in message or "does not exist" in message:
            return (
                "A required file, directory, or executable was not found.",
                "Verify the path or executable and regenerate the operation.",
                False
            )

        if "syntax" in message:
            return (
                "Generated code contains a syntax failure.",
                "Review the source, correct the syntax, and rerun tests.",
                True
            )

        return (
            "The failure did not match a known safe recovery pattern.",
            "Inspect the captured error and make a targeted correction.",
            False
        )

    def recover(self, operation, error, context=None):
        if not callable(operation):
            raise ValueError("Recovery operation must be callable.")

        original_error = str(error)
        diagnosis, suggestion, requires_approval = self.diagnose(error)
        attempts = []

        for attempt_number in range(1, self.max_attempts + 1):
            if requires_approval:
                approved = False
                if self.approval_callback is not None:
                    approved = bool(
                        self.approval_callback(
                            original_error,
                            suggestion,
                            context
                        )
                    )

                if not approved:
                    report = RecoveryReport(
                        status="stopped",
                        original_error=original_error,
                        diagnosis=diagnosis,
                        suggested_correction=suggestion,
                        requires_approval=True,
                        attempts=tuple(attempts)
                    )
                    self.logs.append(report)
                    return report

            if self.retry_delay is not None:
                self.retry_delay(attempt_number)

            try:
                result = operation()
                attempts.append(
                    RecoveryAttempt(
                        attempt_number=attempt_number,
                        action="retry_operation",
                        result="succeeded",
                        timestamp=datetime.now().isoformat()
                    )
                )
                report = RecoveryReport(
                    status="recovered",
                    original_error=original_error,
                    diagnosis=diagnosis,
                    suggested_correction=suggestion,
                    requires_approval=requires_approval,
                    attempts=tuple(attempts)
                )
                self.logs.append(report)
                return report
            except Exception as retry_error:
                attempts.append(
                    RecoveryAttempt(
                        attempt_number=attempt_number,
                        action="retry_operation",
                        result=str(retry_error),
                        timestamp=datetime.now().isoformat()
                    )
                )

        report = RecoveryReport(
            status="unresolved",
            original_error=original_error,
            diagnosis=diagnosis,
            suggested_correction=suggestion,
            requires_approval=requires_approval,
            attempts=tuple(attempts)
        )
        self.logs.append(report)
        return report

    def get_logs(self):
        return tuple(self.logs)
