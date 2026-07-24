"""
Secret resolution for sensitive config values (currently just CLAUDE_API_KEY).

Today this reads from environment variables via .env / Settings, which is
fine for local development (.env is gitignored and never committed to the
repo). get_claude_api_key() is the single swap point for wiring in a real
secret manager (GCP Secret Manager, AWS Secrets Manager, Vault, etc.) once a
deployment target is chosen -- callers (ClaudeService, ClaudeExtractor) go
through this function rather than reading settings.CLAUDE_API_KEY directly,
so that swap is a one-file change instead of a search-and-replace.

Example of what wiring in GCP Secret Manager later would look like:

    from google.cloud import secretmanager

    def get_claude_api_key() -> str:
        if settings.SECRET_BACKEND == "gcp":
            client = secretmanager.SecretManagerServiceClient()
            path = client.secret_version_path(
                settings.GCP_PROJECT_ID, "claude-api-key", "latest"
            )
            return client.access_secret_version(name=path).payload.data.decode()
        return settings.CLAUDE_API_KEY
"""

from backend.core.config import settings


def get_claude_api_key() -> str:
    """Return the Anthropic API key for the currently configured backend.

    SECRET_BACKEND="env" (the default): read CLAUDE_API_KEY from .env /
    environment variables, as today.

    Any other value is reserved for a future real secret-manager
    integration and currently just falls back to the env var too, so
    setting it early doesn't break anything -- it's a no-op until the
    corresponding branch above is implemented.
    """
    return settings.CLAUDE_API_KEY
