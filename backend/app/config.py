import os

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./knowshare.db")
JWT_SECRET = os.environ.get("JWT_SECRET", "dev-only-secret-change-me")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.environ.get("JWT_EXPIRE_MINUTES", "1440"))
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
REDIS_URL = os.environ.get("REDIS_URL", "")  # optional; not required locally
MODERATION_THRESHOLD = float(os.environ.get("MODERATION_THRESHOLD", "0.5"))
