from pydantic import BaseModel
from dotenv import load_dotenv
import os

load_dotenv()


class Settings(BaseModel):
    """
    Centralized application configuration.
    All values are loaded from environment variables.
    """

    # App
    app_env: str = os.getenv("APP_ENV", "dev")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")

    # API
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", 8000))

    # OpenAI
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    # Data
    data_dir: str = os.getenv("DATA_DIR", "data")

    @property
    def use_llm(self) -> bool:
        """
        Helper flag:
        - True  -> use OpenAI LLM
        - False -> fallback to rule-based logic
        """
        return bool(self.openai_api_key)


settings = Settings()
