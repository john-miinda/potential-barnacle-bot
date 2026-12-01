from PySide6.QtCore import QObject, QThread, QTimer, Signal, Qt

from app.core.planning_worker import PlanningWorker


class PlanningThreadManager(QObject):

    completed = Signal(object)
    error_occurred = Signal(str)
    cancelled = Signal()
    timed_out = Signal()

    def __init__(self, planning_service, timeout_seconds=60):
        super().__init__()
        self.planning_service = planning_service
        self.timeout_seconds = timeout_seconds
        self._thread = None
        self._worker = None
        self._timeout_timer = None
        self._timed_out = False

    def start(self, task, clarification_history=None):
        if self._thread is not None:
            raise RuntimeError("AI planning is already running.")

        self._timed_out = False
        self._thread = QThread(self)
        self._worker = PlanningWorker(
            self.planning_service,
            task,
            clarification_history
        )
        self._worker.moveToThread(self._thread)

        self._worker.completed.connect(self.completed.emit)
        self._worker.error_occurred.connect(self.error_occurred.emit)
        self._worker.cancelled.connect(self.cancelled.emit)

        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(
            self._thread.quit,
            Qt.ConnectionType.DirectConnection
        )
        self._worker.finished.connect(self._worker.deleteLater)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.finished.connect(self._on_thread_finished)

        self._timeout_timer = QTimer(self)
        self._timeout_timer.setSingleShot(True)
        self._timeout_timer.timeout.connect(self._on_timeout)

        self._thread.start()
        self._timeout_timer.start(int(self.timeout_seconds * 1000))

    def cancel(self):
        if self._worker is not None:
            self._worker.cancel()

    def is_running(self):
        return (
            self._thread is not None
            and self._thread.isRunning()
        )

    def _on_timeout(self):
        if not self.is_running():
            return

        self._timed_out = True
        if self._worker is not None:
            self._worker.cancel()
        self.timed_out.emit()

    def _on_thread_finished(self):
        if self._timeout_timer is not None:
            self._timeout_timer.stop()
            self._timeout_timer.deleteLater()
        self._timeout_timer = None
        self._worker = None
        self._thread = None
