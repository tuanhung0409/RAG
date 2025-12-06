"""
RAG Service Module
Quản lý RAG (Retrieval-Augmented Generation) chain
"""
from typing import List

from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from langchain_core.documents import Document

from .llm_service import LLMService
from .vector_db_service import VectorDBService


class RAGService:
    """Service class để quản lý RAG pipeline"""
    
    def __init__(self, 
                 llm_service: LLMService,
                 vector_db_service: VectorDBService,
                 prompt_template: str = None):
        """
        Khởi tạo RAG Service
        
        Args:
            llm_service: LLM Service instance
            vector_db_service: Vector DB Service instance
            prompt_template: Template cho prompt (optional)
        """
        self.llm_service = llm_service
        self.vector_db_service = vector_db_service
        self._chain = None
        
        # Default prompt template
        self.prompt_template = prompt_template or """Sử dụng thông tin sau đây để trả lời câu hỏi. Nếu bạn không biết câu trả lời, hãy nói không biết, đừng cố tạo ra câu trả lời.

Context: {context}

Question: {question}

Answer:"""
    
    @staticmethod
    def format_docs(docs: List[Document]) -> str:
        """
        Format list documents thành string
        
        Args:
            docs: List các Document
            
        Returns:
            Formatted string
        """
        return "\n\n".join(doc.page_content for doc in docs)
    
    def create_chain(self, k: int = 3):
        """
        Tạo RAG chain
        
        Args:
            k: Số lượng documents retrieve
            
        Returns:
            RAG chain
        """
        # Lấy retriever từ vector db
        retriever = self.vector_db_service.get_retriever(k=k)
        
        # Tạo prompt
        prompt = self.llm_service.create_prompt_template(self.prompt_template)
        
        # Tạo LCEL chain
        self._chain = (
            {"context": retriever | self.format_docs, "question": RunnablePassthrough()}
            | prompt
            | self.llm_service.llm
            | StrOutputParser()
        )
        
        return self._chain
    
    @property
    def chain(self):
        """Get or create chain"""
        if self._chain is None:
            self.create_chain()
        return self._chain
    
    def invoke(self, question: str) -> str:
        """
        Chạy RAG chain với câu hỏi
        
        Args:
            question: Câu hỏi từ user
            
        Returns:
            Câu trả lời từ LLM
        """
        return self.chain.invoke(question)
    
    def reload(self):
        """Reload RAG chain (sau khi update vector db)"""
        self._chain = None
        self.create_chain()
    
    def update_prompt(self, new_template: str):
        """
        Cập nhật prompt template
        
        Args:
            new_template: Template mới
        """
        self.prompt_template = new_template
        self.reload()
    
    def get_relevant_documents(self, question: str, k: int = 3) -> List[Document]:
        """
        Lấy documents liên quan đến câu hỏi (không qua LLM)
        
        Args:
            question: Câu hỏi
            k: Số lượng documents
            
        Returns:
            List các Document liên quan
        """
        return self.vector_db_service.similarity_search(question, k=k)
