"""
Configuration Management for Educational AI Platform

WHY WE NEED THIS:
1. Centralized settings - all configuration in one place
2. Environment-specific configs - dev vs production
3. Type safety - Pydantic validates types automatically
4. Documentation - settings are self-documenting

WHAT IS PYDANTIC SETTINGS:
- Extension of Pydantic BaseModel
- Automatically loads from environment variables
- Supports .env files
- Validates types and required fields

HOW IT WORKS:
1. Define settings class with type hints
2. Pydantic reads from environment variables
3. Falls back to default values
4. Validates everything on startup
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import Optional


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    USAGE:
        from backend.config import get_settings
        
        settings = get_settings()
        print(settings.ollama_model)  # Access settings
    
    ENVIRONMENT VARIABLES:
        Create a .env file in project root:
        
        OLLAMA_BASE_URL=http://localhost:11434
        OLLAMA_MODEL=llama3.1:8b
        MANIM_QUALITY=low
    """
    
    # ============================================================
    # OLLAMA / LLM SETTINGS
    # ============================================================
    
    ollama_base_url: str = Field(
        default="http://localhost:11434",
        description="Base URL for Ollama server"
    )
    # WHY: Ollama runs as a server, we need to know where to connect
    
    ollama_model: str = Field(
        default="qwen3.5:9b",
        description="Default LLM model to use for general tasks"
    )
    # WHY: We want to easily switch models without changing code
    # NOTE: 8B model is optimal for 4GB GPU
    
    # Multi-Model Support - Specialized models for different agents
    ollama_model_planner: str = Field(
        default="qwen3.5:9b",
        description="Model for planning and scene breakdown"
    )
    # WHY: Planning needs good reasoning, general model works well
    
    ollama_model_manim_code: str = Field(
        default="qwen3.5:9b",
        description="Model for Manim code generation (coding-specific)"
    )
    # WHY: Coding-specific models are better at generating syntactically correct code
    # deepseek-coder is optimized for code generation
    
    ollama_model_narration: str = Field(
        default="qwen3.5:9b",
        description="Model for narration script generation"
    )
    # WHY: Narration needs natural language, general model is better
    
    ollama_timeout: int = Field(
        default=120,
        description="Timeout for LLM requests in seconds"
    )
    # WHY: LLM generation can take time, we need reasonable timeout
    
    ollama_temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
        description="Temperature for LLM generation (0=deterministic, 2=creative)"
    )
    # WHY: Temperature controls randomness
    # 0.7 is good balance for educational content
    # ge/le are Pydantic validators (greater/less than or equal)
    
    # ============================================================
    # MANIM SETTINGS
    # ============================================================
    
    manim_quality: str = Field(
        default="low",
        description="Manim render quality: low, medium, high, 4k"
    )
    # WHY: Low quality for testing (fast), high for production
    
    manim_output_dir: str = Field(
        default="./media",
        description="Directory for Manim output videos"
    )
    # WHY: Need to know where videos are saved
    
    manim_frame_rate: int = Field(
        default=30,
        description="Frame rate for rendered videos"
    )
    # WHY: 30fps is standard for educational videos
    
    # ============================================================
    # API SETTINGS
    # ============================================================
    
    api_host: str = Field(
        default="0.0.0.0",
        description="API server host"
    )
    # WHY: 0.0.0.0 allows external connections
    
    api_port: int = Field(
        default=8000,
        description="API server port"
    )
    # WHY: Standard port for development
    
    api_reload: bool = Field(
        default=True,
        description="Auto-reload on code changes (dev only)"
    )
    # WHY: Makes development faster
    
    # ============================================================
    # LOGGING SETTINGS
    # ============================================================
    
    log_level: str = Field(
        default="INFO",
        description="Logging level: DEBUG, INFO, WARNING, ERROR"
    )
    # WHY: Control verbosity of logs
    
    # ============================================================
    # PYDANTIC CONFIGURATION
    # ============================================================
    
    model_config = SettingsConfigDict(
        env_file=".env",  # Load from .env file
        env_file_encoding="utf-8",
        case_sensitive=False,  # OLLAMA_MODEL = ollama_model
        extra="ignore"  # Ignore unknown env vars
    )
    # WHY: Tells Pydantic how to load settings


# ============================================================
# SINGLETON PATTERN
# ============================================================

_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """
    Get application settings (singleton pattern).
    
    WHY SINGLETON:
    - Settings loaded once at startup
    - Same instance used everywhere
    - Efficient (no repeated loading)
    
    USAGE:
        settings = get_settings()
        print(settings.ollama_model)
    
    Returns:
        Settings: Application settings instance
    """
    global _settings
    
    if _settings is None:
        _settings = Settings()
    
    return _settings


# ============================================================
# EXAMPLE USAGE
# ============================================================

if __name__ == "__main__":
    """
    Test the configuration system.
    
    RUN:
        python -m backend.config
    """
    
    settings = get_settings()
    
    print("=" * 60)
    print("CONFIGURATION LOADED")
    print("=" * 60)
    
    print("\n🤖 LLM Settings:")
    print(f"  Base URL: {settings.ollama_base_url}")
    print(f"  Model: {settings.ollama_model}")
    print(f"  Temperature: {settings.ollama_temperature}")
    print(f"  Timeout: {settings.ollama_timeout}s")
    
    print("\n🎬 Manim Settings:")
    print(f"  Quality: {settings.manim_quality}")
    print(f"  Output Dir: {settings.manim_output_dir}")
    print(f"  Frame Rate: {settings.manim_frame_rate} fps")
    
    print("\n🌐 API Settings:")
    print(f"  Host: {settings.api_host}")
    print(f"  Port: {settings.api_port}")
    print(f"  Auto-reload: {settings.api_reload}")
    
    print("\n📝 Logging:")
    print(f"  Level: {settings.log_level}")
    
    print("\n" + "=" * 60)
    print("✅ Configuration is valid!")
    print("=" * 60)


# ============================================================
# KEY LEARNINGS
# ============================================================

"""
WHAT YOU LEARNED:

1. **Pydantic Settings**:
   - Automatically loads from environment variables
   - Type validation (catches errors early)
   - Default values (works out of the box)
   - Documentation via Field descriptions

2. **Singleton Pattern**:
   - One instance shared across app
   - Efficient (load once, use everywhere)
   - Consistent (same config everywhere)

3. **Environment Variables**:
   - Separate config from code
   - Different settings for dev/prod
   - Secure (don't commit secrets to git)

4. **Type Hints**:
   - str, int, float, bool
   - Pydantic validates automatically
   - IDE autocomplete works better

NEXT STEPS:
- Create .env file for custom settings
- Use get_settings() in other modules
- Add more settings as needed (database, Redis, etc.)
"""
