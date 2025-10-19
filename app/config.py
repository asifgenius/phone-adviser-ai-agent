import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./samsung_phones.db")
    POSTGRES_URL = os.getenv("POSTGRES_URL", "postgresql://username:password@localhost:5432/samsung_phones")
    
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    
    API_HOST = os.getenv("API_HOST", "0.0.0.0")
    API_PORT = int(os.getenv("API_PORT", 8000))
    DEBUG = os.getenv("DEBUG", "True").lower() == "true"
    
    CHROMA_PERSIST_DIRECTORY = os.getenv("CHROMA_PERSIST_DIRECTORY", "./chroma_db")
    
    REQUEST_DELAY = int(os.getenv("REQUEST_DELAY", 1))
    MAX_RETRIES = int(os.getenv("MAX_RETRIES", 3))

settings = Settings()