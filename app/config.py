"""Read server settings without putting any credentials into public state."""

from pathlib import Path
from typing import Literal
from pydantic import Field, SecretStr, PrivateAttr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    _model_errors: dict[str, str] = PrivateAttr(default_factory=dict)
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")
    llm_provider: Literal["gemini", "anthropic", "openai"] = "gemini"
    llm_mode: Literal["live", "record", "replay"] = "replay"
    gemini_api_key: SecretStr = SecretStr("")
    anthropic_api_key: SecretStr = SecretStr("")
    openai_api_key: SecretStr = SecretStr("")
    vision_model: str = ""
    reason_model: str = ""
    fast_model: str = ""
    llm_timeout_s: int = Field(45, ge=1, le=120)
    llm_max_retries: int = Field(3, ge=0, le=5)
    max_upload_mb: int = Field(10, ge=1, le=20)
    max_images: int = Field(3, ge=1, le=3)
    session_ttl_min: int = Field(120, ge=1)
    allow_full_solution: bool = True
    debug_panel: bool = False
    rate_limit_per_min: int = Field(30, ge=1)
    session_cap: int = 200

    @property
    def key(self):
        return getattr(self, self.llm_provider + "_api_key").get_secret_value()

    @property
    def setup_error(self):
        if self.llm_mode != "replay":
            if not self.key:
                return "Add your provider key in the server .env file, or open a sample notebook."
            if not all([self.reason_model, self.vision_model, self.fast_model]):
                return "Set the three model IDs in the server .env file, or open a sample notebook."
        return ""

    @property
    def reason(self):
        if self.llm_mode == "replay":
            return ""
        return self.setup_error or next(iter(self._model_errors.values()), "")


settings = Settings()
