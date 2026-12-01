from pathlib import Path
import os
import shutil
import subprocess


class CommandError(Exception):
    pass


class CommandApprovalRequired(CommandError):
    pass


class SafeCommandExecutor:

    ALLOWED_EXECUTABLES = {
        "python": {"python", "python.exe", "py"},
        "test": {"python", "python.exe", "py", "pytest", "pytest.exe"},
        "java": {"java", "java.exe", "javac", "javac.exe"},
        "javascript": {"node", "node.exe", "npm", "npm.cmd"},
        "git": {"git", "git.exe"}
    }

    def __init__(self, workspace_root, approval_callback=None, timeout_seconds=120):
        root = Path(workspace_root).expanduser().resolve()
        if not root.is_dir():
            raise CommandError("Workspace root must be an existing directory.")

        self.workspace_root = root
        self.approval_callback = approval_callback
        self.timeout_seconds = timeout_seconds

    def validate(self, command):
        if not isinstance(command, (list, tuple)):
            raise CommandError("Command must be a list or tuple.")
        if not command:
            raise CommandError("Command cannot be empty.")

        executable = str(command[0])
        executable_name = Path(executable).name.lower()

        allowed = set()
        for names in self.ALLOWED_EXECUTABLES.values():
            allowed.update(names)

        if executable_name not in allowed:
            raise CommandError(
                f"Executable is not allowed: {executable_name}"
            )

        if any("\n" in str(argument) or "\r" in str(argument) for argument in command):
            raise CommandError("Command arguments cannot contain line breaks.")

        resolved_executable = shutil.which(executable)
        if resolved_executable is None:
            raise CommandError(
                f"Executable was not found: {executable_name}"
            )

        return resolved_executable

    def execute(self, command, approved=False):
        executable = self.validate(command)

        if not approved:
            if self.approval_callback is None:
                raise CommandApprovalRequired(
                    "Terminal command execution requires explicit approval."
                )

            display_command = " ".join(str(value) for value in command)
            approved = bool(
                self.approval_callback(display_command)
            )

        if not approved:
            raise CommandApprovalRequired(
                "Terminal command execution was not approved."
            )

        try:
            completed = subprocess.run(
                [executable, *[str(value) for value in command[1:]]],
                cwd=str(self.workspace_root),
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
                shell=False,
                check=False,
                env=os.environ.copy()
            )
        except subprocess.TimeoutExpired as error:
            raise CommandError(
                f"Command timed out after {self.timeout_seconds} seconds."
            ) from error
        except OSError as error:
            raise CommandError(
                f"Could not execute command: {error}"
            ) from error

        return {
            "return_code": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
            "success": completed.returncode == 0
        }
