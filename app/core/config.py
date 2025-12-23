import os
from pydantic import PostgresDsn, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    DB_USER: str = "user"
    DB_PASS: str = "app"
    DB_HOST: str = "0.0.0.0"
    DB_PORT: int =54327437 
    DB_NAME: str = "db"

    @property
    def DATABASE_URL(self) -> str:
        # We assemble the URL dynamically to ensure the format is always correct
        return f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASS}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    UPLOAD_DIR: str = "./uploads"
    # IMPORTANT: embedding dimension MUST match your DB column VECTOR(dim)
    # For demo, keep it small (e.g. 8 or 64). For real embeddings, set 1536/3072 accordingly.
    EMBEDDING_DIM: int = int(os.getenv("EMBEDDING_DIM", "8"))

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()

