"""
File Service Module
Quản lý các thao tác với file trong thư mục data
"""
import os
import aiofiles
import aiohttp
from pathlib import Path
from typing import List, Tuple, Optional
from dataclasses import dataclass


@dataclass
class FileInfo:
    """Data class chứa thông tin file"""
    name: str
    path: Path
    size: int
    size_formatted: str
    extension: str
    
    @classmethod
    def from_path(cls, file_path: Path, base_path: Path) -> 'FileInfo':
        """Tạo FileInfo từ path"""
        size = file_path.stat().st_size
        return cls(
            name=str(file_path.relative_to(base_path)),
            path=file_path,
            size=size,
            size_formatted=cls._format_size(size),
            extension=file_path.suffix.lower()
        )
    
    @staticmethod
    def _format_size(size: int) -> str:
        """Format size thành human readable"""
        if size < 1024:
            return f"{size} B"
        elif size < 1024 * 1024:
            return f"{size/1024:.1f} KB"
        else:
            return f"{size/(1024*1024):.1f} MB"


class FileService:
    """Service class để quản lý files"""
    
    # Các extension được phép đọc trực tiếp
    TEXT_EXTENSIONS = ['.txt', '.md', '.json', '.csv', '.py', '.js', '.html', '.css', '.xml', '.yaml', '.yml']
    DOCUMENT_EXTENSIONS = ['.pdf', '.docx', '.doc']
    
    def __init__(self, data_path: str = "data", max_file_size: int = 8 * 1024 * 1024):
        """
        Khởi tạo File Service
        
        Args:
            data_path: Đường dẫn thư mục data
            max_file_size: Kích thước file tối đa (bytes)
        """
        self.data_path = Path(data_path)
        self.max_file_size = max_file_size
        
        # Tạo thư mục nếu chưa có
        self.data_path.mkdir(parents=True, exist_ok=True)
    
    def _validate_filename(self, filename: str) -> bool:
        """
        Kiểm tra filename có hợp lệ không (bảo mật)
        
        Args:
            filename: Tên file cần kiểm tra
            
        Returns:
            True nếu hợp lệ
        """
        # Không cho phép path traversal
        if ".." in filename or filename.startswith("/") or filename.startswith("\\"):
            return False
        return True
    
    def _get_file_path(self, filename: str) -> Optional[Path]:
        """
        Lấy đường dẫn đầy đủ của file
        
        Args:
            filename: Tên file
            
        Returns:
            Path object hoặc None nếu không hợp lệ
        """
        if not self._validate_filename(filename):
            return None
        return self.data_path / filename
    
    def list_files(self) -> List[FileInfo]:
        """
        Liệt kê tất cả files trong thư mục data
        
        Returns:
            List các FileInfo
        """
        files = []
        for file_path in self.data_path.rglob("*"):
            if file_path.is_file():
                files.append(FileInfo.from_path(file_path, self.data_path))
        return files
    
    def file_exists(self, filename: str) -> bool:
        """
        Kiểm tra file có tồn tại không
        
        Args:
            filename: Tên file
            
        Returns:
            True nếu tồn tại
        """
        file_path = self._get_file_path(filename)
        return file_path is not None and file_path.exists() and file_path.is_file()
    
    def get_file_info(self, filename: str) -> Optional[FileInfo]:
        """
        Lấy thông tin của một file
        
        Args:
            filename: Tên file
            
        Returns:
            FileInfo hoặc None
        """
        file_path = self._get_file_path(filename)
        if file_path and file_path.exists() and file_path.is_file():
            return FileInfo.from_path(file_path, self.data_path)
        return None
    
    async def read_text_file(self, filename: str) -> Optional[str]:
        """
        Đọc nội dung file text
        
        Args:
            filename: Tên file
            
        Returns:
            Nội dung file hoặc None
        """
        file_path = self._get_file_path(filename)
        if not file_path or not file_path.exists():
            return None
        
        try:
            async with aiofiles.open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                return await f.read()
        except Exception:
            return None
    
    def is_text_file(self, filename: str) -> bool:
        """
        Kiểm tra file có phải text file không
        
        Args:
            filename: Tên file
            
        Returns:
            True nếu là text file
        """
        return Path(filename).suffix.lower() in self.TEXT_EXTENSIONS
    
    def is_pdf_file(self, filename: str) -> bool:
        """
        Kiểm tra file có phải PDF không
        
        Args:
            filename: Tên file
            
        Returns:
            True nếu là PDF
        """
        return Path(filename).suffix.lower() == '.pdf'
    
    def get_full_path(self, filename: str) -> Optional[Path]:
        """
        Lấy đường dẫn đầy đủ của file
        
        Args:
            filename: Tên file
            
        Returns:
            Path object
        """
        return self._get_file_path(filename)
    
    async def save_file(self, filename: str, content: bytes) -> bool:
        """
        Lưu file vào thư mục data
        
        Args:
            filename: Tên file
            content: Nội dung file (bytes)
            
        Returns:
            True nếu thành công
        """
        file_path = self._get_file_path(filename)
        if not file_path:
            return False
        
        try:
            # Tạo thư mục con nếu cần
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            async with aiofiles.open(file_path, 'wb') as f:
                await f.write(content)
            return True
        except Exception:
            return False
    
    async def download_and_save(self, url: str, filename: str) -> bool:
        """
        Download file từ URL và lưu vào thư mục data
        
        Args:
            url: URL của file
            filename: Tên file để lưu
            
        Returns:
            True nếu thành công
        """
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as resp:
                    if resp.status == 200:
                        content = await resp.read()
                        return await self.save_file(filename, content)
            return False
        except Exception:
            return False
    
    def delete_file(self, filename: str) -> Tuple[bool, str]:
        """
        Xóa file khỏi thư mục data
        
        Args:
            filename: Tên file cần xóa
            
        Returns:
            Tuple (success, message)
        """
        if not self._validate_filename(filename):
            return False, "Đường dẫn không hợp lệ"
        
        file_path = self._get_file_path(filename)
        
        if not file_path or not file_path.exists():
            return False, f"File '{filename}' không tồn tại"
        
        if not file_path.is_file():
            return False, f"'{filename}' không phải là file"
        
        try:
            os.remove(file_path)
            return True, f"Đã xóa file '{filename}'"
        except Exception as e:
            return False, f"Lỗi khi xóa file: {str(e)}"
    
    def can_send_discord(self, filename: str) -> bool:
        """
        Kiểm tra file có thể gửi qua Discord không (< 8MB)
        
        Args:
            filename: Tên file
            
        Returns:
            True nếu có thể gửi
        """
        file_info = self.get_file_info(filename)
        return file_info is not None and file_info.size <= self.max_file_size
