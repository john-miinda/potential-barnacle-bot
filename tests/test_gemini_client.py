
import unittest
import os

from app.ai.gemini_client import GeminiClient


class TestGeminiClient(unittest.TestCase):

    @unittest.skipUnless(
        os.getenv("GEMINI_API_KEY"),
        "Requires GEMINI_API_KEY"
    )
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
