
import unittest

from app.ai.gemini_client import GeminiClient


class TestGeminiClient(unittest.TestCase):

    def test_gemini_connection(self):

        gemini = GeminiClient()

        response = gemini.generate_response(
            "Reply with exactly these words: "
            "Gemini connection successful."
        )

        self.assertIsInstance(response, str)
        self.assertGreater(len(response.strip()), 0)

        print("\nGemini response:", response)


if __name__ == "__main__":
    unittest.main()
