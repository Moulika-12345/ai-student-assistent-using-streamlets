import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    # Database Configurations
    MYSQL_USER: str = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD: str = os.getenv("MYSQL_PASSWORD", "password")
    MYSQL_DB: str = os.getenv("MYSQL_DB", "ai_assistant")
    MYSQL_HOST: str = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_PORT: str = os.getenv("MYSQL_PORT", "3306")

    DATABASE_URL: str = f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}"

    # Local Ollama LLM Centralized Configuration
    MODEL_NAME: str = os.getenv("MODEL_NAME", "llama3.2:latest")
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.3"))
    LLM_TOP_P: float = float(os.getenv("LLM_TOP_P", "0.9"))
    LLM_REPEAT_PENALTY: float = float(os.getenv("LLM_REPEAT_PENALTY", "1.1"))
    LLM_NUM_CTX: int = int(os.getenv("LLM_NUM_CTX", "8192"))
    LLM_SEED: int = int(os.getenv("LLM_SEED", "42"))
    LLM_TIMEOUT: int = int(os.getenv("LLM_TIMEOUT", "300"))

    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")

settings = Settings()

