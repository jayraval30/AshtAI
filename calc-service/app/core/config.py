"""
Calculation engine configuration and settings.
Configures Ayanamsa options, House systems, and versioned calculation presets.
"""
from pydantic_settings import BaseSettings

class CalcSettings(BaseSettings):
    ephe_path: str = "app/data"
    default_ayanamsa: str = "Lahiri"
    default_house_system: str = "WholeSign"
    default_dasha_system: str = "Vimshottari"
    internal_api_key: str = "dev-internal-key-12345"

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = CalcSettings()
# TODO: Add dynamic ayanamsa mode switching (Raman, Krishnamurti, Lahiri)
