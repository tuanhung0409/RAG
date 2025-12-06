"""
Application Entry Point
File chính để chạy Discord Bot
"""
import os
import sys

# Thêm thư mục gốc vào path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.bot import create_bot
from app.config import get_config


def print_instructions():
    """In hướng dẫn tạo bot Discord"""
    print("=" * 60)
    print("🤖 RAG DISCORD BOT")
    print("=" * 60)
    print("\n📋 HƯỚNG DẪN TẠO BOT DISCORD:")
    print("-" * 60)
    print("1. Truy cập: https://discord.com/developers/applications")
    print("2. Nhấn 'New Application' và đặt tên")
    print("3. Vào tab 'Bot' > 'Add Bot'")
    print("4. Bật 'MESSAGE CONTENT INTENT' trong Privileged Gateway Intents")
    print("5. Copy Token và đặt vào biến môi trường DISCORD_TOKEN")
    print("   hoặc sửa trong file app/config.py")
    print("6. Vào tab 'OAuth2' > 'URL Generator'")
    print("7. Chọn 'bot' trong SCOPES")
    print("8. Chọn permissions: Send Messages, Read Message History")
    print("9. Copy URL và mở để invite bot vào server")
    print("-" * 60)


def main():
    """Main function"""
    print_instructions()
    
    # Load config
    config = get_config()
    
    # Kiểm tra token
    token = os.getenv("DISCORD_TOKEN", config.DISCORD_TOKEN)
    
    if token == "YOUR_BOT_TOKEN" or not token:
        print("\n⚠️  DISCORD_TOKEN chưa được cấu hình!")
        print("Cách 1: Set biến môi trường DISCORD_TOKEN")
        print("        $env:DISCORD_TOKEN='your_token_here'")
        print("Cách 2: Sửa DISCORD_TOKEN trong app/config.py")
        print("\nSau đó chạy lại: python run.py")
        return
    
    # Tạo và chạy bot
    print("\n🚀 Đang khởi động bot...")
    bot = create_bot(config)
    
    try:
        bot.run(token)
    except Exception as e:
        print(f"\n❌ Lỗi: {e}")
        print("Kiểm tra lại DISCORD_TOKEN và kết nối mạng.")


if __name__ == "__main__":
    main()
