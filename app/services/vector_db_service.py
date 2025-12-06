"""
Vector Database Service Module
Quản lý việc tạo, load và tương tác với Vector Database (FAISS)
"""
from pathlib import Path
from typing import List, Optional

from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import OllamaEmbeddings
from langchain_community.document_loaders import PyPDFLoader, DirectoryLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter, CharacterTextSplitter
from langchain_core.documents import Document


class VectorDBService:
    """Service class để quản lý Vector Database"""
    
    def __init__(self, 
                 vector_db_path: str = "vectorstore/faiss_vector_db",
                 embedding_model: str = "nomic-embed-text:latest",
                 chunk_size: int = 512,
                 chunk_overlap: int = 50):
        """
        Khởi tạo Vector DB Service
        
        Args:
            vector_db_path: Đường dẫn lưu vector database
            embedding_model: Tên model embedding (Ollama)
            chunk_size: Kích thước mỗi chunk
            chunk_overlap: Độ overlap giữa các chunk
        """
        self.vector_db_path = Path(vector_db_path)
        self.embedding_model = embedding_model
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self._embeddings = None
        self._vector_db = None
    
    @property
    def embeddings(self) -> OllamaEmbeddings:
        """Lazy loading embeddings model"""
        if self._embeddings is None:
            self._embeddings = OllamaEmbeddings(model=self.embedding_model)
        return self._embeddings
    
    @property
    def vector_db(self) -> Optional[FAISS]:
        """Get current vector database"""
        return self._vector_db
    
    def load(self) -> FAISS:
        """
        Load vector database từ disk
        
        Returns:
            FAISS vector database
        """
        if not self.vector_db_path.exists():
            raise FileNotFoundError(f"Vector database không tồn tại: {self.vector_db_path}")
        
        self._vector_db = FAISS.load_local(
            str(self.vector_db_path),
            self.embeddings,
            allow_dangerous_deserialization=True
        )
        return self._vector_db
    
    def save(self):
        """Lưu vector database xuống disk"""
        if self._vector_db is None:
            raise ValueError("Chưa có vector database để lưu")
        
        self.vector_db_path.parent.mkdir(parents=True, exist_ok=True)
        self._vector_db.save_local(str(self.vector_db_path))
    
    def create_from_text(self, text: str) -> FAISS:
        """
        Tạo vector database từ raw text
        
        Args:
            text: Văn bản cần xử lý
            
        Returns:
            FAISS vector database
        """
        text_splitter = CharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separator="\n",
        )
        
        chunks = text_splitter.split_text(text)
        self._vector_db = FAISS.from_texts(chunks, embedding=self.embeddings)
        self.save()
        return self._vector_db
    
    def create_from_documents(self, data_path: str, glob_pattern: str = "**/*.pdf") -> FAISS:
        """
        Tạo vector database từ các documents trong thư mục
        
        Args:
            data_path: Đường dẫn thư mục chứa documents
            glob_pattern: Pattern để tìm files
            
        Returns:
            FAISS vector database
        """
        data_dir = Path(data_path)
        if not data_dir.exists():
            raise FileNotFoundError(f"Thư mục data không tồn tại: {data_path}")
        
        # Load documents
        loader = DirectoryLoader(
            str(data_path), 
            glob=glob_pattern, 
            loader_cls=PyPDFLoader
        )
        documents = loader.load()
        
        if not documents:
            raise ValueError(f"Không tìm thấy documents nào với pattern: {glob_pattern}")
        
        # Split documents
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
        )
        chunks = text_splitter.split_documents(documents)
        
        # Create vector database
        self._vector_db = FAISS.from_documents(chunks, embedding=self.embeddings)
        self.save()
        return self._vector_db
    
    def add_documents(self, documents: List[Document]):
        """
        Thêm documents vào vector database hiện tại
        
        Args:
            documents: List các Document cần thêm
        """
        if self._vector_db is None:
            self._vector_db = FAISS.from_documents(documents, embedding=self.embeddings)
        else:
            self._vector_db.add_documents(documents)
        self.save()
    
    def similarity_search(self, query: str, k: int = 3) -> List[Document]:
        """
        Tìm kiếm documents tương tự
        
        Args:
            query: Câu query
            k: Số lượng kết quả trả về
            
        Returns:
            List các Document tương tự
        """
        if self._vector_db is None:
            raise ValueError("Vector database chưa được load")
        
        return self._vector_db.similarity_search(query, k=k)
    
    def get_retriever(self, search_type: str = "similarity", k: int = 3):
        """
        Lấy retriever để dùng trong RAG chain
        
        Args:
            search_type: Loại search (similarity, mmr, etc.)
            k: Số lượng documents trả về
            
        Returns:
            Retriever object
        """
        if self._vector_db is None:
            raise ValueError("Vector database chưa được load")
        
        return self._vector_db.as_retriever(
            search_type=search_type, 
            search_kwargs={"k": k}
        )
