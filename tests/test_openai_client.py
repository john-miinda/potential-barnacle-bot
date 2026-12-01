import os
import unittest
from unittest.mock import Mock, patch

from app.ai.openai_client import OpenAIClient


class TestOpenAIClient(unittest.TestCase):

    @patch("app.ai.openai_client.OpenAI")
    def test_generate_response(self, openai_constructor):
        openai_constructor.return_value.responses.create.return_value = (
            Mock(output_text="OpenAI response")
        )

        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            client = OpenAIClient()

        self.assertEqual(
            client.generate_response("Test prompt"),
            "OpenAI response"
        )
        openai_constructor.assert_called_once_with(
            api_key="test-key",
            timeout=60.0,
            max_retries=1
        )
        client.client.responses.create.assert_called_once_with(
            model="gpt-4.1-mini",
            input="Test prompt",
            store=False
        )

    def test_reject_empty_prompt(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            client = OpenAIClient()

        with self.assertRaises(ValueError):
            client.generate_response(" ")

    def test_require_api_key(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, "OPENAI_API_KEY"):
                OpenAIClient()


if __name__ == "__main__":
    unittest.main()
