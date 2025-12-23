from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    openrouter_api_key: str = Field(..., env="OPENROUTER_API_KEY")
    generation_model: str = Field(
        "google/gemini-2.0-flash-001", env="SLIDER_GENERATION_MODEL"
    )
    image_model: str = Field("google/gemini-2.5-flash-image", env="SLIDER_IMAGE_MODEL")

    # Slide settings
    default_width: int = 1600
    default_height: int = 1200

    # Project paths
    base_dir: Path = Path(__file__).parent.parent.parent
    prompts_dir: Path = base_dir / "prompts"
    templates_dir: Path = Path(__file__).parent / "templates"
    output_dir: Path = base_dir / "output"


settings = Settings()
