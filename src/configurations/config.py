"""
Configurations file for environment variables.

This module defines settings classes for the services used by the
LKG Pilot application. All secrets are loaded from environment
variables (see .env.example).
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class OpenAISettings(BaseSettings):
    """
    Settings for the OpenAI API.

    Attributes:
        API_KEY: API key for OpenAI.
        MODEL_NAME: Model identifier (e.g. gpt-4o-mini).
        EMBEDDINGS_MODEL_NAME: Embeddings model identifier.
    """

    model_config = SettingsConfigDict(env_prefix="OPENAI_")

    API_KEY: str
    MODEL_NAME: str
    EMBEDDINGS_MODEL_NAME: str


class OpenAISettings4o(BaseSettings):
    """
    Settings for the OpenAI GPT-4o model variant.

    Attributes:
        API_KEY: API key for OpenAI.
        MODEL_NAME_4o: GPT-4o model identifier.
        EMBEDDINGS_MODEL_NAME: Embeddings model identifier.
    """

    model_config = SettingsConfigDict(env_prefix="OPENAI_")

    API_KEY: str
    MODEL_NAME_4o: str
    EMBEDDINGS_MODEL_NAME: str


class Neo4jSettings(BaseSettings):
    """
    Settings for the Neo4j graph database.

    Attributes:
        URI: Connection URI (e.g. bolt://localhost:7687).
        USERNAME: Database username.
        PASSWORD: Database password.
    """

    model_config = SettingsConfigDict(env_prefix="NEO4J_")

    URI: str
    USERNAME: str
    PASSWORD: str


class PDFToTextSettings(BaseSettings):
    """
    Settings to determine which PDF-to-text extraction method to use.

    Attributes:
        PDF_TO_IMAGE: Set to "PYTESSERACT" (default for open-source usage).
    """

    PDF_TO_IMAGE: str = "PYTESSERACT"
