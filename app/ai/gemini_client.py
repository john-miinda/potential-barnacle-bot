
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors
from app.services.secret_store import SecretStore


class GeminiClient:

    def __init__(self):
        load_dotenv()

        self.api_key = (
            os.getenv("GEMINI_API_KEY")
            or SecretStore().get_api_key()
        )

        if not self.api_key:
            raise ValueError(
                "GEMINI_API_KEY was not found. "
                "Set it in the environment or application secret store."
            )

        self.client = genai.Client(api_key=self.api_key)
        self.model = "gemini-3.8-flash"

        self.max_retries = 3

    def generate_response(self, prompt):

        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        for attempt in range(self.max_retries):

            try:
                interaction = self.client.interactions.create(
                    model=self.model,
                    input=prompt,
                    store=False
                )

                response = interaction.output_text

                if not response:
                    raise RuntimeError(
                        "Gemini returned an empty response."
                    )

                return response

            except errors.APIError as error:

                if error.code not in (429, 500, 502, 503, 504):
                    raise

                if attempt == self.max_retries - 1:
                    raise

                wait_time = 2 ** (attempt + 1)

                print(
                    f"Gemini temporarily unavailable. "
                    f"Retrying in {wait_time} seconds..."
                )

                time.sleep(wait_time)

        raise RuntimeError("Gemini request failed.")
