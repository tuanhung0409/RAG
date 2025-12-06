import discord
from discord.ext import commands
import asyncio
import os
import aiohttp
import aiofiles
from pathlib import Path
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import OllamaEmbeddings
from langchain_community.llms import Ollama
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough

# ========== CẤU HÌNH ==========
DATA_PATH = "data"  # Thư mục chứa file
# Thay YOUR_BOT_TOKEN bằng token bot Discord của bạn
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN", "YOUR_DISCORD_BOT_TOKEN")

# Cấu hình bot
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

# ========== RAG CHAIN SETUP ==========
vector_db_path = "vectorstore/faiss_vector_db"

def load_llm(model_name="llama3:latest"):
    llm = Ollama(
        model=model_name,
        temperature=0.1,
        num_predict=256,
    )
    return llm

def create_prompt_template(template):
    prompt_template = PromptTemplate(
        input_variables=["context", "question"],
        template=template
    )
    return prompt_template

def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)

def load_vector_db(vector_db_path=vector_db_path):
    embeddings_model = OllamaEmbeddings(model="nomic-embed-text:latest")
    vector_db = FAISS.load_local(
        vector_db_path,
        embeddings_model,
        allow_dangerous_deserialization=True
    )
    return vector_db

def create_qa_chain(llm, prompt_template, vector_db):
    retriever = vector_db.as_retriever(search_type="similarity", search_kwargs={"k": 3})
    
    rag_chain = (
        {"context": retriever | format_docs, "question": RunnablePassthrough()}
        | prompt_template
        | llm
        | StrOutputParser()
    )
    return rag_chain

# Khởi tạo RAG chain
print("Đang tải model và vector database...")
vector_db = load_vector_db()
llm = load_llm()
template = """Sử dụng thông tin sau đây để trả lời câu hỏi. Nếu bạn không biết câu trả lời, hãy nói không biết, đừng cố tạo ra câu trả lời.

Context: {context}

Question: {question}

Answer:"""
prompt = create_prompt_template(template)
chain = create_qa_chain(llm, prompt, vector_db)
print("Đã sẵn sàng!")

# ========== DISCORD EVENTS ==========
@bot.event
async def on_ready():
    print(f'{bot.user} đã kết nối Discord!')
    print(f'Bot đang hoạt động trên {len(bot.guilds)} server(s)')

@bot.event
async def on_message(message):
    # Bỏ qua tin nhắn từ chính bot
    if message.author == bot.user:
        return
    
    # Xử lý commands trước
    await bot.process_commands(message)

# ========== DISCORD COMMANDS ==========
@bot.command(name='hoi', help='Đặt câu hỏi cho bot. Ví dụ: !hoi YOLO11 là gì?')
async def ask(ctx, *, question: str):
    """Đặt câu hỏi và nhận câu trả lời từ RAG"""
    async with ctx.typing():
        try:
            # Chạy chain trong thread pool để không block
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(None, chain.invoke, question)
            
            # Discord có giới hạn 2000 ký tự
            if len(response) > 1900:
                # Chia nhỏ response nếu quá dài
                chunks = [response[i:i+1900] for i in range(0, len(response), 1900)]
                for chunk in chunks:
                    await ctx.send(chunk)
            else:
                await ctx.send(f"**Câu hỏi:** {question}\n\n**Trả lời:** {response}")
        except Exception as e:
            await ctx.send(f"❌ Có lỗi xảy ra: {str(e)}")

@bot.command(name='chat', help='Chat trực tiếp với bot. Ví dụ: !chat Xin chào')
async def chat(ctx, *, question: str):
    """Alias cho lệnh hoi"""
    await ask(ctx, question=question)

@bot.command(name='ping', help='Kiểm tra bot còn sống không')
async def ping(ctx):
    """Kiểm tra độ trễ của bot"""
    await ctx.send(f'🏓 Pong! Độ trễ: {round(bot.latency * 1000)}ms')

