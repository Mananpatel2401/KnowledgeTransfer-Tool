"""Application configuration via environment variables.

Uses Pydantic BaseSettings for type-safe configuration with
automatic .env file loading and environment variable override.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables.

    Attributes:
        APP_NAME: Display name of the application.
        APP_VERSION: Semantic version string.
        LOG_LEVEL: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL).
        CORS_ORIGINS: List of allowed CORS origins.
        SQLITE_DB_PATH: File path for the SQLite database.
        JWT_SECRET_KEY: Secret key for JWT token signing.
        JWT_ALGORITHM: Algorithm used for JWT encoding.
        JWT_EXPIRATION_MINUTES: Token expiration time in minutes.
        QDRANT_HOST: Hostname for the Qdrant vector database.
        QDRANT_PORT: Port number for Qdrant REST API.
        OLLAMA_HOST: Hostname for the Ollama LLM server.
        OLLAMA_PORT: Port number for Ollama API.
    """

    APP_NAME: str = "Knowledge Transfer Platform"
    APP_VERSION: str = "0.1.0"
    LOG_LEVEL: str = "INFO"

    # CORS
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",  # User Frontend
        "http://localhost:3001",  # Admin Frontend
    ]

    # Database
    SQLITE_DB_PATH: str = "./data/kt.db"

    # Auth
    JWT_SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_MINUTES: int = 60

    # Vector DB
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333

    # LLM
    OLLAMA_HOST: str = "localhost"
    OLLAMA_PORT: int = 11434

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
