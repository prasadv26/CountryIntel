"""Application settings and configuration."""
import os
from typing import Optional, Tuple, Any
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Settings:
    """Application settings loaded from environment variables."""
    
    # OpenAI API Configuration (standard OpenAI)
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o")
    
    # DIAL/Azure OpenAI Configuration (Azure endpoint)
    DIAL_API_KEY: str = os.getenv("DIAL_API_KEY", "")
    DIAL_AZURE_ENDPOINT: str = os.getenv("DIAL_AZURE_ENDPOINT", "https://ai-proxy.lab.epam.com")
    DIAL_API_VERSION: str = os.getenv("DIAL_API_VERSION", "2024-02-01")
    DIAL_MODEL: str = os.getenv("DIAL_MODEL", "gpt-4o")
    
    # World Bank API (no key required for public data)
    WORLD_BANK_BASE_URL: str = "https://api.worldbank.org/v2"
    
    @classmethod
    def get_llm_provider(cls) -> str:
        """Determine which LLM provider to use based on available API keys.
        
        Priority: OpenAI > DIAL (Azure OpenAI)
        
        Returns:
            "openai" if OPENAI_API_KEY is set
            "dial" if DIAL_API_KEY is set
            "none" if no API key is configured
        """
        if cls.OPENAI_API_KEY:
            return "openai"
        elif cls.DIAL_API_KEY:
            return "dial"
        return "none"
    
    @classmethod
    def validate(cls) -> bool:
        """Validate that at least one LLM API key is configured."""
        provider = cls.get_llm_provider()
        if provider == "none":
            print("[WARNING] No LLM API key set. Please configure OPENAI_API_KEY or DIAL_API_KEY in .env file.")
            return False
        print(f"[OK] Using LLM provider: {provider.upper()}")
        return True


def get_llm_client() -> Tuple[Any, str, str]:
    """Get the appropriate LLM client based on configuration.
    
    Returns:
        Tuple of (client, model_name, provider_name)
        Returns (None, "", "none") if no API key is configured
    """
    provider = Settings.get_llm_provider()
    
    if provider == "openai":
        try:
            from openai import OpenAI
            client = OpenAI(api_key=Settings.OPENAI_API_KEY)
            model = Settings.OPENAI_MODEL
            print(f"[OK] Initialized OpenAI client with model: {model}")
            return client, model, "openai"
        except Exception as e:
            print(f"[ERROR] Failed to initialize OpenAI client: {e}")
            return None, "", "none"
    
    elif provider == "dial":
        try:
            from openai import AzureOpenAI
            client = AzureOpenAI(
                api_key=Settings.DIAL_API_KEY,
                api_version=Settings.DIAL_API_VERSION,
                azure_endpoint=Settings.DIAL_AZURE_ENDPOINT
            )
            model = Settings.DIAL_MODEL
            print(f"[OK] Initialized Azure OpenAI (DIAL) client with model: {model}")
            return client, model, "dial"
        except Exception as e:
            print(f"[ERROR] Failed to initialize DIAL client: {e}")
            return None, "", "none"
    
    return None, "", "none"


settings = Settings()
