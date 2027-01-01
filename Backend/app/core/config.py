import os

class Settings:
    PROJECT_NAME: str = os.getenv("PROJECT_NAME", "ThreatForge AI")
    API_V1_PREFIX: str = "/api/v1"
    BACKEND_HOST: str = os.getenv("BACKEND_HOST", "127.0.0.1")
    BACKEND_PORT: int = int(os.getenv("BACKEND_PORT", "8000"))
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./threatforge.db")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "threatforge-dev-secret")
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

settings = Settings()