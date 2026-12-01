
from enum import Enum


class AgentState(Enum):
    IDLE = "Idle"
    PLANNING = "Planning"
    WAITING_FOR_APPROVAL = "Waiting for approval"
    READY_FOR_EXECUTION = "Ready for execution"
    EXECUTING = "Executing"
    PAUSED = "Paused"
    RECOVERING = "Recovering"
    REVIEWING = "Reviewing"
    COMPLETED = "Completed"
    FAILED = "Failed"
    CANCELLED = "Cancelled"


class InvalidStateTransition(Exception):
    """Raised when an invalid agent state transition is attempted."""
    pass


class ExecutionState:

    ALLOWED_TRANSITIONS = {

        AgentState.IDLE: {
            AgentState.PLANNING
        },

        AgentState.PLANNING: {
            AgentState.WAITING_FOR_APPROVAL,
            AgentState.EXECUTING,
            AgentState.FAILED,
            AgentState.CANCELLED
        },

        AgentState.WAITING_FOR_APPROVAL: {
            AgentState.READY_FOR_EXECUTION,
            AgentState.PAUSED,
            AgentState.FAILED,
            AgentState.CANCELLED
        },

        AgentState.READY_FOR_EXECUTION: {
            AgentState.EXECUTING,
            AgentState.CANCELLED
        },

        AgentState.EXECUTING: {
            AgentState.PAUSED,
            AgentState.RECOVERING,
            AgentState.REVIEWING,
            AgentState.WAITING_FOR_APPROVAL,
            AgentState.FAILED,
            AgentState.CANCELLED
        },

        AgentState.PAUSED: {
            AgentState.EXECUTING,
            AgentState.CANCELLED
        },

        AgentState.RECOVERING: {
            AgentState.EXECUTING,
            AgentState.PAUSED,
            AgentState.FAILED,
            AgentState.CANCELLED
        },

        AgentState.REVIEWING: {
            AgentState.EXECUTING,
            AgentState.RECOVERING,
            AgentState.COMPLETED,
            AgentState.FAILED,
            AgentState.CANCELLED
        },

        AgentState.COMPLETED: {
            AgentState.IDLE
        },

        AgentState.FAILED: {
            AgentState.IDLE
        },

        AgentState.CANCELLED: {
            AgentState.IDLE
        }
    }

    def __init__(self):
        self.current_state = AgentState.IDLE
        self.history = [AgentState.IDLE]

    def transition_to(self, new_state):

        if not isinstance(new_state, AgentState):
            raise ValueError("Invalid agent state.")

        allowed = self.ALLOWED_TRANSITIONS[self.current_state]

        if new_state not in allowed:
            raise InvalidStateTransition(
                f"Cannot transition from "
                f"{self.current_state.value} to "
                f"{new_state.value}"
            )

        previous_state = self.current_state

        self.current_state = new_state
        self.history.append(new_state)

        print(
            f"Agent state: {previous_state.value} "
            f"-> {new_state.value}"
        )

    def get_state(self):
        return self.current_state

    def get_history(self):
        return self.history.copy()
