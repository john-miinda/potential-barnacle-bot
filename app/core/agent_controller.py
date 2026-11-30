
from app.core.execution_state import (
    AgentState,
    ExecutionState
)

from app.core.task_planner import TaskPlanner


class AgentController:

    def __init__(self, planning_service=None):
        self.execution_state = ExecutionState()
        self.task_planner = TaskPlanner()

        # AI planning service is injected when needed.
        self.planning_service = planning_service

        self.current_task = None
        self.current_plan = None
        self.current_ai_response = None
        self.plan_approved = False

    def start_task(self, task):

        if not isinstance(task, str) or not task.strip():
            raise ValueError("Task cannot be empty.")

        self.execution_state.transition_to(AgentState.PLANNING)

        self.current_task = task.strip()
        self.current_plan = None
        self.current_ai_response = None
        self.plan_approved = False

        return self.current_task

    def create_plan(self, steps):

        if self.current_task is None:
            raise ValueError("No active task.")

        if self.execution_state.get_state() != AgentState.PLANNING:
            raise ValueError("Agent is not in planning state.")

        self.current_plan = self.task_planner.create_plan(
            self.current_task,
            steps
        )

        self.execution_state.transition_to(
            AgentState.WAITING_FOR_APPROVAL
        )

        return self.current_plan

    def create_ai_plan(self):

        if self.current_task is None:
            raise ValueError("No active task.")

        if self.execution_state.get_state() != AgentState.PLANNING:
            raise ValueError("Agent is not in planning state.")

        if self.planning_service is None:
            from app.ai.planning_service import AIPlanningService

            self.planning_service = AIPlanningService()

        response = self.planning_service.create_plan(
            self.current_task
        )

        self.current_ai_response = response

        if response.status == "clarification_required":
            return response

        if response.status != "ready":
            raise ValueError("Unexpected AI planning response.")

        descriptions = [
            step.description
            for step in response.steps
        ]

        self.current_plan = self.task_planner.create_plan(
            self.current_task,
            descriptions
        )

        self.execution_state.transition_to(
            AgentState.WAITING_FOR_APPROVAL
        )

        return response

    def approve_plan(self):

        if self.execution_state.get_state() != AgentState.WAITING_FOR_APPROVAL:
            raise ValueError("There is no plan awaiting approval.")

        self.plan_approved = True

        self.execution_state.transition_to(
            AgentState.READY_FOR_EXECUTION
        )

        return True

    def begin_execution(self):

        if not self.plan_approved:
            raise ValueError("Plan must be approved first.")

        if self.execution_state.get_state() != AgentState.READY_FOR_EXECUTION:
            raise ValueError("Agent is not ready for execution.")

        self.execution_state.transition_to(AgentState.EXECUTING)

        return True

    def get_current_task(self):
        return self.current_task

    def get_current_plan(self):
        return self.current_plan

    def get_agent_state(self):
        return self.execution_state.get_state()
