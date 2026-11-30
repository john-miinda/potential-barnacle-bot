
import unittest

from app.core.execution_state import (
    AgentState,
    ExecutionState,
    InvalidStateTransition
)


class TestExecutionState(unittest.TestCase):

    def setUp(self):
        self.agent = ExecutionState()

    def test_initial_state(self):
        self.assertEqual(
            self.agent.get_state(),
            AgentState.IDLE
        )

    def test_valid_transition(self):
        self.agent.transition_to(AgentState.PLANNING)

        self.assertEqual(
            self.agent.get_state(),
            AgentState.PLANNING
        )

    def test_invalid_transition(self):
        with self.assertRaises(InvalidStateTransition):
            self.agent.transition_to(AgentState.COMPLETED)

    def test_execution_lifecycle(self):

        self.agent.transition_to(AgentState.PLANNING)
        self.agent.transition_to(AgentState.EXECUTING)
        self.agent.transition_to(AgentState.REVIEWING)
        self.agent.transition_to(AgentState.COMPLETED)

        self.assertEqual(
            self.agent.get_state(),
            AgentState.COMPLETED
        )

    def test_history(self):

        self.agent.transition_to(AgentState.PLANNING)
        self.agent.transition_to(AgentState.EXECUTING)

        history = self.agent.get_history()

        self.assertEqual(len(history), 3)
        self.assertEqual(history[0], AgentState.IDLE)


if __name__ == "__main__":
    unittest.main()