@bot.command(name='info', help='Thông tin về bot')
async def info(ctx):
    """Hiển thị thông tin về bot"""
    embed = discord.Embed(
        title="🤖 RAG Chatbot",
        description="Bot hỏi đáp sử dụng RAG (Retrieval-Augmented Generation)",
        color=discord.Color.blue()
    )
    embed.add_field(name="LLM Model", value="Llama3 (via Ollama)", inline=True)
    embed.add_field(name="Embedding", value="nomic-embed-text", inline=True)
    embed.add_field(name="Vector DB", value="FAISS", inline=True)
    embed.add_field(
        name="🔍 Hỏi đáp",
        value="• `!hoi <câu hỏi>` - Đặt câu hỏi\n• `!chat <câu hỏi>` - Chat với bot",
        inline=False
    )
    embed.add_field(
        name="📁 Quản lý File",
        value="• `!files` - Xem danh sách file\n• `!view <tên file>` - Xem nội dung file\n• `!upload` - Upload file (đính kèm file)\n• `!delete <tên file>` - Xóa file\n• `!rebuild` - Rebuild vector DB",
        inline=False
    )
    embed.add_field(
        name="⚙️ Khác",
        value="• `!ping` - Kiểm tra bot\n• `!help` - Xem trợ giúp",
        inline=False
    )
    await ctx.send(embed=embed)

# ========== FILE MANAGEMENT COMMANDS ==========
@bot.command(name='files', help='Xem danh sách tất cả file trong thư mục data')
async def list_files(ctx):
    """Liệt kê tất cả file trong thư mục data"""
    try:
        data_dir = Path(DATA_PATH)
        if not data_dir.exists():
            await ctx.send("❌ Thư mục data không tồn tại!")
            return
        
        # Lấy tất cả file
        files = []
        for file_path in data_dir.rglob("*"):
            if file_path.is_file():
                rel_path = file_path.relative_to(data_dir)
                size = file_path.stat().st_size
                # Format size
                if size < 1024:
                    size_str = f"{size} B"
                elif size < 1024 * 1024:
                    size_str = f"{size/1024:.1f} KB"
                else:
                    size_str = f"{size/(1024*1024):.1f} MB"
                files.append((str(rel_path), size_str))
        
        if not files:
            await ctx.send("📁 Thư mục data đang trống!")
            return
        
        # Tạo embed
        embed = discord.Embed(
            title="📁 Danh sách File",
            description=f"Tổng cộng: **{len(files)}** file",
            color=discord.Color.green()
        )
        
        # Chia file theo loại
        file_list = "\n".join([f"📄 `{name}` - {size}" for name, size in files[:25]])
        if len(files) > 25:
            file_list += f"\n... và {len(files) - 25} file khác"
        
        embed.add_field(name="Files", value=file_list or "Không có file", inline=False)
        await ctx.send(embed=embed)
        
    except Exception as e:
        await ctx.send(f"❌ Lỗi: {str(e)}")

@bot.command(name='view', help='Xem nội dung file. Ví dụ: !view example.txt')
async def view_file(ctx, *, filename: str):
    """Xem nội dung của một file"""
    try:
        file_path = Path(DATA_PATH) / filename
        
        # Kiểm tra bảo mật - không cho phép truy cập ngoài thư mục data
        if ".." in filename:
            await ctx.send("❌ Đường dẫn không hợp lệ!")
            return
        
        if not file_path.exists():
            await ctx.send(f"❌ File `{filename}` không tồn tại!")
            return
        
        if not file_path.is_file():
            await ctx.send(f"❌ `{filename}` không phải là file!")
            return
        
        # Kiểm tra loại file
        suffix = file_path.suffix.lower()
        
        if suffix == '.pdf':
            # Với PDF, thông báo và gửi file
            await ctx.send(f"📄 File PDF `{filename}` - Không thể hiển thị nội dung trực tiếp.")
            await ctx.send(file=discord.File(file_path))
        elif suffix in ['.txt', '.md', '.json', '.csv', '.py', '.js', '.html', '.css']:
            # Đọc file text
            async with aiofiles.open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = await f.read()
            
            if len(content) > 1800:
                # Gửi file nếu quá dài
                await ctx.send(f"📄 File `{filename}` quá dài, gửi dưới dạng file:")
                await ctx.send(file=discord.File(file_path))
            else:
                embed = discord.Embed(
                    title=f"📄 {filename}",
                    description=f"```\n{content}\n```",
                    color=discord.Color.blue()
                )
                await ctx.send(embed=embed)
        else:
            # Các loại file khác - gửi trực tiếp
            file_size = file_path.stat().st_size
            if file_size > 8 * 1024 * 1024:  # 8MB limit Discord
                await ctx.send(f"❌ File `{filename}` quá lớn để gửi (>{8}MB)!")
            else:
                await ctx.send(f"📄 File `{filename}`:", file=discord.File(file_path))
                
    except Exception as e:
        await ctx.send(f"❌ Lỗi: {str(e)}")

