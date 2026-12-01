from dataclasses import dataclass
from pathlib import Path
from datetime import datetime
import ast
import py_compile


@dataclass(frozen=True)
class ReviewCheck:
    name: str
    status: str
    details: str


@dataclass(frozen=True)
class ReviewReport:
    status: str
    checks: tuple
    summary: str
    reviewed_at: str


class ReviewEngine:

    VALID_STATUSES = {
        "passed",
        "failed",
        "skipped",
        "not_executed"
    }

    def __init__(self, workspace_root, command_executor=None):
        root = Path(workspace_root).expanduser().resolve()
        if not root.is_dir():
            raise ValueError("Workspace root must be an existing directory.")

        self.workspace_root = root
        self.command_executor = command_executor

    def review(
        self,
        execution_result=None,
        source_paths=None,
        test_commands=None,
        skipped_reasons=None
    ):
        checks = []
        source_paths = tuple(source_paths or ())
        test_commands = tuple(test_commands or ())
        skipped_reasons = dict(skipped_reasons or {})

        if execution_result is not None:
            if getattr(execution_result, "status", None) is not None:
                status_value = getattr(
                    execution_result.status,
                    "value",
                    str(execution_result.status)
                )
                checks.append(
                    ReviewCheck(
                        name="execution",
                        status=(
                            "passed"
                            if status_value in ("Completed", "completed")
                            else "failed"
                            if status_value in ("Failed", "failed")
                            else "skipped"
                        ),
                        details=(
                            getattr(execution_result, "error", None)
                            or f"Execution status: {status_value}"
                        )
                    )
                )

        if not source_paths:
            checks.append(
                ReviewCheck(
                    name="syntax",
                    status="not_executed",
                    details=(
                        skipped_reasons.get(
                            "syntax",
                            "No source files were provided for syntax review."
                        )
                    )
                )
            )
        else:
            checks.extend(
                self._check_python_syntax(source_paths)
            )

        if not test_commands:
            checks.append(
                ReviewCheck(
                    name="tests",
                    status="not_executed",
                    details=(
                        skipped_reasons.get(
                            "tests",
                            "No test command was provided."
                        )
                    )
                )
            )
        elif self.command_executor is None:
            checks.append(
                ReviewCheck(
                    name="tests",
                    status="skipped",
                    details="Terminal command execution is not configured."
                )
            )
        else:
            checks.extend(
                self._run_test_commands(test_commands)
            )

        failed = sum(
            check.status == "failed"
            for check in checks
        )
        passed = sum(
            check.status == "passed"
            for check in checks
        )
        skipped = sum(
            check.status in ("skipped", "not_executed")
            for check in checks
        )

        if failed:
            status = "failed"
        elif passed:
            status = "passed"
        else:
            status = "skipped"

        summary = (
            f"{passed} passed, {failed} failed, "
            f"{skipped} skipped or not executed."
        )

        return ReviewReport(
            status=status,
            checks=tuple(checks),
            summary=summary,
            reviewed_at=datetime.now().isoformat()
        )

    def syntax_check(self, source_path):
        path = self._resolve_source(source_path)

        if path.suffix.lower() == ".py":
            try:
                py_compile.compile(
                    str(path),
                    doraise=True
                )
                ast.parse(path.read_text(encoding="utf-8"))
            except (SyntaxError, UnicodeDecodeError, OSError) as error:
                return ReviewCheck(
                    name=f"syntax:{path.name}",
                    status="failed",
                    details=str(error)
                )

        return ReviewCheck(
            name=f"syntax:{path.name}",
            status="passed",
            details="Syntax check passed."
        )

    def run_tests(self, command, approved=True):
        if self.command_executor is None:
            return ReviewCheck(
                name="tests",
                status="skipped",
                details="Terminal command execution is not configured."
            )

        try:
            result = self.command_executor.execute(
                command,
                approved=approved
            )
        except Exception as error:
            return ReviewCheck(
                name="tests",
                status="failed",
                details=str(error)
            )

        if result["success"]:
            status = "passed"
        else:
            status = "failed"

        details = (
            f"Exit code: {result['return_code']}\n"
            f"{result['stdout']}{result['stderr']}"
        ).strip()

        return ReviewCheck(
            name="tests",
            status=status,
            details=details
        )

    def _check_python_syntax(self, source_paths):
        checks = []

        for source_path in source_paths:
            try:
                checks.append(
                    self.syntax_check(source_path)
                )
            except Exception as error:
                checks.append(
                    ReviewCheck(
                        name=f"syntax:{source_path}",
                        status="failed",
                        details=str(error)
                    )
                )

        return checks

    def _run_test_commands(self, test_commands):
        checks = []

        for command in test_commands:
            if not isinstance(command, (list, tuple)):
                checks.append(
                    ReviewCheck(
                        name="tests",
                        status="failed",
                        details="Test command must be a list or tuple."
                    )
                )
                continue

            checks.append(
                self.run_tests(tuple(command), approved=True)
            )

        return checks

    def _resolve_source(self, source_path):
        if not isinstance(source_path, (str, Path)):
            raise ValueError("Source path must be a string or path.")

        path = Path(source_path)
        if path.is_absolute():
            raise ValueError("Source path must be workspace-relative.")

        resolved = (self.workspace_root / path).resolve()
        try:
            resolved.relative_to(self.workspace_root)
        except ValueError as error:
            raise ValueError(
                "Source path would leave the approved workspace."
            ) from error

        if not resolved.is_file():
            raise ValueError("Source file does not exist.")

        return resolved
