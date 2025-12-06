"""
Configuration Module
Chứa tất cả cấu hình của ứng dụng
"""
import os
from pathlib import Path
from enum import Enum
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class LLMProvider(Enum):
    """Enum cho các LLM providers"""
    OLLAMA = "ollama"
    GEMINI = "gemini"


class Config:
    """Base configuration class"""
    
    # Đường dẫn gốc của project
    BASE_DIR = Path(__file__).resolve().parent.parent
    
    # Data paths
    DATA_PATH = BASE_DIR / "data"
    VECTOR_DB_PATH = BASE_DIR / "vectorstore" / "qdrant_db"
    MODELS_PATH = BASE_DIR / "models"
    
    # Qdrant Config (optional - for cloud/remote mode)
    QDRANT_URL = os.getenv("QDRANT_URL", "")  # Empty = local mode
    QDRANT_API_KEY = os.getenv("QDRANT_API_KEY", "")
    
    # Discord Bot Config
    DISCORD_TOKEN = os.getenv("DISCORD_TOKEN", "YOUR_DISCORD_BOT_TOKEN")
    COMMAND_PREFIX = "!"
    
    # LLM Provider Config
    LLM_PROVIDER = LLMProvider.OLLAMA  # Default provider: ollama hoặc gemini
    
    # Ollama Config
    OLLAMA_MODEL = "llama3:latest"
    OLLAMA_TEMPERATURE = 0.1
    OLLAMA_NUM_PREDICT = 256
    
    # Google Gemini Config
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = "gemini-2.0-flash"  # gemini-1.5-flash, gemini-1.5-pro, gemini-2.0-flash
    GEMINI_TEMPERATURE = 0.1
    GEMINI_MAX_TOKENS = 1024
    
    # Legacy aliases (để tương thích ngược)
    @property
    def LLM_MODEL(self):
        if self.LLM_PROVIDER == LLMProvider.GEMINI:
            return self.GEMINI_MODEL
        return self.OLLAMA_MODEL
    
    @property
    def LLM_TEMPERATURE(self):
        if self.LLM_PROVIDER == LLMProvider.GEMINI:
            return self.GEMINI_TEMPERATURE
        return self.OLLAMA_TEMPERATURE
    
    # Embedding Config
    EMBEDDING_MODEL = "nomic-embed-text:latest"
    
    # RAG Config
    CHUNK_SIZE = 512
    CHUNK_OVERLAP = 50
    RETRIEVER_K = 3  # Số lượng documents trả về
    
    # File Config
    MAX_FILE_SIZE = 8 * 1024 * 1024  # 8MB - Discord limit
    ALLOWED_TEXT_EXTENSIONS = ['.txt', '.md', '.json', '.csv', '.py', '.js', '.html', '.css']
    ALLOWED_DOCUMENT_EXTENSIONS = ['.pdf', '.docx', '.txt', '.md']
    
    # Prompt Template
    DEFAULT_PROMPT_TEMPLATE = """Sử dụng thông tin sau đây để trả lời câu hỏi. Nếu bạn không biết câu trả lời, hãy nói không biết, đừng cố tạo ra câu trả lời.

Context: {context}

Question: {question}

Answer:"""


class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True


class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False


# Config mapping
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}


def get_config(env=None):
    """Get configuration based on environment"""
    if env is None:
        env = os.getenv('FLASK_ENV', 'default')
    return config.get(env, config['default'])()