@bot.command(name='upload', help='Upload file vào thư mục data. Đính kèm file khi gửi lệnh!')
async def upload_file(ctx):
    """Upload file vào thư mục data"""
    try:
        if not ctx.message.attachments:
            await ctx.send("❌ Vui lòng đính kèm file khi sử dụng lệnh này!\nVí dụ: Gửi `!upload` kèm file đính kèm")
            return
        
        data_dir = Path(DATA_PATH)
        data_dir.mkdir(parents=True, exist_ok=True)
        
        uploaded = []
        for attachment in ctx.message.attachments:
            file_path = data_dir / attachment.filename
            
            # Tải file
            async with aiohttp.ClientSession() as session:
                async with session.get(attachment.url) as resp:
                    if resp.status == 200:
                        async with aiofiles.open(file_path, 'wb') as f:
                            await f.write(await resp.read())
                        uploaded.append(attachment.filename)
        
        if uploaded:
            file_list = "\n".join([f"✅ `{name}`" for name in uploaded])
            embed = discord.Embed(
                title="📤 Upload thành công!",
                description=file_list,
                color=discord.Color.green()
            )
            embed.add_field(
                name="💡 Lưu ý",
                value="Sử dụng `!rebuild` để cập nhật vector database sau khi thêm file mới.",
                inline=False
            )
            await ctx.send(embed=embed)
        else:
            await ctx.send("❌ Không thể upload file!")
            
    except Exception as e:
        await ctx.send(f"❌ Lỗi: {str(e)}")

@bot.command(name='delete', help='Xóa file khỏi thư mục data. Ví dụ: !delete example.txt')
async def delete_file(ctx, *, filename: str):
    """Xóa file khỏi thư mục data"""
    try:
        # Kiểm tra bảo mật
        if ".." in filename:
            await ctx.send("❌ Đường dẫn không hợp lệ!")
            return
        
        file_path = Path(DATA_PATH) / filename
        
        if not file_path.exists():
            await ctx.send(f"❌ File `{filename}` không tồn tại!")
            return
        
        if not file_path.is_file():
            await ctx.send(f"❌ `{filename}` không phải là file!")
            return
        
        # Xóa file
        os.remove(file_path)
        
        embed = discord.Embed(
            title="🗑️ Đã xóa file!",
            description=f"File `{filename}` đã được xóa thành công.",
            color=discord.Color.orange()
        )
        embed.add_field(
            name="💡 Lưu ý",
            value="Sử dụng `!rebuild` để cập nhật vector database.",
            inline=False
        )
        await ctx.send(embed=embed)
        
    except Exception as e:
        await ctx.send(f"❌ Lỗi: {str(e)}")

@bot.command(name='rebuild', help='Rebuild vector database từ các file trong thư mục data')
async def rebuild_db(ctx):
    """Rebuild vector database"""
    async with ctx.typing():
        try:
            await ctx.send("🔄 Đang rebuild vector database... Vui lòng đợi!")
            
            # Import và chạy hàm tạo DB
            from prepare_vecto_db import create_db_from_documents
            
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, create_db_from_documents)
            
            # Reload vector DB
            global vector_db, chain
            vector_db = load_vector_db()
            chain = create_qa_chain(llm, prompt, vector_db)
            
            embed = discord.Embed(
                title="✅ Rebuild thành công!",
                description="Vector database đã được cập nhật với dữ liệu mới.",
                color=discord.Color.green()
            )
            await ctx.send(embed=embed)
            
        except Exception as e:
            await ctx.send(f"❌ Lỗi khi rebuild: {str(e)}")

# ========== CHẠY BOT ==========
if __name__ == "__main__":
    print("="*50)
    print("HƯỚNG DẪN TẠO BOT DISCORD:")
    print("="*50)
    print("1. Truy cập: https://discord.com/developers/applications")
    print("2. Nhấn 'New Application' và đặt tên")
    print("3. Vào tab 'Bot' > 'Add Bot'")
    print("4. Bật 'MESSAGE CONTENT INTENT' trong Privileged Gateway Intents")
    print("5. Copy Token và thay vào DISCORD_TOKEN ở trên")
    print("6. Vào tab 'OAuth2' > 'URL Generator'")
    print("7. Chọn 'bot' trong SCOPES")
    print("8. Chọn permissions: Send Messages, Read Message History")
    print("9. Copy URL và mở để invite bot vào server")
    print("="*50)
    
    if DISCORD_TOKEN == "YOUR_BOT_TOKEN":
        print("\n⚠️  Vui lòng thay YOUR_BOT_TOKEN bằng token thật của bot!")
        print("Sau đó chạy lại: python discord_bot.py")
    else:
        print("\n🚀 Đang khởi động bot...")
        bot.run(DISCORD_TOKEN)
