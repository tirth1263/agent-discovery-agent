from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    registry_base_url: str = "https://hol.org/registry"
    nebius_api_key: str | None = None
    nebius_model: str = "Qwen/Qwen3-30B-A3B-Instruct-2507"
    nebius_base_url: str = "https://api.tokenfactory.nebius.com/v1/"


def load_settings() -> Settings:
    load_dotenv()
    return Settings(
        registry_base_url=os.getenv("REGISTRY_BROKER_BASE_URL", Settings.registry_base_url),
        nebius_api_key=os.getenv("NEBIUS_API_KEY"),
        nebius_model=os.getenv("NEBIUS_MODEL", Settings.nebius_model),
        nebius_base_url=os.getenv("NEBIUS_BASE_URL", Settings.nebius_base_url),
    )
