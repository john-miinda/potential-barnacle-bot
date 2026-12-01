import tempfile
import unittest
from pathlib import Path

from app.services.file_operations import (
    WorkspaceFileOperations,
    FileOperationError,
    ApprovalRequiredError
)


class TestWorkspaceFileOperations(unittest.TestCase):

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp_directory.name)
        self.files = WorkspaceFileOperations(self.workspace)

    def tearDown(self):
        self.temp_directory.cleanup()

    def test_create_read_modify_and_list_file(self):
        self.files.create_directory("src")
        self.files.create_file("src/app.py", "print('hello')\n")

        self.assertEqual(
            self.files.read_file("src/app.py"),
            "print('hello')\n"
        )

        self.files.modify_file(
            "src/app.py",
            "print('updated')\n"
        )

        entries = self.files.list_directory("src")
        self.assertEqual(entries[0]["name"], "app.py")
        self.assertEqual(entries[0]["type"], "file")
        self.assertEqual(
            self.files.read_file("src/app.py"),
            "print('updated')\n"
        )
        self.assertTrue(
            (self.workspace / "src" / "app.py.bak").is_file()
        )

    def test_rejects_path_outside_workspace(self):
        outside = self.workspace.parent / "outside.txt"

        with self.assertRaises(FileOperationError):
            self.files.read_file(
                str(outside)
            )

    def test_rejects_relative_traversal(self):
        with self.assertRaises(FileOperationError):
            self.files.read_file("../outside.txt")

    def test_delete_requires_approval(self):
        self.files.create_file("remove.txt", "delete me")

        with self.assertRaises(ApprovalRequiredError):
            self.files.delete_file("remove.txt")

        self.assertTrue(
            (self.workspace / "remove.txt").is_file()
        )

    def test_delete_with_callback(self):
        approvals = []

        files = WorkspaceFileOperations(
            self.workspace,
            approval_callback=lambda path: (
                approvals.append(path) or True
            )
        )
        files.create_file("remove.txt", "delete me")

        files.delete_file("remove.txt")

        self.assertEqual(approvals, ["remove.txt"])
        self.assertFalse(
            (self.workspace / "remove.txt").exists()
        )
        self.assertTrue(
            (self.workspace / "remove.txt.bak").is_file()
        )

    def test_explicit_delete_approval(self):
        self.files.create_file("remove.txt", "delete me")

        self.files.delete_file(
            "remove.txt",
            approved=True
        )

        self.assertFalse(
            (self.workspace / "remove.txt").exists()
        )

    def test_inspect_source(self):
        self.files.create_file(
            "main.py",
            "first\nsecond\n"
        )

        inspected = self.files.inspect_source("main.py")

        self.assertEqual(
            inspected["relative_path"],
            "main.py"
        )
        self.assertEqual(inspected["line_count"], 2)
        self.assertIn("second", inspected["content"])

    def test_create_directory_rejects_existing_directory(self):
        self.files.create_directory("src")

        with self.assertRaises(FileOperationError):
            self.files.create_directory("src")


if __name__ == "__main__":
    unittest.main()
