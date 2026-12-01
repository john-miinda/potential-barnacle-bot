from PySide6.QtCore import QObject, Signal, Slot


class PlanningWorker(QObject):

    completed = Signal(object)
    error_occurred = Signal(str)
    cancelled = Signal()
    finished = Signal()

    def __init__(self, planning_service, task, clarification_history=None):
        super().__init__()
        self.planning_service = planning_service
        self.task = task
        self.clarification_history = clarification_history
        self.cancel_requested = False

    @Slot()
    def run(self):
        try:
            if self.cancel_requested:
                self.cancelled.emit()
                return

            response = self.planning_service.create_plan(
                self.task,
                clarification_history=self.clarification_history
            )

            if self.cancel_requested:
                self.cancelled.emit()
                return

            self.completed.emit(response)
        except Exception as error:
            if not self.cancel_requested:
                self.error_occurred.emit(str(error))
        finally:
            self.finished.emit()

    def cancel(self):
        self.cancel_requested = True
