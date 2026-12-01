import os

from dotenv import load_dotenv
from openai import OpenAI

from app.services.secret_store import SecretStore


class OpenAIClient:

    def __init__(self):
        load_dotenv()

        self.api_key = SecretStore().get_api_key("openai")

        if not self.api_key:
            raise ValueError(
                "OPENAI_API_KEY was not found. "
                "Set it in the environment or application secret store."
            )

        self.client = OpenAI(
            api_key=self.api_key,
            timeout=60.0,
            max_retries=1
        )
        self.model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

    def generate_response(self, prompt):
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        response = self.client.responses.create(
            model=self.model,
            input=prompt,
            store=False
        )

        if not response.output_text:
            raise RuntimeError("OpenAI returned an empty response.")

        return response.output_text
