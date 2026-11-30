
import json
import re

from dataclasses import dataclass


@dataclass(frozen=True)
class PlanStep:

    id: int
    description: str
    action: str
    risk: str
    expected_result: str


@dataclass(frozen=True)
class ParsedPlanningResponse:

    status: str
    task_summary: str
    clarification_question: str | None
    steps: tuple


class AIResponseParser:

    VALID_STATUSES = {
        "ready",
        "clarification_required"
    }

    VALID_RISKS = {
        "low",
        "medium",
        "high"
    }

    def parse(self, response):

        if not isinstance(response, str) or not response.strip():
            raise ValueError("AI response cannot be empty.")

        response = response.strip()

        # Remove optional Markdown JSON code fences.
        response = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            response,
            flags=re.IGNORECASE
        ).strip()

        try:
            data = json.loads(response)
        except json.JSONDecodeError as error:
            raise ValueError(
                f"Invalid JSON response: {error}"
            ) from error

        if not isinstance(data, dict):
            raise ValueError("AI response must be a JSON object.")

        return self._validate_response(data)

    def _validate_response(self, data):

        status = data.get("status")
        summary = data.get("task_summary")
        question = data.get("clarification_question")
        raw_steps = data.get("steps")

        if status not in self.VALID_STATUSES:
            raise ValueError("Invalid planning status.")

        if not isinstance(summary, str) or not summary.strip():
            raise ValueError("Task summary cannot be empty.")

        if not isinstance(raw_steps, list):
            raise ValueError("Steps must be a list.")

        if status == "clarification_required":

            if not isinstance(question, str) or not question.strip():
                raise ValueError(
                    "A clarification question is required."
                )

            if raw_steps:
                raise ValueError(
                    "Clarification responses cannot contain steps."
                )

            return ParsedPlanningResponse(
                status=status,
                task_summary=summary.strip(),
                clarification_question=question.strip(),
                steps=()
            )

        if question is not None:
            raise ValueError(
                "Ready responses cannot contain clarification questions."
            )

        if not raw_steps:
            raise ValueError("A ready plan must contain steps.")

        steps = []
        used_ids = set()

        for item in raw_steps:

            if not isinstance(item, dict):
                raise ValueError("Every step must be an object.")

            step_id = item.get("id")
            description = item.get("description")
            action = item.get("action")
            risk = item.get("risk")
            expected_result = item.get("expected_result")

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

            steps.append(
                PlanStep(
                    id=step_id,
                    description=description.strip(),
                    action=action.strip(),
                    risk=risk,
                    expected_result=expected_result.strip()
                )
            )

        return ParsedPlanningResponse(
            status=status,
            task_summary=summary.strip(),
            clarification_question=None,
            steps=tuple(steps)
        )
