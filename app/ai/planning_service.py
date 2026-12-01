
from app.ai.gemini_client import GeminiClient
from app.ai.prompt_manager import TaskPlanningPromptBuilder
from app.ai.response_parser import AIResponseParser


class AIPlanningService:

    def __init__(
        self,
        gemini_client=None,
        prompt_builder=None,
        response_parser=None
    ):
        self.gemini_client = (
            gemini_client or GeminiClient()
        )

        self.prompt_builder = (
            prompt_builder or TaskPlanningPromptBuilder()
        )

        self.response_parser = (
            response_parser or AIResponseParser()
        )

    def create_plan(self, task, clarification_history=None):

        if not isinstance(task, str) or not task.strip():
            raise ValueError("Task cannot be empty.")

        prompt = self.prompt_builder.build_prompt(
            task,
            clarification_history
        )

        ai_response = self.gemini_client.generate_response(
            prompt
        )

        parsed_response = self.response_parser.parse(
            ai_response
        )

        return parsed_response
