"""
Shared functionality for email analysis with ChromaDB and Ollama
"""

import mailbox
import chromadb
from chromadb.utils import embedding_functions
import re
from email.utils import parsedate_to_datetime


class EmailDatabase:
    """Manages ChromaDB connection and collection for emails"""
    
    def __init__(self, collection_name: str = "gmail_emails", db_path: str = "./chroma_db"):
        self.collection_name = collection_name
        self.db_path = db_path
        
        # Initialize ChromaDB
        self.client = chromadb.PersistentClient(path=db_path)
        
        # Use Ollama embedding function
        self.embedding_function = embedding_functions.OllamaEmbeddingFunction(
            url="http://localhost:11434/api/embeddings",
            model_name="nomic-embed-text"
        )
        
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            embedding_function=self.embedding_function
        )
    
    def get_collection(self):
        """Get the ChromaDB collection"""
        return self.collection
    
    def count(self):
        """Get count of emails in collection"""
        return self.collection.count()
    
    @staticmethod
    def clean_text(text: str) -> str:
        """Clean and normalize text content"""
        if not text:
            return ""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove HTML tags (basic)
        text = re.sub(r'<[^>]+>', '', text)
        return text.strip()
    
    @staticmethod
    def extract_email_body(message) -> str:
        """Extract text body from email message"""
        body = ""
        
        if message.is_multipart():
            for part in message.walk():
                content_type = part.get_content_type()
                if content_type == "text/plain":
                    try:
                        payload = part.get_payload(decode=True)
                        if payload:
                            body += payload.decode('utf-8', errors='ignore')
                    except:
                        pass
        else:
            try:
                payload = message.get_payload(decode=True)
                if payload:
                    body = payload.decode('utf-8', errors='ignore')
            except:
                body = str(message.get_payload())
        
        return EmailDatabase.clean_text(body)
