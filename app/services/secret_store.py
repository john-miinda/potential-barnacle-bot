import os


class SecretStore:

    SERVICE_NAME = "PotentialBarnacleBot"
    GEMINI_API_KEY_NAME = "gemini-api-key"
    OPENAI_API_KEY_NAME = "openai-api-key"

    @classmethod
    def _api_key_names(cls, provider):
        names = {
            "gemini": ("GEMINI_API_KEY", cls.GEMINI_API_KEY_NAME),
            "openai": ("OPENAI_API_KEY", cls.OPENAI_API_KEY_NAME),
        }

        try:
            return names[provider.strip().lower()]
        except (AttributeError, KeyError) as error:
            raise ValueError(
                "Provider must be 'gemini' or 'openai'."
            ) from error

    def get_api_key(self, provider="gemini"):
        environment_name, keyring_name = self._api_key_names(provider)
        key = os.getenv(environment_name)
        if key:
            return key

        try:
            import keyring
            return keyring.get_password(
                self.SERVICE_NAME,
                keyring_name
            )
        except Exception:
            return None

    def set_api_key(self, api_key, provider="gemini"):
        if not isinstance(api_key, str) or not api_key.strip():
            raise ValueError("API key cannot be empty.")

        _, keyring_name = self._api_key_names(provider)
        try:
            import keyring
            keyring.set_password(
                self.SERVICE_NAME,
                keyring_name,
                api_key.strip()
            )
            return True
        except Exception as error:
            raise RuntimeError(
                f"Could not store API key securely: {error}"
            ) from error

    def delete_api_key(self, provider="gemini"):
        _, keyring_name = self._api_key_names(provider)
        try:
            import keyring
            keyring.delete_password(
                self.SERVICE_NAME,
                keyring_name
            )
            return True
        except Exception:
            return False
