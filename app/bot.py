"""
Discord Bot Main Module
Khởi tạo và cấu hình Discord Bot
"""
import discord
from discord.ext import commands

from .config import Config, get_config, LLMProvider
from .services import LLMService, VectorDBService, RAGService, FileService
from .services.llm_service import LLMProvider as LLMProviderService
from .cogs import QACog, FileCog, AdminCog


class RAGBot(commands.Bot):
    """Custom Discord Bot class với RAG capabilities"""
    
    def __init__(self, config: Config = None):
        """
        Khởi tạo RAG Bot
        
        Args:
            config: Configuration object
        """
        self.config = config or get_config()
        
        # Setup intents
        intents = discord.Intents.default()
        intents.message_content = True
        
        # Initialize parent class
        super().__init__(
            command_prefix=self.config.COMMAND_PREFIX,
            intents=intents,
            help_command=commands.DefaultHelpCommand(
                no_category='Khác'
            )
        )
        
        # Services (sẽ được khởi tạo trong setup_hook)
        self.llm_service = None
        self.vector_db_service = None
        self.rag_service = None
        self.file_service = None
    
    async def setup_hook(self):
        """Hook được gọi trước khi bot start - dùng để setup"""
        print("🔧 Đang khởi tạo services...")
        
        # Khởi tạo services
        self._init_services()
        
        # Load cogs
        await self._load_cogs()
        
        print("✅ Đã sẵn sàng!")
    
    def _init_services(self):
        """Khởi tạo các services"""
        # LLM Service - hỗ trợ cả Ollama và Gemini
        print("  📦 Loading LLM Service...")
        
        # Xác định provider
        provider = LLMProviderService.OLLAMA
        if self.config.LLM_PROVIDER == LLMProvider.GEMINI:
            provider = LLMProviderService.GEMINI
        
        self.llm_service = LLMService(
            provider=provider,
            # Ollama config
            ollama_model=self.config.OLLAMA_MODEL,
            ollama_temperature=self.config.OLLAMA_TEMPERATURE,
            ollama_num_predict=self.config.OLLAMA_NUM_PREDICT,
            # Gemini config
            gemini_api_key=self.config.GEMINI_API_KEY,
            gemini_model=self.config.GEMINI_MODEL,
            gemini_temperature=self.config.GEMINI_TEMPERATURE,
            gemini_max_tokens=self.config.GEMINI_MAX_TOKENS,
        )
        print(f"  ✅ LLM: {self.llm_service.current_model}")
        
        # Vector DB Service
        print("  📦 Loading Vector DB Service (Qdrant)...")
        self.vector_db_service = VectorDBService(
            vector_db_path=str(self.config.VECTOR_DB_PATH),
            embedding_model=self.config.EMBEDDING_MODEL,
            chunk_size=self.config.CHUNK_SIZE,
            chunk_overlap=self.config.CHUNK_OVERLAP,
            qdrant_url=self.config.QDRANT_URL if self.config.QDRANT_URL else None,
            qdrant_api_key=self.config.QDRANT_API_KEY if self.config.QDRANT_API_KEY else None
        )
        
        # Load vector database
        try:
            self.vector_db_service.load()
            print("  ✅ Vector DB loaded!")
        except FileNotFoundError:
            print("  ⚠️ Vector DB chưa tồn tại. Sử dụng !rebuild để tạo mới.")
        
        # RAG Service
        print("  📦 Loading RAG Service...")
        self.rag_service = RAGService(
            llm_service=self.llm_service,
            vector_db_service=self.vector_db_service,
            prompt_template=self.config.DEFAULT_PROMPT_TEMPLATE
        )
        
        # File Service
        print("  📦 Loading File Service...")
        self.file_service = FileService(
            data_path=str(self.config.DATA_PATH),
            max_file_size=self.config.MAX_FILE_SIZE
        )
    
    async def _load_cogs(self):
        """Load các cogs vào bot"""
        print("  🔌 Loading Cogs...")
        
        # QA Cog
        await self.add_cog(QACog(self, self.rag_service))
        print("    ✅ QACog loaded")
        
        # File Cog - truyền thêm vector_db_service
        await self.add_cog(FileCog(self, self.file_service, self.vector_db_service))
        print("    ✅ FileCog loaded")
        
        # Admin Cog - truyền thêm llm_service
        await self.add_cog(AdminCog(
            self, 
            self.rag_service, 
            self.vector_db_service,
            self.llm_service,
            self.config
        ))
        print("    ✅ AdminCog loaded")
    
    async def on_ready(self):
        """Event handler khi bot đã kết nối"""
        print(f"\n{'='*50}")
        print(f"🤖 {self.user} đã kết nối Discord!")
        print(f"📊 Bot đang hoạt động trên {len(self.guilds)} server(s)")
        print(f"{'='*50}\n")
    
    async def on_message(self, message: discord.Message):
        """Event handler khi có tin nhắn mới"""
        # Bỏ qua tin nhắn từ chính bot
        if message.author == self.user:
            return
        
        # Xử lý commands
        await self.process_commands(message)
    
    async def on_command_error(self, ctx: commands.Context, error: commands.CommandError):
        """Global error handler cho commands"""
        if isinstance(error, commands.MissingRequiredArgument):
            await ctx.send(f"❌ Thiếu tham số: `{error.param.name}`\nSử dụng `!help {ctx.command}` để xem hướng dẫn.")
        elif isinstance(error, commands.CommandNotFound):
            await ctx.send(f"❌ Không tìm thấy lệnh. Sử dụng `!help` để xem danh sách lệnh.")
        elif isinstance(error, commands.CommandOnCooldown):
            await ctx.send(f"⏳ Vui lòng đợi {error.retry_after:.1f}s trước khi sử dụng lệnh này.")
        else:
            await ctx.send(f"❌ Có lỗi xảy ra: {str(error)}")
            raise error


def create_bot(config: Config = None) -> RAGBot:
    """
    Factory function để tạo bot instance
    
    Args:
        config: Configuration object
        
    Returns:
        RAGBot instance
    """
    return RAGBot(config)
