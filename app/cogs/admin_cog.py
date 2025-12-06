"""
Admin Cog Module
Commands quản trị và tiện ích
"""
import asyncio
import discord
from discord.ext import commands

from ..services import RAGService, VectorDBService, LLMService
from ..services.llm_service import LLMProvider
from ..config import Config


class AdminCog(commands.Cog, name="Quản trị"):
    """Cog chứa các commands quản trị"""
    
    def __init__(self, bot: commands.Bot, 
                 rag_service: RAGService,
                 vector_db_service: VectorDBService,
                 llm_service: LLMService,
                 config: Config):
        self.bot = bot
        self.rag_service = rag_service
        self.vector_db_service = vector_db_service
        self.llm_service = llm_service
        self.config = config
    
    @commands.command(name='ping', help='Kiểm tra bot còn sống không')
    async def ping(self, ctx: commands.Context):
        """Kiểm tra độ trễ của bot"""
        await ctx.send(f'🏓 Pong! Độ trễ: {round(self.bot.latency * 1000)}ms')
    
    @commands.command(name='info', help='Thông tin về bot')
    async def info(self, ctx: commands.Context):
        """Hiển thị thông tin về bot"""
        embed = discord.Embed(
            title="🤖 RAG Chatbot",
            description="Bot hỏi đáp sử dụng RAG (Retrieval-Augmented Generation)",
            color=discord.Color.blue()
        )
        embed.add_field(name="LLM Model", value=self.llm_service.current_model, inline=True)
        embed.add_field(name="Embedding", value=self.config.EMBEDDING_MODEL, inline=True)
        embed.add_field(name="Vector DB", value="Qdrant", inline=True)
        embed.add_field(
            name="🔍 Hỏi đáp",
            value="• `!hoi <câu hỏi>` - Đặt câu hỏi\n• `!chat <câu hỏi>` - Chat với bot\n• `!context <câu hỏi>` - Xem context",
            inline=False
        )
        embed.add_field(
            name="📁 Quản lý File",
            value="• `!files` - Xem danh sách file\n• `!view <tên file>` - Xem nội dung file\n• `!upload` - Upload file\n• `!index <tên file>` - Index file vào DB\n• `!indexed` - Xem files đã index\n• `!delete <tên file>` - Xóa file",
            inline=False
        )
        embed.add_field(
            name="🔧 LLM Commands",
            value="• `!setkey <api_key>` - Đặt Gemini API key\n• `!usellm <ollama|gemini>` - Chuyển đổi LLM\n• `!llminfo` - Xem thông tin LLM",
            inline=False
        )
        embed.add_field(
            name="⚙️ Quản trị",
            value="• `!rebuild` - Rebuild vector DB\n• `!ping` - Kiểm tra bot\n• `!status` - Trạng thái hệ thống\n• `!help` - Xem trợ giúp",
            inline=False
        )
        await ctx.send(embed=embed)
    
    # ========== LLM MANAGEMENT COMMANDS ==========
    
    @commands.command(name='setkey', help='Đặt Gemini API key. Ví dụ: !setkey YOUR_API_KEY')
    async def set_gemini_key(self, ctx: commands.Context, api_key: str):
        """Đặt Gemini API key"""
        try:
            # Xóa tin nhắn chứa API key để bảo mật
            try:
                await ctx.message.delete()
            except:
                pass
            
            self.llm_service.set_gemini_key(api_key)
            
            embed = discord.Embed(
                title="🔑 Đã cập nhật API Key!",
                description="Gemini API key đã được cấu hình.\nSử dụng `!usellm gemini` để chuyển sang Gemini.",
                color=discord.Color.green()
            )
            await ctx.send(embed=embed)
            
        except Exception as e:
            await ctx.send(f"❌ Lỗi: {str(e)}")
    
    @commands.command(name='usellm', help='Chuyển đổi LLM. Ví dụ: !usellm gemini hoặc !usellm ollama')
    async def switch_llm(self, ctx: commands.Context, provider: str):
        """Chuyển đổi giữa các LLM provider"""
        async with ctx.typing():
            try:
                provider = provider.lower()
                
                if provider not in [LLMProvider.OLLAMA, LLMProvider.GEMINI]:
                    await ctx.send(f"❌ Provider không hợp lệ! Chọn: `ollama` hoặc `gemini`")
                    return
                
                # Chuyển đổi provider
                loop = asyncio.get_event_loop()
                result = await loop.run_in_executor(
                    None,
                    self.llm_service.switch_provider,
                    provider,
                    None
                )
                
                # Reload RAG chain
                self.rag_service.reload()
                
                embed = discord.Embed(
                    title="🔄 Đã chuyển đổi LLM!",
                    description=result,
                    color=discord.Color.green()
                )
                await ctx.send(embed=embed)
                
            except ValueError as e:
                await ctx.send(f"❌ {str(e)}\nSử dụng `!setkey <api_key>` để cấu hình Gemini API key.")
            except Exception as e:
                await ctx.send(f"❌ Lỗi: {str(e)}")
    
    @commands.command(name='llminfo', help='Xem thông tin LLM hiện tại')
    async def llm_info(self, ctx: commands.Context):
        """Hiển thị thông tin LLM"""
        try:
            embed = discord.Embed(
                title="🤖 Thông tin LLM",
                color=discord.Color.blue()
            )
            
            # Current provider
            embed.add_field(
                name="Provider hiện tại",
                value=f"**{self.llm_service.provider.upper()}**",
                inline=True
            )
            
            embed.add_field(
                name="Model",
                value=self.llm_service.current_model,
                inline=True
            )
            
            # Ollama info
            ollama_info = (
                f"Model: `{self.llm_service.ollama_model}`\n"
                f"Temperature: `{self.llm_service.ollama_temperature}`\n"
                f"Max tokens: `{self.llm_service.ollama_num_predict}`"
            )
            embed.add_field(name="🦙 Ollama Config", value=ollama_info, inline=False)
            
            # Gemini info
            has_key = "✅ Đã cấu hình" if self.llm_service.gemini_api_key else "❌ Chưa có"
            gemini_info = (
                f"Model: `{self.llm_service.gemini_model}`\n"
                f"Temperature: `{self.llm_service.gemini_temperature}`\n"
                f"Max tokens: `{self.llm_service.gemini_max_tokens}`\n"
                f"API Key: {has_key}"
            )
            embed.add_field(name="✨ Gemini Config", value=gemini_info, inline=False)
            
            # Hướng dẫn
            embed.add_field(
                name="💡 Hướng dẫn",
                value=(
                    "• `!setkey <api_key>` - Đặt Gemini API key\n"
                    "• `!usellm ollama` - Dùng Ollama (local)\n"
                    "• `!usellm gemini` - Dùng Google Gemini"
                ),
                inline=False
            )
            
            await ctx.send(embed=embed)
            
        except Exception as e:
            await ctx.send(f"❌ Lỗi: {str(e)}")
    
    # ========== OTHER ADMIN COMMANDS ==========
    
    @commands.command(name='rebuild', help='Rebuild vector database từ các file trong thư mục data')
    async def rebuild_db(self, ctx: commands.Context):
        """Rebuild vector database"""
        async with ctx.typing():
            try:
                await ctx.send("🔄 Đang rebuild vector database... Vui lòng đợi!")
                
                loop = asyncio.get_event_loop()
                
                # Rebuild vector DB
                await loop.run_in_executor(
                    None,
                    self.vector_db_service.create_from_documents,
                    str(self.config.DATA_PATH),
                    "**/*.pdf"
                )
                
                # Reload RAG chain
                self.rag_service.reload()
                
                embed = discord.Embed(
                    title="✅ Rebuild thành công!",
                    description="Vector database đã được cập nhật với dữ liệu mới.",
                    color=discord.Color.green()
                )
                await ctx.send(embed=embed)
                
            except Exception as e:
                await ctx.send(f"❌ Lỗi khi rebuild: {str(e)}")
    
    @commands.command(name='status', help='Xem trạng thái hệ thống')
    async def status(self, ctx: commands.Context):
        """Hiển thị trạng thái hệ thống"""
        try:
            embed = discord.Embed(
                title="📊 Trạng thái hệ thống",
                color=discord.Color.green()
            )
            
            # Bot info
            embed.add_field(
                name="🤖 Bot",
                value=f"Servers: {len(self.bot.guilds)}\nLatency: {round(self.bot.latency * 1000)}ms",
                inline=True
            )
            
            # LLM info
            embed.add_field(
                name="🧠 LLM",
                value=f"Provider: {self.llm_service.provider}\nModel: {self.llm_service.current_model}",
                inline=True
            )
            
            # Vector DB status
            db_status = "✅ Loaded" if self.vector_db_service.vector_db else "❌ Not loaded"
            embed.add_field(
                name="📚 Vector DB",
                value=db_status,
                inline=True
            )
            
            await ctx.send(embed=embed)
            
        except Exception as e:
            await ctx.send(f"❌ Lỗi: {str(e)}")


async def setup(bot: commands.Bot, 
                rag_service: RAGService,
                vector_db_service: VectorDBService,
                llm_service: LLMService,
                config: Config):
    """Setup function để add cog vào bot"""
    await bot.add_cog(AdminCog(bot, rag_service, vector_db_service, llm_service, config))
