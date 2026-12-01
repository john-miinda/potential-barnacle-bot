from pathlib import Path
import os
import shutil
import tempfile


class FileOperationError(Exception):
    pass


class ApprovalRequiredError(FileOperationError):
    pass


class WorkspaceFileOperations:

    def __init__(self, workspace_root, approval_callback=None):
        if not isinstance(workspace_root, (str, os.PathLike)):
            raise ValueError("Workspace root must be a path.")

        root = Path(workspace_root).expanduser().resolve()
        if not root.exists():
            raise FileOperationError(
                "Workspace root does not exist."
            )
        if not root.is_dir():
            raise FileOperationError(
                "Workspace root must be a directory."
            )

        self.workspace_root = root
        self.approval_callback = approval_callback

    def _resolve(self, relative_path):
        if not isinstance(relative_path, (str, os.PathLike)):
            raise ValueError("Path must be a string or path.")

        path = Path(relative_path)
        if path.is_absolute():
            raise FileOperationError(
                "Absolute paths are not allowed."
            )

        resolved = (self.workspace_root / path).resolve()

        try:
            resolved.relative_to(self.workspace_root)
        except ValueError as error:
            raise FileOperationError(
                "Operation would leave the approved workspace."
            ) from error

        return resolved

    def create_file(self, relative_path, content="", encoding="utf-8"):
        path = self._resolve(relative_path)

        if path.exists():
            raise FileOperationError(
                "File already exists."
            )

        path.parent.mkdir(parents=True, exist_ok=True)
        self._safe_write(path, content, encoding)
        return str(path.relative_to(self.workspace_root))

    def read_file(self, relative_path, encoding="utf-8"):
        path = self._resolve(relative_path)

        if not path.is_file():
            raise FileOperationError(
                "File does not exist."
            )

        try:
            return path.read_text(encoding=encoding)
        except (UnicodeDecodeError, OSError) as error:
            raise FileOperationError(
                f"Could not read file: {error}"
            ) from error

    def modify_file(
        self,
        relative_path,
        content,
        encoding="utf-8",
        create_backup=True
    ):
        path = self._resolve(relative_path)

        if not path.is_file():
            raise FileOperationError(
                "File does not exist."
            )

        backup_path = None
        if create_backup:
            backup_path = path.with_name(path.name + ".bak")
            shutil.copy2(path, backup_path)

        try:
            self._safe_write(path, content, encoding)
        except Exception:
            if backup_path is not None and backup_path.is_file():
                shutil.copy2(backup_path, path)
            raise

        return str(path.relative_to(self.workspace_root))

    def delete_file(self, relative_path, approved=False):
        path = self._resolve(relative_path)

        if not path.is_file():
            raise FileOperationError(
                "File does not exist."
            )

        if not approved:
            if self.approval_callback is None:
                raise ApprovalRequiredError(
                    "Deleting a file requires explicit approval."
                )

            approved = bool(
                self.approval_callback(
                    str(path.relative_to(self.workspace_root))
                )
            )

        if not approved:
            raise ApprovalRequiredError(
                "File deletion was not approved."
            )

        backup_path = path.with_name(path.name + ".bak")
        if path != backup_path:
            shutil.copy2(path, backup_path)

        path.unlink()
        return str(path.relative_to(self.workspace_root))

    def create_directory(self, relative_path):
        path = self._resolve(relative_path)
        try:
            path.mkdir(parents=True, exist_ok=False)
        except FileExistsError as error:
            raise FileOperationError(
                "Directory already exists."
            ) from error
        except OSError as error:
            raise FileOperationError(
                f"Could not create directory: {error}"
            ) from error
        return str(path.relative_to(self.workspace_root))

    def list_directory(self, relative_path="."):
        path = self._resolve(relative_path)

        if not path.is_dir():
            raise FileOperationError(
                "Directory does not exist."
            )

        entries = []
        for item in sorted(path.iterdir(), key=lambda value: value.name.lower()):
            entries.append({
                "name": item.name,
                "relative_path": str(
                    item.relative_to(self.workspace_root)
                ).replace("\\", "/"),
                "type": "directory" if item.is_dir() else "file"
            })

        return entries

    def inspect_source(self, relative_path, encoding="utf-8"):
        path = self._resolve(relative_path)

        if not path.is_file():
            raise FileOperationError(
                "Source file does not exist."
            )

        content = self.read_file(path.relative_to(self.workspace_root), encoding)
        return {
            "relative_path": str(
                path.relative_to(self.workspace_root)
            ).replace("\\", "/"),
            "line_count": len(content.splitlines()),
            "content": content
        }

    def _safe_write(self, path, content, encoding):
        if not isinstance(content, str):
            raise ValueError("File content must be text.")

        path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding=encoding,
                dir=str(path.parent),
                delete=False
            ) as temporary:
                temporary.write(content)
                temporary.flush()
                os.fsync(temporary.fileno())
                temporary_path = Path(temporary.name)

            os.replace(temporary_path, path)
        except OSError as error:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)
            raise FileOperationError(
                f"Could not write file: {error}"
            ) from error
