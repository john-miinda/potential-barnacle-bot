import unittest

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QCoreApplication

from app.ui.main_window import MainWindow


class TestMainWindow(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance()
        if cls.app is not None and not isinstance(cls.app, QApplication):
            cls.app = None
        elif cls.app is None:
            core_app = QCoreApplication.instance()
            if core_app is not None:
                cls.app = None
            else:
                cls.app = QApplication([])

    def test_main_window_initial_state(self):
        if self.app is None:
            self.skipTest(
                "QCoreApplication already owns this test process."
            )

        window = MainWindow()

        self.assertEqual(
            window.status_label.text(),
            "Ready"
        )
        self.assertFalse(
            window.approve_button.isEnabled()
        )
        self.assertFalse(
            window.pause_button.isEnabled()
        )
        self.assertEqual(
            window.profile_selector.currentText(),
            "focused"
        )

        window.close()


if __name__ == "__main__":
    unittest.main()
