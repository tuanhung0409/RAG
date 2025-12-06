"""
QA Cog Module
Commands liên quan đến hỏi đáp RAG
"""
import asyncio
import discord
from discord.ext import commands

from ..services import RAGService


class QACog(commands.Cog, name="Hỏi Đáp"):
    """Cog chứa các commands hỏi đáp"""
    
    def __init__(self, bot: commands.Bot, rag_service: RAGService):
        self.bot = bot
        self.rag_service = rag_service
    
    @commands.command(name='hoi', help='Đặt câu hỏi cho bot. Ví dụ: !hoi YOLO11 là gì?')
    async def ask(self, ctx: commands.Context, *, question: str):
        """Đặt câu hỏi và nhận câu trả lời từ RAG"""
        async with ctx.typing():
            try:
                # Chạy chain trong thread pool để không block
                loop = asyncio.get_event_loop()
                response = await loop.run_in_executor(
                    None, 
                    self.rag_service.invoke, 
                    question
                )
                
                # Discord có giới hạn 2000 ký tự
                if len(response) > 1900:
                    chunks = [response[i:i+1900] for i in range(0, len(response), 1900)]
                    for chunk in chunks:
                        await ctx.send(chunk)
                else:
                    await ctx.send(f"**Câu hỏi:** {question}\n\n**Trả lời:** {response}")
                    
            except Exception as e:
                await ctx.send(f"❌ Có lỗi xảy ra: {str(e)}")
    
    @commands.command(name='chat', help='Chat trực tiếp với bot. Ví dụ: !chat Xin chào')
    async def chat(self, ctx: commands.Context, *, question: str):
        """Alias cho lệnh hoi"""
        await self.ask(ctx, question=question)
    
    @commands.command(name='context', help='Xem các documents liên quan đến câu hỏi')
    async def show_context(self, ctx: commands.Context, *, question: str):
        """Hiển thị context documents được retrieve"""
        async with ctx.typing():
            try:
                loop = asyncio.get_event_loop()
                docs = await loop.run_in_executor(
                    None,
                    self.rag_service.get_relevant_documents,
                    question,
                    3
                )
                
                embed = discord.Embed(
                    title="📚 Context Documents",
                    description=f"Câu hỏi: **{question}**",
                    color=discord.Color.blue()
                )
                
                for i, doc in enumerate(docs, 1):
                    content = doc.page_content[:500] + "..." if len(doc.page_content) > 500 else doc.page_content
                    embed.add_field(
                        name=f"Document {i}",
                        value=f"```{content}```",
                        inline=False
                    )
                
                await ctx.send(embed=embed)
                
            except Exception as e:
                await ctx.send(f"❌ Lỗi: {str(e)}")


async def setup(bot: commands.Bot, rag_service: RAGService):
    """Setup function để add cog vào bot"""
    await bot.add_cog(QACog(bot, rag_service))
