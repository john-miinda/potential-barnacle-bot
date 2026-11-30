
from PySide6.QtCore import (
    QObject,
    QThread,
    Signal,
    Qt
)

from app.core.execution_worker import ExecutionWorker


class ThreadManager(QObject):

    progress = Signal(str, int, int)
    status_changed = Signal(str)
    completed = Signal(object)
    error_occurred = Signal(str)

    def __init__(self):
        super().__init__()

        self._thread = None
        self._worker = None

    def start(self, plan, step_handler):

        # Reject new tasks while an existing thread is
        # running or still completing its cleanup.
        if self._thread is not None:
            raise RuntimeError(
                "An execution is already running "
                "or shutting down."
            )

        self._thread = QThread(self)

        self._worker = ExecutionWorker(
            plan,
            step_handler
        )

        self._worker.moveToThread(self._thread)

        # Forward worker signals.
        self._worker.progress.connect(self.progress.emit)

        self._worker.status_changed.connect(
            self.status_changed.emit
        )

        self._worker.completed.connect(
            self.completed.emit
        )

        self._worker.error_occurred.connect(
            self.error_occurred.emit
        )

        # Start execution.
        self._thread.started.connect(self._worker.run)

        # Shut down the thread when execution finishes.
        self._worker.finished.connect(
            self._thread.quit,
            Qt.ConnectionType.DirectConnection
        )

        self._worker.finished.connect(
            self._worker.deleteLater
        )

        # Thread cleanup.
        self._thread.finished.connect(
            self._thread.deleteLater
        )

        self._thread.finished.connect(
            self._on_thread_finished
        )

        self._thread.start()

    def pause(self):

        if self._worker is not None:
            self._worker.pause()

    def resume(self):

        if self._worker is not None:
            self._worker.resume()

    def cancel(self):

        if self._worker is not None:
            self._worker.cancel()

    def is_running(self):

        return (
            self._thread is not None
            and self._thread.isRunning()
        )

    def _on_thread_finished(self):

        self._worker = None
        self._thread = None
