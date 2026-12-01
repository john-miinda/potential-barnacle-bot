import json
import re

from app.services.file_operations import (
    WorkspaceFileOperations,
    ApprovalRequiredError
)
from app.services.recovery_engine import RecoveryEngine


class CodingTaskExecutionError(Exception):
    pass


class CodingTaskExecutor:

    def __init__(
        self,
        workspace_root,
        code_generation_service,
        command_executor=None,
        file_operations=None,
        recovery_engine=None
    ):
        self.code_generation_service = code_generation_service
        self.file_operations = (
            file_operations
            or WorkspaceFileOperations(workspace_root)
        )
        self.command_executor = command_executor
        self.recovery_engine = recovery_engine or RecoveryEngine()
        self.completed_steps = []

    def execute(self, plan):
        if not hasattr(plan, "step_details") or not plan.step_details:
            raise CodingTaskExecutionError(
                "Plan does not contain validated step metadata."
            )

        self.completed_steps = []
        results = []

        for step in plan.step_details:
            try:
                prompt = self._build_step_prompt(plan.task, step)
                ai_response = self.code_generation_service.generate_response(
                    prompt
                )
                operations = self._parse_operations(ai_response)
                step_result = self._execute_operations(step, operations)
                self.completed_steps.append(step)
                results.append({
                    "step": step,
                    "operations": step_result
                })
            except Exception as error:
                recovery = self.recovery_engine.recover(
                    operation=lambda: self._execute_failed_step(
                        plan.task,
                        step
                    ),
                    error=error,
                    context={
                        "task": plan.task,
                        "step": step
                    }
                )

                return {
                    "status": "failed",
                    "completed_steps": tuple(self.completed_steps),
                    "failed_step": step,
                    "error": str(error),
                    "recovery": recovery,
                    "results": tuple(results)
                }

        return {
            "status": "completed",
            "completed_steps": tuple(self.completed_steps),
            "failed_step": None,
            "error": None,
            "results": tuple(results)
        }

    def _build_step_prompt(self, task, step):
        return (
            "Perform this coding task step. Return ONLY valid JSON.\n"
            "Original task: " + task + "\n"
            "Step description: " + step.description + "\n"
            "Required action: " + step.action + "\n"
            "Expected result: " + step.expected_result + "\n\n"
            "Use this structure:\n"
            "{\n"
            '  "operations": [\n'
            '    {"type":"create_directory","path":"src"},\n'
            '    {"type":"create_file","path":"src/app.py","content":"..."},\n'
            '    {"type":"modify_file","path":"src/app.py","content":"..."},\n'
            '    {"type":"inspect_source","path":"src/app.py"},\n'
            '    {"type":"command","command":["python","-m","unittest"],'
            '"approved":false}\n'
            "  ]\n"
            "}\n"
            "Never return delete operations. "
            "Use paths relative to the workspace. "
            "Do not claim success for operations that were not returned."
        )

    def _parse_operations(self, response):
        if not isinstance(response, str) or not response.strip():
            raise CodingTaskExecutionError(
                "Code generation returned an empty response."
            )

        cleaned = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            response.strip(),
            flags=re.IGNORECASE
        ).strip()

        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError as error:
            raise CodingTaskExecutionError(
                f"Code generation returned invalid JSON: {error}"
            ) from error

        operations = data.get("operations")
        if not isinstance(operations, list):
            raise CodingTaskExecutionError(
                "Code generation response must contain an operations list."
            )

        return operations

    def _execute_failed_step(self, task, step):
        prompt = self._build_step_prompt(task, step)
        ai_response = self.code_generation_service.generate_response(
            prompt
        )
        operations = self._parse_operations(ai_response)
        return self._execute_operations(step, operations)

    def _execute_operations(self, step, operations):
        results = []

        for operation in operations:
            if not isinstance(operation, dict):
                raise CodingTaskExecutionError(
                    "Every operation must be an object."
                )

            operation_type = operation.get("type")

            if operation_type == "create_directory":
                path = operation.get("path")
                result = self.file_operations.create_directory(path)
                results.append({
                    "type": operation_type,
                    "path": result
                })

            elif operation_type == "create_file":
                path = operation.get("path")
                content = operation.get("content")
                result = self.file_operations.create_file(path, content)
                results.append({
                    "type": operation_type,
                    "path": result
                })

            elif operation_type == "modify_file":
                path = operation.get("path")
                content = operation.get("content")
                result = self.file_operations.modify_file(path, content)
                results.append({
                    "type": operation_type,
                    "path": result
                })

            elif operation_type == "inspect_source":
                path = operation.get("path")
                result = self.file_operations.inspect_source(path)
                results.append({
                    "type": operation_type,
                    "inspection": result
                })

            elif operation_type == "command":
                if self.command_executor is None:
                    raise CodingTaskExecutionError(
                        "Terminal command execution is not configured."
                    )

                approved = bool(operation.get("approved", False))
                result = self.command_executor.execute(
                    operation.get("command"),
                    approved=approved
                )
                results.append({
                    "type": operation_type,
                    "result": result
                })

            else:
                raise CodingTaskExecutionError(
                    f"Unsupported operation type: {operation_type}"
                )

        return tuple(results)
