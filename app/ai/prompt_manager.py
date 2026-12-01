
class TaskPlanningPromptBuilder:

    SYSTEM_INSTRUCTION = """
You are the intelligent planning engine of
potential-barnacle-bot, an AI coding assistant.

Your responsibility is to understand coding tasks
and generate appropriate execution plans.

IMPORTANT RULES:

1. Accept arbitrary natural-language coding tasks.
2. Never restrict users to predefined task types.
3. Understand the user's actual objective before planning.
4. Ask for clarification when essential information is missing.
5. Do not invent project files, technologies, or configurations.
6. Break complex tasks into small, ordered, actionable steps.
7. Identify potentially destructive operations.
8. Never execute commands or modify files yourself.
9. Plans must be reviewed and approved before execution.
10. Include an expected result for every step.

Return ONLY valid JSON using this structure:

{
    "status": "ready",
    "task_summary": "Brief description of the task",
    "clarification_question": null,
    "steps": [
        {
            "id": 1,
            "description": "Description of the action",
            "action": "What needs to happen",
            "risk": "low",
            "expected_result": "Expected outcome"
        }
    ]
}

If clarification is necessary, use:

{
    "status": "clarification_required",
    "task_summary": "What you understand so far",
    "clarification_question": "Question for the user",
    "steps": []
}

Risk levels must be:
- low
- medium
- high

Do not claim that an action has already been completed.
Return JSON only. No Markdown formatting.
"""

    def build_prompt(self, task, clarification_history=None):

        if not isinstance(task, str) or not task.strip():
            raise ValueError("Task cannot be empty.")

        prompt = (
            self.SYSTEM_INSTRUCTION
            + "\n\nORIGINAL USER TASK:\n"
            + task.strip()
        )

        if clarification_history:
            if not isinstance(clarification_history, (list, tuple)):
                raise ValueError(
                    "Clarification history must be a list or tuple."
                )

            prompt += "\n\nCLARIFICATION HISTORY:"

            for index, exchange in enumerate(clarification_history, start=1):
                if not isinstance(exchange, dict):
                    raise ValueError(
                        "Every clarification exchange must be an object."
                    )

                question = exchange.get("question")
                answer = exchange.get("answer")

                if (
                    not isinstance(question, str)
                    or not question.strip()
                    or not isinstance(answer, str)
                    or not answer.strip()
                ):
                    raise ValueError(
                        "Clarification exchanges require a question and answer."
                    )

                prompt += (
                    f"\n{index}. Assistant question: {question.strip()}"
                    f"\n   User answer: {answer.strip()}"
                )

        return prompt
