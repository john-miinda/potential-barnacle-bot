
from PySide6.QtCore import QObject, Signal, Slot

from app.core.task_executor import TaskExecutionEngine


class ExecutionWorker(QObject):

    progress = Signal(str, int, int)
    status_changed = Signal(str)
    completed = Signal(object)
    error_occurred = Signal(str)
    finished = Signal()

    def __init__(self, plan, step_handler):
        super().__init__()

        self.plan = plan
        self.step_handler = step_handler
        self.engine = TaskExecutionEngine()

    @Slot()
    def run(self):

        try:
            self.status_changed.emit("Running")

            total_steps = len(self.plan.steps)
            completed_count = 0

            def handle_step(step):

                nonlocal completed_count

                self.step_handler(step)

                completed_count += 1

                self.progress.emit(
                    step,
                    completed_count,
                    total_steps
                )

            result = self.engine.execute(
                self.plan,
                handle_step
            )

            self.status_changed.emit(result.status.value)
            self.completed.emit(result)

        except Exception as error:

            self.status_changed.emit("Failed")
            self.error_occurred.emit(str(error))

        finally:
            self.finished.emit()

    def pause(self):
        self.engine.pause()

    def resume(self):
        self.engine.resume()

    def cancel(self):
        self.engine.cancel()
