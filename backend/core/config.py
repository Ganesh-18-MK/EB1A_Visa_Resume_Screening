from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Application
    APP_NAME: str
    APP_VERSION: str
    ENVIRONMENT: str

    # Server
    HOST: str
    PORT: int

    # Database
    DATABASE_URL: str

    # Storage
    UPLOAD_FOLDER: str
    EXTRACTED_FOLDER: str
    TEMP_FOLDER: str

    # Logging
    LOG_LEVEL: str

    # OCR
    TESSERACT_PATH: str

    # Document conversion
    LIBREOFFICE_PATH: str = "soffice"

    # Claude
    CLAUDE_API_KEY: str = ""
    CLAUDE_MODEL: str = "claude-sonnet-5"

    # Secret resolution backend. "env" reads CLAUDE_API_KEY above (current
    # local-dev default). Reserved values for later: "gcp", "aws", "vault" --
    # see backend/core/secrets.py for the single swap point.
    SECRET_BACKEND: str = "env"

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True
    )


settings = Settings()