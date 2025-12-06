"""
Vector Database Service Module
Quản lý việc tạo, load và tương tác với Vector Database (Qdrant)
Hỗ trợ xóa documents theo file mà không cần rebuild toàn bộ database
"""
import uuid
from pathlib import Path
from typing import List, Optional, Dict, Any

from langchain_community.embeddings import OllamaEmbeddings
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter, CharacterTextSplitter
from langchain_core.documents import Document
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue


class VectorDBService:
    """Service class để quản lý Vector Database với Qdrant"""
    
    COLLECTION_NAME = "rag_documents"
    
    def __init__(self, 
                 vector_db_path: str = "vectorstore/qdrant_db",
                 embedding_model: str = "nomic-embed-text:latest",
                 chunk_size: int = 512,
                 chunk_overlap: int = 50,
                 qdrant_url: str = None,
                 qdrant_api_key: str = None):
        """
        Khởi tạo Vector DB Service với Qdrant
        
        Args:
            vector_db_path: Đường dẫn lưu vector database (local mode)
            embedding_model: Tên model embedding (Ollama)
            chunk_size: Kích thước mỗi chunk
            chunk_overlap: Độ overlap giữa các chunk
            qdrant_url: URL của Qdrant server (None = local mode)
            qdrant_api_key: API key cho Qdrant Cloud
        """
        self.vector_db_path = Path(vector_db_path)
        self.embedding_model = embedding_model
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.qdrant_url = qdrant_url
        self.qdrant_api_key = qdrant_api_key
        
        self._embeddings = None
        self._client = None
        self._vector_store = None
        self._vector_size = 768  # Default for nomic-embed-text
    
    @property
    def embeddings(self) -> OllamaEmbeddings:
        """Lazy loading embeddings model"""
        if self._embeddings is None:
            self._embeddings = OllamaEmbeddings(model=self.embedding_model)
        return self._embeddings
    
    @property
    def client(self) -> QdrantClient:
        """Lazy loading Qdrant client"""
        if self._client is None:
            if self.qdrant_url:
                # Cloud/Remote mode
                self._client = QdrantClient(
                    url=self.qdrant_url,
                    api_key=self.qdrant_api_key
                )
            else:
                # Local mode - persistent storage
                self.vector_db_path.mkdir(parents=True, exist_ok=True)
                self._client = QdrantClient(path=str(self.vector_db_path))
        return self._client
    
    @property
    def vector_db(self) -> Optional[QdrantVectorStore]:
        """Get current vector store"""
        return self._vector_store
    
    def _ensure_collection(self):
        """Đảm bảo collection tồn tại"""
        collections = self.client.get_collections().collections
        collection_names = [c.name for c in collections]
        
        if self.COLLECTION_NAME not in collection_names:
            self.client.create_collection(
                collection_name=self.COLLECTION_NAME,
                vectors_config=VectorParams(
                    size=self._vector_size,
                    distance=Distance.COSINE
                )
            )
            print(f"  ✅ Created collection: {self.COLLECTION_NAME}")
    
    def load(self) -> QdrantVectorStore:
        """
        Load/Connect vector database
        
        Returns:
            QdrantVectorStore instance
        """
        self._ensure_collection()
        
        self._vector_store = QdrantVectorStore(
            client=self.client,
            collection_name=self.COLLECTION_NAME,
            embedding=self.embeddings
        )
        return self._vector_store
    
    def _get_text_splitter(self) -> RecursiveCharacterTextSplitter:
        """Tạo text splitter"""
        return RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
        )
    
    def _load_single_file(self, file_path: Path) -> List[Document]:
        """
        Load một file và trả về list documents
        
        Args:
            file_path: Đường dẫn file
            
        Returns:
            List các Document với metadata chứa source
        """
        documents = []
        
        try:
            if file_path.suffix.lower() == '.pdf':
                loader = PyPDFLoader(str(file_path))
                documents = loader.load()
            elif file_path.suffix.lower() in ['.txt', '.md']:
                loader = TextLoader(str(file_path), encoding='utf-8')
                documents = loader.load()
            
            # Thêm/cập nhật metadata với filename
            for doc in documents:
                doc.metadata['source'] = str(file_path)
                doc.metadata['filename'] = file_path.name
                
        except Exception as e:
            print(f"  ⚠️ Lỗi khi load {file_path.name}: {e}")
        
        return documents
    
    def add_file(self, file_path: str) -> int:
        """
        Thêm một file vào vector database
        
        Args:
            file_path: Đường dẫn file
            
        Returns:
            Số lượng chunks đã thêm
        """
        if self._vector_store is None:
            self.load()
        
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"File không tồn tại: {file_path}")
        
        # Load và split document
        documents = self._load_single_file(file_path)
        if not documents:
            return 0
        
        text_splitter = self._get_text_splitter()
        chunks = text_splitter.split_documents(documents)
        
        # Thêm vào vector store
        self._vector_store.add_documents(chunks)
        
        return len(chunks)
    
    def delete_by_filename(self, filename: str) -> int:
        """
        Xóa tất cả documents của một file khỏi vector database
        
        Args:
            filename: Tên file cần xóa (ví dụ: "document.pdf")
            
        Returns:
            Số lượng points đã xóa
        """
        # Tìm tất cả points có metadata.filename = filename
        # Sử dụng scroll để lấy tất cả points
        points_to_delete = []
        
        offset = None
        while True:
            results = self.client.scroll(
                collection_name=self.COLLECTION_NAME,
                scroll_filter=Filter(
                    must=[
                        FieldCondition(
                            key="metadata.filename",
                            match=MatchValue(value=filename)
                        )
                    ]
                ),
                limit=100,
                offset=offset,
                with_payload=False,
                with_vectors=False
            )
            
            points, offset = results
            if not points:
                break
                
            points_to_delete.extend([p.id for p in points])
            
            if offset is None:
                break
        
        # Xóa các points
        if points_to_delete:
            self.client.delete(
                collection_name=self.COLLECTION_NAME,
                points_selector=points_to_delete
            )
        
        return len(points_to_delete)
    
    def get_indexed_files(self) -> List[str]:
        """
        Lấy danh sách các file đã được index
        
        Returns:
            List các filename duy nhất
        """
        filenames = set()
        
        offset = None
        while True:
            results = self.client.scroll(
                collection_name=self.COLLECTION_NAME,
                limit=100,
                offset=offset,
                with_payload=True,
                with_vectors=False
            )
            
            points, offset = results
            if not points:
                break
            
            for point in points:
                if point.payload and 'metadata' in point.payload:
                    filename = point.payload['metadata'].get('filename')
                    if filename:
                        filenames.add(filename)
            
            if offset is None:
                break
        
        return sorted(list(filenames))
    
    def get_collection_info(self) -> Dict[str, Any]:
        """
        Lấy thông tin về collection
        
        Returns:
            Dict chứa thông tin collection
        """
        try:
            info = self.client.get_collection(self.COLLECTION_NAME)
            return {
                'name': self.COLLECTION_NAME,
                'vectors_count': info.vectors_count,
                'points_count': info.points_count,
                'status': info.status.value if info.status else 'unknown'
            }
        except Exception:
            return {
                'name': self.COLLECTION_NAME,
                'vectors_count': 0,
                'points_count': 0,
                'status': 'not_found'
            }
    
    def create_from_text(self, text: str, filename: str = "raw_text") -> int:
        """
        Tạo/thêm vào vector database từ raw text
        
        Args:
            text: Văn bản cần xử lý
            filename: Tên để gán cho metadata
            
        Returns:
            Số chunks đã thêm
        """
        if self._vector_store is None:
            self.load()
        
        text_splitter = CharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separator="\n",
        )
        
        chunks = text_splitter.split_text(text)
        
        # Tạo documents với metadata
        documents = [
            Document(
                page_content=chunk,
                metadata={'filename': filename, 'source': filename}
            )
            for chunk in chunks
        ]
        
        self._vector_store.add_documents(documents)
        return len(documents)
    
    def create_from_documents(self, data_path: str, glob_pattern: str = "**/*.pdf") -> int:
        """
        Tạo/rebuild vector database từ các documents trong thư mục
        
        Args:
            data_path: Đường dẫn thư mục chứa documents
            glob_pattern: Pattern để tìm files
            
        Returns:
            Số chunks đã thêm
        """
        data_dir = Path(data_path)
        if not data_dir.exists():
            raise FileNotFoundError(f"Thư mục data không tồn tại: {data_path}")
        
        # Clear existing data
        self.clear()
        
        # Load lại
        self.load()
        
        # Tìm tất cả files
        all_documents = []
        patterns = ['**/*.pdf', '**/*.txt', '**/*.md']
        
        for pattern in patterns:
            for file_path in data_dir.glob(pattern):
                docs = self._load_single_file(file_path)
                all_documents.extend(docs)
                print(f"  📄 Loaded: {file_path.name} ({len(docs)} pages)")
        
        if not all_documents:
            print("  ⚠️ Không tìm thấy documents nào!")
            return 0
        
        # Split documents
        text_splitter = self._get_text_splitter()
        chunks = text_splitter.split_documents(all_documents)
        
        # Add to vector store
        self._vector_store.add_documents(chunks)
        
        print(f"  ✅ Indexed {len(chunks)} chunks từ {len(all_documents)} documents")
        return len(chunks)
    
    def clear(self):
        """Xóa toàn bộ collection"""
        try:
            self.client.delete_collection(self.COLLECTION_NAME)
            print(f"  🗑️ Deleted collection: {self.COLLECTION_NAME}")
        except Exception:
            pass
        
        self._vector_store = None
    
    def similarity_search(self, query: str, k: int = 3) -> List[Document]:
        """
        Tìm kiếm documents tương tự
        
        Args:
            query: Câu query
            k: Số lượng kết quả trả về
            
        Returns:
            List các Document tương tự
        """
        if self._vector_store is None:
            self.load()
        
        return self._vector_store.similarity_search(query, k=k)
    
    def get_retriever(self, search_type: str = "similarity", k: int = 3):
        """
        Lấy retriever để dùng trong RAG chain
        
        Args:
            search_type: Loại search (similarity, mmr, etc.)
            k: Số lượng documents trả về
            
        Returns:
            Retriever object
        """
        if self._vector_store is None:
            self.load()
        
        return self._vector_store.as_retriever(
            search_type=search_type, 
            search_kwargs={"k": k}
        )
