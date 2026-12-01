
import os

from dotenv import load_dotenv

from app.ai.gemini_client import GeminiClient
from app.ai.openai_client import OpenAIClient
from app.ai.prompt_manager import TaskPlanningPromptBuilder
from app.ai.response_parser import AIResponseParser


def _create_ai_client():
    load_dotenv()
    provider = os.getenv("AI_PROVIDER", "gemini").strip().lower()

    if provider == "gemini":
        return GeminiClient()
    if provider == "openai":
        return OpenAIClient()

    raise ValueError(
        f"Unsupported AI_PROVIDER '{provider}'. "
        "Choose 'gemini' or 'openai'."
    )


class AIPlanningService:

    def __init__(
        self,
        ai_client=None,
        prompt_builder=None,
        response_parser=None
    ):
        self.ai_client = (
            ai_client if ai_client is not None else _create_ai_client()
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

        ai_response = self.ai_client.generate_response(
            prompt
        )

        parsed_response = self.response_parser.parse(
            ai_response
        )

        return parsed_response
