import os
import unittest
from unittest.mock import patch

from app.services.secret_store import SecretStore


class TestSecretStore(unittest.TestCase):

    def test_get_api_key_from_environment(self):
        with patch.dict(
            os.environ,
            {"GEMINI_API_KEY": "test-key"},
            clear=False
        ):
            self.assertEqual(
                SecretStore().get_api_key(),
                "test-key"
            )

    def test_get_openai_api_key_from_environment(self):
        with patch.dict(
            os.environ,
            {"OPENAI_API_KEY": "openai-test-key"},
            clear=False
        ):
            self.assertEqual(
                SecretStore().get_api_key("openai"),
                "openai-test-key"
            )

    def test_reject_empty_api_key(self):
        with self.assertRaises(ValueError):
            SecretStore().set_api_key("")


if __name__ == "__main__":
    unittest.main()
