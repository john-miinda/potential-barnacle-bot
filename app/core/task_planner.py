
from dataclasses import dataclass


@dataclass(frozen=True)
class TaskStep:
    id: int
    description: str
    action: str
    risk: str
    expected_result: str


@dataclass
class TaskPlan:
    task: str
    steps: tuple
    requires_approval: bool = True
    step_details: tuple = ()


class TaskPlanner:
    VALID_RISKS = {"low", "medium", "high"}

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
        step_details = []

        used_ids = set()

        for index, step in enumerate(steps, start=1):
            if isinstance(step, str):
                description = step.strip()
                if not description:
                    raise ValueError("Plan steps cannot be empty.")

                cleaned_steps.append(
                    description
                )
                step_details.append(
                    TaskStep(
                        id=index,
                        description=description,
                        action=description,
                        risk="low",
                        expected_result="Step completed successfully"
                    )
                )
                continue

            if isinstance(step, dict):
                step_id = step.get("id")
                description = step.get("description")
                action = step.get("action")
                risk = step.get("risk")
                expected_result = step.get("expected_result")
            elif hasattr(step, "id"):
                step_id = getattr(step, "id")
                description = getattr(step, "description", None)
                action = getattr(step, "action", None)
                risk = getattr(step, "risk", None)
                expected_result = getattr(step, "expected_result", None)
            else:
                raise ValueError("Every plan step must be a string or step object.")

            if (
                not isinstance(step_id, int)
                or isinstance(step_id, bool)
                or step_id < 1
            ):
                raise ValueError("Step IDs must be positive integers.")

            if step_id in used_ids:
                raise ValueError("Step IDs must be unique.")

            used_ids.add(step_id)

            if risk not in self.VALID_RISKS:
                raise ValueError("Invalid step risk level.")

            for field_name, value in {
                "description": description,
                "action": action,
                "expected_result": expected_result
            }.items():
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(
                        f"Step {step_id}: {field_name} cannot be empty."
                    )

            cleaned_steps.append(description.strip())
            step_details.append(
                TaskStep(
                    id=step_id,
                    description=description.strip(),
                    action=action.strip(),
                    risk=risk,
                    expected_result=expected_result.strip()
                )
            )

        # Create the plan
        return TaskPlan(
            task=task.strip(),
            steps=tuple(cleaned_steps),
            requires_approval=True,
            step_details=tuple(step_details)
        )
