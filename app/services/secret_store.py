import os


class SecretStore:

    SERVICE_NAME = "PotentialBarnacleBot"
    GEMINI_API_KEY_NAME = "gemini-api-key"

    def get_api_key(self):
        key = os.getenv("GEMINI_API_KEY")
        if key:
            return key

        try:
            import keyring
            return keyring.get_password(
                self.SERVICE_NAME,
                self.GEMINI_API_KEY_NAME
            )
        except Exception:
            return None

    def set_api_key(self, api_key):
        if not isinstance(api_key, str) or not api_key.strip():
            raise ValueError("API key cannot be empty.")

        try:
            import keyring
            keyring.set_password(
                self.SERVICE_NAME,
                self.GEMINI_API_KEY_NAME,
                api_key.strip()
            )
            return True
        except Exception as error:
            raise RuntimeError(
                f"Could not store API key securely: {error}"
            ) from error

    def delete_api_key(self):
        try:
            import keyring
            keyring.delete_password(
                self.SERVICE_NAME,
                self.GEMINI_API_KEY_NAME
            )
            return True
        except Exception:
            return False
