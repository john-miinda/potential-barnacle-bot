
from dataclasses import dataclass


@dataclass
class TaskPlan:
    task: str
    steps: tuple
    requires_approval: bool = True


class TaskPlanner:

    def create_plan(self, task, steps):

        # Validate the task
        if not isinstance(task, str) or not task.strip():
            raise ValueError("Task description cannot be empty.")

        # Validate the steps
        if not isinstance(steps, (list, tuple)):
            raise ValueError("Steps must be a list or tuple.")

        if not steps:
            raise ValueError("A plan must contain at least one step.")

        cleaned_steps = []

        for step in steps:

            if not isinstance(step, str) or not step.strip():
                raise ValueError("Plan steps cannot be empty.")

            cleaned_steps.append(step.strip())

        # Create the plan
        return TaskPlan(
            task=task.strip(),
            steps=tuple(cleaned_steps),
            requires_approval=True
        )
