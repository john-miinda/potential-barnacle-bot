
from dataclasses import dataclass
from enum import Enum
from threading import Event, Lock


class ExecutionStatus(Enum):
    IDLE = "Idle"
    RUNNING = "Running"
    PAUSED = "Paused"
    COMPLETED = "Completed"
    FAILED = "Failed"
    CANCELLED = "Cancelled"


@dataclass
class ExecutionResult:
    status: ExecutionStatus
    completed_steps: tuple
    failed_step: str = None
    error: str = None


class TaskExecutionEngine:

    def __init__(self):
        self.status = ExecutionStatus.IDLE

        self.cancel_event = Event()
        self.pause_event = Event()
        self.pause_event.set()

        self.state_lock = Lock()
        self.completed_steps = []

    def pause(self):
        with self.state_lock:
            if self.status == ExecutionStatus.RUNNING:
                self.pause_event.clear()
                self.status = ExecutionStatus.PAUSED

    def resume(self):
        with self.state_lock:
            if self.status == ExecutionStatus.PAUSED:
                self.pause_event.set()
                self.status = ExecutionStatus.RUNNING

    def cancel(self):
        self.cancel_event.set()

        # Wake execution if it is waiting while paused.
        self.pause_event.set()

    def execute(self, plan, step_handler):

        if not callable(step_handler):
            raise ValueError("Step handler must be callable.")

        if not hasattr(plan, "steps") or not plan.steps:
            raise ValueError("A valid task plan is required.")

        self.cancel_event.clear()
        self.pause_event.set()

        with self.state_lock:
            self.completed_steps = []
            self.status = ExecutionStatus.RUNNING

        for step in plan.steps:

            # Wait until execution is resumed.
            while True:

                self.pause_event.wait()

                with self.state_lock:

                    if self.cancel_event.is_set():
                        self.status = ExecutionStatus.CANCELLED
                        return ExecutionResult(
                            status=self.status,
                            completed_steps=tuple(
                                self.completed_steps
                            )
                        )

                    # Pause may have happened just before
                    # this thread acquired the lock.
                    if not self.pause_event.is_set():
                        continue

                    break

            try:
                step_handler(step)

                with self.state_lock:
                    self.completed_steps.append(step)

            except Exception as error:

                with self.state_lock:
                    self.status = ExecutionStatus.FAILED

                    return ExecutionResult(
                        status=self.status,
                        completed_steps=tuple(
                            self.completed_steps
                        ),
                        failed_step=step,
                        error=str(error)
                    )

        with self.state_lock:

            if self.cancel_event.is_set():
                self.status = ExecutionStatus.CANCELLED
            else:
                self.status = ExecutionStatus.COMPLETED

            return ExecutionResult(
                status=self.status,
                completed_steps=tuple(self.completed_steps)
            )

    def get_status(self):
        with self.state_lock:
            return self.status

    def get_completed_steps(self):
        with self.state_lock:
            return self.completed_steps.copy()
