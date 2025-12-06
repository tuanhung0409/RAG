"""
File Cog Module
Commands liên quan đến quản lý file
"""
import asyncio
import discord
from discord.ext import commands

from ..services import FileService, VectorDBService


class FileCog(commands.Cog, name="Quản lý File"):
    """Cog chứa các commands quản lý file"""
    
    def __init__(self, bot: commands.Bot, file_service: FileService, vector_db_service: VectorDBService):
        self.bot = bot
        self.file_service = file_service
        self.vector_db_service = vector_db_service
    
    @commands.command(name='files', help='Xem danh sách tất cả file trong thư mục data')
    async def list_files(self, ctx: commands.Context):
        """Liệt kê tất cả file trong thư mục data"""
        try:
            files = self.file_service.list_files()
            
            if not files:
                await ctx.send("📁 Thư mục data đang trống!")
                return
            
            embed = discord.Embed(
                title="📁 Danh sách File",
                description=f"Tổng cộng: **{len(files)}** file",
                color=discord.Color.green()
            )
            
            # Hiển thị tối đa 25 files
            file_list = "\n".join([
                f"📄 `{f.name}` - {f.size_formatted}" 
                for f in files[:25]
            ])
            
            if len(files) > 25:
                file_list += f"\n... và {len(files) - 25} file khác"
            
            embed.add_field(name="Files", value=file_list or "Không có file", inline=False)
            await ctx.send(embed=embed)
            
        except Exception as e:
            await ctx.send(f"❌ Lỗi: {str(e)}")
    
    @commands.command(name='view', help='Xem nội dung file. Ví dụ: !view example.txt')
    async def view_file(self, ctx: commands.Context, *, filename: str):
        """Xem nội dung của một file"""
        try:
            file_info = self.file_service.get_file_info(filename)
            
            if not file_info:
                await ctx.send(f"❌ File `{filename}` không tồn tại!")
                return
            
            file_path = self.file_service.get_full_path(filename)
            
            # PDF file
            if self.file_service.is_pdf_file(filename):
                await ctx.send(f"📄 File PDF `{filename}` - Không thể hiển thị nội dung trực tiếp.")
                if self.file_service.can_send_discord(filename):
                    await ctx.send(file=discord.File(file_path))
                else:
                    await ctx.send("❌ File quá lớn để gửi qua Discord!")
                return
            
            # Text file
            if self.file_service.is_text_file(filename):
                content = await self.file_service.read_text_file(filename)
                
                if content and len(content) <= 1800:
                    embed = discord.Embed(
                        title=f"📄 {filename}",
                        description=f"```\n{content}\n```",
                        color=discord.Color.blue()
                    )
                    await ctx.send(embed=embed)
                else:
                    await ctx.send(f"📄 File `{filename}` quá dài, gửi dưới dạng file:")
                    await ctx.send(file=discord.File(file_path))
                return
            
            # Other files
            if self.file_service.can_send_discord(filename):
                await ctx.send(f"📄 File `{filename}`:", file=discord.File(file_path))
            else:
                await ctx.send(f"❌ File `{filename}` quá lớn để gửi (>8MB)!")
                
        except Exception as e:
            await ctx.send(f"❌ Lỗi: {str(e)}")
    
    @commands.command(name='upload', help='Upload file vào thư mục data. Đính kèm file khi gửi lệnh!')
    async def upload_file(self, ctx: commands.Context):
        """Upload file vào thư mục data"""
        try:
            if not ctx.message.attachments:
                await ctx.send(
                    "❌ Vui lòng đính kèm file khi sử dụng lệnh này!\n"
                    "Ví dụ: Gửi `!upload` kèm file đính kèm"
                )
                return
            
            uploaded = []
            failed = []
            
            for attachment in ctx.message.attachments:
                success = await self.file_service.download_and_save(
                    attachment.url, 
                    attachment.filename
                )
                if success:
                    uploaded.append(attachment.filename)
                else:
                    failed.append(attachment.filename)
            
            if uploaded:
                file_list = "\n".join([f"✅ `{name}`" for name in uploaded])
                embed = discord.Embed(
                    title="📤 Upload thành công!",
                    description=file_list,
                    color=discord.Color.green()
                )
                embed.add_field(
                    name="💡 Lưu ý",
                    value="Sử dụng `!index <tên file>` để thêm file vào vector database.",
                    inline=False
                )
                await ctx.send(embed=embed)
            
            if failed:
                failed_list = "\n".join([f"❌ `{name}`" for name in failed])
                await ctx.send(f"Không thể upload:\n{failed_list}")
                
        except Exception as e:
            await ctx.send(f"❌ Lỗi: {str(e)}")
    
    @commands.command(name='delete', help='Xóa file khỏi thư mục data. Ví dụ: !delete example.txt')
    async def delete_file(self, ctx: commands.Context, *, filename: str):
        """Xóa file khỏi thư mục data và vector database"""
        async with ctx.typing():
            try:
                # Xóa khỏi vector database trước
                loop = asyncio.get_event_loop()
                deleted_chunks = await loop.run_in_executor(
                    None,
                    self.vector_db_service.delete_by_filename,
                    filename
                )
                
                # Xóa file vật lý
                success, message = self.file_service.delete_file(filename)
                
                if success:
                    embed = discord.Embed(
                        title="🗑️ Đã xóa file!",
                        description=f"File `{filename}` đã được xóa thành công.",
                        color=discord.Color.orange()
                    )
                    if deleted_chunks > 0:
                        embed.add_field(
                            name="📚 Vector DB",
                            value=f"Đã xóa {deleted_chunks} chunks khỏi database.",
                            inline=False
                        )
                    else:
                        embed.add_field(
                            name="📚 Vector DB",
                            value="File chưa được index trong database.",
                            inline=False
                        )
                    await ctx.send(embed=embed)
                else:
                    await ctx.send(f"❌ {message}")
                    
            except Exception as e:
                await ctx.send(f"❌ Lỗi: {str(e)}")
    
    @commands.command(name='index', help='Index file vào vector database. Ví dụ: !index document.pdf')
    async def index_file(self, ctx: commands.Context, *, filename: str):
        """Thêm một file vào vector database"""
        async with ctx.typing():
            try:
                file_info = self.file_service.get_file_info(filename)
                
                if not file_info:
                    await ctx.send(f"❌ File `{filename}` không tồn tại!")
                    return
                
                file_path = self.file_service.get_full_path(filename)
                
                # Index file
                loop = asyncio.get_event_loop()
                chunks_added = await loop.run_in_executor(
                    None,
                    self.vector_db_service.add_file,
                    str(file_path)
                )
                
                embed = discord.Embed(
                    title="📚 Đã index file!",
                    description=f"File `{filename}` đã được thêm vào vector database.",
                    color=discord.Color.green()
                )
                embed.add_field(name="Chunks", value=f"{chunks_added} chunks", inline=True)
                await ctx.send(embed=embed)
                
            except Exception as e:
                await ctx.send(f"❌ Lỗi: {str(e)}")
    
    @commands.command(name='indexed', help='Xem danh sách file đã được index')
    async def list_indexed(self, ctx: commands.Context):
        """Liệt kê các file đã được index trong vector database"""
        async with ctx.typing():
            try:
                loop = asyncio.get_event_loop()
                indexed_files = await loop.run_in_executor(
                    None,
                    self.vector_db_service.get_indexed_files
                )
                
                if not indexed_files:
                    await ctx.send("📚 Chưa có file nào được index!")
                    return
                
                embed = discord.Embed(
                    title="📚 Files đã Index",
                    description=f"Tổng cộng: **{len(indexed_files)}** file",
                    color=discord.Color.blue()
                )
                
                file_list = "\n".join([f"📄 `{f}`" for f in indexed_files[:25]])
                if len(indexed_files) > 25:
                    file_list += f"\n... và {len(indexed_files) - 25} file khác"
                
                embed.add_field(name="Files", value=file_list or "Không có file", inline=False)
                await ctx.send(embed=embed)
                
            except Exception as e:
                await ctx.send(f"❌ Lỗi: {str(e)}")


async def setup(bot: commands.Bot, file_service: FileService, vector_db_service: VectorDBService):
    """Setup function để add cog vào bot"""
    await bot.add_cog(FileCog(bot, file_service, vector_db_service))
