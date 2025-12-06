"""
LLM Service Module
Quản lý việc tương tác với Language Model (Ollama và Google Gemini)
"""
from typing import Optional, Union
from langchain_community.llms import Ollama
from langchain_core.prompts import PromptTemplate
from langchain_core.language_models.base import BaseLanguageModel

# Import Gemini (có thể không được cài)
try:
    from langchain_google_genai import ChatGoogleGenerativeAI
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False


class LLMProvider:
    """Enum-like class cho LLM providers"""
    OLLAMA = "ollama"
    GEMINI = "gemini"


class LLMService:
    """Service class để quản lý LLM (hỗ trợ Ollama và Gemini)"""
    
    def __init__(
        self,
        provider: str = LLMProvider.OLLAMA,
        # Ollama config
        ollama_model: str = "llama3:latest",
        ollama_temperature: float = 0.1,
        ollama_num_predict: int = 256,
        # Gemini config
        gemini_api_key: str = None,
        gemini_model: str = "gemini-2.0-flash",
        gemini_temperature: float = 0.1,
        gemini_max_tokens: int = 1024,
    ):
        """
        Khởi tạo LLM Service
        
        Args:
            provider: Provider sử dụng ('ollama' hoặc 'gemini')
            ollama_model: Tên model Ollama
            ollama_temperature: Temperature cho Ollama
            ollama_num_predict: Số token tối đa cho Ollama
            gemini_api_key: API key cho Google Gemini
            gemini_model: Tên model Gemini
            gemini_temperature: Temperature cho Gemini
            gemini_max_tokens: Số token tối đa cho Gemini
        """
        self.provider = provider
        
        # Ollama config
        self.ollama_model = ollama_model
        self.ollama_temperature = ollama_temperature
        self.ollama_num_predict = ollama_num_predict
        
        # Gemini config
        self.gemini_api_key = gemini_api_key
        self.gemini_model = gemini_model
        self.gemini_temperature = gemini_temperature
        self.gemini_max_tokens = gemini_max_tokens
        
        self._llm = None
    
    @property
    def current_model(self) -> str:
        """Trả về tên model hiện tại"""
        if self.provider == LLMProvider.GEMINI:
            return f"Gemini ({self.gemini_model})"
        return f"Ollama ({self.ollama_model})"
    
    @property
    def llm(self) -> BaseLanguageModel:
        """Lazy loading LLM"""
        if self._llm is None:
            self._llm = self._load_llm()
        return self._llm
    
    def _load_llm(self) -> BaseLanguageModel:
        """Load LLM model dựa trên provider"""
        if self.provider == LLMProvider.GEMINI:
            return self._load_gemini()
        return self._load_ollama()
    
    def _load_ollama(self) -> Ollama:
        """Load Ollama model"""
        return Ollama(
            model=self.ollama_model,
            temperature=self.ollama_temperature,
            num_predict=self.ollama_num_predict,
        )
    
    def _load_gemini(self) -> "ChatGoogleGenerativeAI":
        """Load Google Gemini model"""
        if not GEMINI_AVAILABLE:
            raise ImportError(
                "langchain-google-genai chưa được cài đặt. "
                "Chạy: pip install langchain-google-genai"
            )
        
        if not self.gemini_api_key:
            raise ValueError(
                "GEMINI_API_KEY chưa được cấu hình. "
                "Sử dụng lệnh !setkey <api_key> để cấu hình."
            )
        
        return ChatGoogleGenerativeAI(
            model=self.gemini_model,
            google_api_key=self.gemini_api_key,
            temperature=self.gemini_temperature,
            max_output_tokens=self.gemini_max_tokens,
        )
    
    def switch_provider(self, provider: str, api_key: str = None) -> str:
        """
        Chuyển đổi LLM provider
        
        Args:
            provider: Provider mới ('ollama' hoặc 'gemini')
            api_key: API key (chỉ cần cho Gemini)
            
        Returns:
            Thông báo kết quả
        """
        provider = provider.lower()
        
        if provider == LLMProvider.GEMINI:
            if api_key:
                self.gemini_api_key = api_key
            if not self.gemini_api_key:
                raise ValueError("Cần cung cấp GEMINI_API_KEY")
        
        self.provider = provider
        self._llm = None  # Reset để reload
        
        # Test load
        _ = self.llm
        
        return f"Đã chuyển sang {self.current_model}"
    
    def set_gemini_key(self, api_key: str):
        """
        Cập nhật Gemini API key
        
        Args:
            api_key: API key mới
        """
        self.gemini_api_key = api_key
        if self.provider == LLMProvider.GEMINI:
            self._llm = None  # Reset để reload với key mới
    
    def reload(
        self,
        provider: str = None,
        model_name: str = None,
        temperature: float = None,
        api_key: str = None
    ):
        """Reload LLM với config mới"""
        if provider:
            self.provider = provider.lower()
        
        if self.provider == LLMProvider.GEMINI:
            if model_name:
                self.gemini_model = model_name
            if temperature is not None:
                self.gemini_temperature = temperature
            if api_key:
                self.gemini_api_key = api_key
        else:
            if model_name:
                self.ollama_model = model_name
            if temperature is not None:
                self.ollama_temperature = temperature
        
        self._llm = self._load_llm()
        return self._llm
    
    @staticmethod
    def create_prompt_template(template: str) -> PromptTemplate:
        """
        Tạo prompt template
        
        Args:
            template: Chuỗi template với {context} và {question}
            
        Returns:
            PromptTemplate object
        """
        return PromptTemplate(
            input_variables=["context", "question"],
            template=template
        )
    
    def generate(self, prompt: str) -> str:
        """
        Generate text từ prompt
        
        Args:
            prompt: Input prompt
            
        Returns:
            Generated text
        """
        result = self.llm.invoke(prompt)
        # Xử lý output khác nhau giữa các provider
        if hasattr(result, 'content'):
            return result.content
        return str(result)
