# 🤖 RAG Discord Bot

Bot hỏi đáp thông minh sử dụng **RAG (Retrieval-Augmented Generation)** tích hợp với Discord. Bot có khả năng trả lời câu hỏi dựa trên tài liệu của bạn bằng cách kết hợp tìm kiếm ngữ nghĩa và các mô hình ngôn ngữ lớn (LLM).

## ✨ Tính năng

- 🔍 **RAG Pipeline**: Tìm kiếm ngữ nghĩa kết hợp với LLM để trả lời chính xác
- 🧠 **Đa LLM Provider**: Hỗ trợ cả **Ollama** (local) và **Google Gemini** (API)
- 📚 **Vector Database**: Sử dụng **Qdrant** cho tìm kiếm vector hiệu quả
- 📁 **Quản lý tài liệu**: Upload, xem, xóa file trực tiếp qua Discord
- 🔄 **Xóa file thông minh**: Xóa file sẽ tự động xóa khỏi vector DB (không cần rebuild)
- 🔄 **Hot-swap LLM**: Chuyển đổi giữa các LLM mà không cần restart bot
- 🇻🇳 **Hỗ trợ tiếng Việt**: Prompt và giao diện tiếng Việt

## 📋 Yêu cầu hệ thống

- Python 3.10+
- [Ollama](https://ollama.ai/) (nếu sử dụng local LLM)
- Discord Bot Token
- Google Gemini API Key (tùy chọn)

## 🚀 Cài đặt

### 1. Clone repository

```bash
git clone <your-repo-url>
cd RAG
```

### 2. Tạo môi trường ảo

```bash
python -m venv venv

# Windows
.\venv\Scripts\Activate.ps1

# Linux/Mac
source venv/bin/activate
```

### 3. Cài đặt dependencies

```bash
pip install -r requirements.txt
```

### 4. Cài đặt Ollama models (nếu dùng local)

```bash
# Cài đặt LLM
ollama pull llama3:latest

# Cài đặt Embedding model
ollama pull nomic-embed-text:latest
```

### 5. Cấu hình

Tạo file `.env` từ template:

```bash
cp .env.example .env
```

Chỉnh sửa file `.env` với thông tin của bạn:

```env
# Discord Bot Token (bắt buộc)
DISCORD_TOKEN=your_discord_bot_token_here

# Google Gemini API Key (tùy chọn - nếu dùng Gemini)
GEMINI_API_KEY=your_gemini_api_key_here

# Qdrant Cloud (tùy chọn - để trống nếu dùng local mode)
QDRANT_URL=
QDRANT_API_KEY=
```

**Lưu ý**: File `.env` chứa thông tin nhạy cảm và đã được thêm vào `.gitignore`.

Hoặc sử dụng biến môi trường trực tiếp:

```bash
# Windows PowerShell
$env:DISCORD_TOKEN = "your_token_here"
$env:GEMINI_API_KEY = "your_api_key_here"

# Linux/Mac
export DISCORD_TOKEN="your_token_here"
export GEMINI_API_KEY="your_api_key_here"
```

## 🎮 Chạy Bot

```bash
python run.py
```

## 📖 Hướng dẫn tạo Discord Bot

1. Truy cập [Discord Developer Portal](https://discord.com/developers/applications)
2. Nhấn **New Application** và đặt tên
3. Vào tab **Bot** > **Add Bot**
4. Bật **MESSAGE CONTENT INTENT** trong Privileged Gateway Intents
5. Copy **Token** và cấu hình vào `DISCORD_TOKEN`
6. Vào tab **OAuth2** > **URL Generator**
7. Chọn **bot** trong SCOPES
8. Chọn permissions: `Send Messages`, `Read Message History`, `Attach Files`
9. Copy URL và mở để invite bot vào server

## 💬 Commands

### 🔍 Hỏi Đáp

| Command | Mô tả | Ví dụ |
|---------|-------|-------|
| `!hoi <câu hỏi>` | Đặt câu hỏi cho bot | `!hoi YOLO11 là gì?` |
| `!chat <câu hỏi>` | Alias cho lệnh hỏi | `!chat Xin chào` |
| `!context <câu hỏi>` | Xem documents liên quan | `!context machine learning` |

### 📁 Quản lý File

| Command | Mô tả | Ví dụ |
|---------|-------|-------|
| `!files` | Xem danh sách file | `!files` |
| `!view <tên file>` | Xem nội dung file | `!view example.txt` |
| `!upload` | Upload file (đính kèm file) | `!upload` + đính kèm |
| `!index <tên file>` | Index file vào vector DB | `!index document.pdf` |
| `!indexed` | Xem files đã index | `!indexed` |
| `!delete <tên file>` | Xóa file (tự động xóa khỏi DB) | `!delete old.pdf` |

### 🔧 Quản lý LLM

| Command | Mô tả | Ví dụ |
|---------|-------|-------|
| `!setkey <api_key>` | Đặt Gemini API key | `!setkey AIza...` |
| `!usellm <provider>` | Chuyển đổi LLM | `!usellm gemini` |
| `!llminfo` | Xem thông tin LLM hiện tại | `!llminfo` |

### ⚙️ Quản trị

| Command | Mô tả | Ví dụ |
|---------|-------|-------|
| `!ping` | Kiểm tra bot | `!ping` |
| `!info` | Thông tin về bot | `!info` |
| `!status` | Trạng thái hệ thống | `!status` |
| `!rebuild` | Rebuild vector database | `!rebuild` |
| `!help` | Xem trợ giúp | `!help` |

## 🏗️ Kiến trúc

```
RAG/
├── app/
│   ├── __init__.py
│   ├── bot.py              # Discord Bot initialization
│   ├── config.py           # Configuration settings
│   ├── cogs/               # Discord command modules
│   │   ├── qa_cog.py       # Q&A commands
│   │   ├── file_cog.py     # File management commands
│   │   └── admin_cog.py    # Admin commands
│   └── services/           # Business logic
│       ├── llm_service.py      # LLM management (Ollama/Gemini)
│       ├── vector_db_service.py # Qdrant vector database
│       ├── rag_service.py      # RAG pipeline
│       └── file_service.py     # File operations
├── data/                   # Document storage
├── vectorstore/            # Qdrant database files
│   └── qdrant_db/
├── models/                 # Local model files
├── requirements.txt
├── run.py                  # Entry point
└── README.md
```

## ⚙️ Cấu hình chi tiết

### LLM Settings

| Tham số | Mặc định | Mô tả |
|---------|----------|-------|
| `LLM_PROVIDER` | `OLLAMA` | Provider: `OLLAMA` hoặc `GEMINI` |
| `OLLAMA_MODEL` | `llama3:latest` | Model Ollama |
| `OLLAMA_TEMPERATURE` | `0.1` | Temperature cho Ollama |
| `GEMINI_MODEL` | `gemini-2.0-flash` | Model Gemini |
| `GEMINI_TEMPERATURE` | `0.1` | Temperature cho Gemini |

### Vector Database Settings

| Tham số | Mặc định | Mô tả |
|---------|----------|-------|
| `EMBEDDING_MODEL` | `nomic-embed-text:latest` | Model embedding |
| `CHUNK_SIZE` | `512` | Kích thước chunk |
| `CHUNK_OVERLAP` | `50` | Overlap giữa chunks |
| `QDRANT_URL` | `` | URL Qdrant Cloud (trống = local) |
| `QDRANT_API_KEY` | `` | API key cho Qdrant Cloud |

## 📊 Workflow RAG

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│  User Query │────▶│   Retriever  │────▶│  Top-K Docs │
└─────────────┘     │   (Qdrant)   │     └──────┬──────┘
                    └──────────────┘            │
                                                ▼
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│   Response  │◀────│     LLM      │◀────│   Prompt    │
└─────────────┘     │(Ollama/Gemini)│    │  + Context  │
                    └──────────────┘     └─────────────┘
```

## 🔧 Thêm tài liệu mới

1. **Upload qua Discord**: Sử dụng lệnh `!upload` và đính kèm file
2. **Index file**: Sử dụng lệnh `!index <tên file>` để thêm vào vector DB
3. **Xóa file**: Sử dụng `!delete <tên file>` - tự động xóa khỏi vector DB

**Hoặc rebuild toàn bộ:**
- Copy file vào thư mục `data/`
- Chạy lệnh `!rebuild` để index lại tất cả

Các định dạng hỗ trợ:
- 📄 PDF (`.pdf`)
- 📝 Text (`.txt`)
- 📋 Markdown (`.md`)

## 🐛 Troubleshooting

### Bot không phản hồi
- Kiểm tra `MESSAGE CONTENT INTENT` đã bật chưa
- Kiểm tra bot đã được invite vào server với đúng permissions

### Ollama không hoạt động
```bash
# Kiểm tra Ollama đang chạy
ollama list

# Restart Ollama service
ollama serve
```

### Lỗi embedding
```bash
# Đảm bảo đã pull model embedding
ollama pull nomic-embed-text:latest
```

### Gemini API error
- Kiểm tra API key còn hạn
- Kiểm tra quota API

## 📝 License

MIT License

## 🤝 Contributing

Pull requests are welcome! For major changes, please open an issue first.

---

Made with ❤️ using LangChain, FAISS, and Discord.py
