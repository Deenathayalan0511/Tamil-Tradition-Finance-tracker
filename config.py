
from pydantic_settings import BaseSettings
 
 
class Settings(BaseSettings):
    # ── Database ──────────────────────────────────────────
    DATABASE_URL: str = "postgresql://postgres:Deena2002@localhost:5432/moii_manager"
 
    # ── JWT ───────────────────────────────────────────────
    SECRET_KEY: str        = "change_this_secret_key_in_production"
    ALGORITHM: str         = "HS256"
 
    # Access token expires in 30 minutes
    ACCESS_TOKEN_EXPIRE_MINUTES: int  = 30
 
    # Refresh token expires in 7 days
    REFRESH_TOKEN_EXPIRE_DAYS: int    = 7
 
    class Config:
        env_file = ".env"
        extra    = "ignore"
 
 
settings = Settings()