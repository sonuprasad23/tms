"""
Document Processor Module
Handles document parsing, text extraction, chunking, and embeddings
Uses PyMuPDF for PDFs and python-docx for DOCX files
"""
import os
import uuid
import hashlib
from typing import List, Tuple, Dict, Optional

from openai import OpenAI

from .config import get_settings


class DocumentProcessor:
    """Processes logistics documents into chunks with embeddings"""
    
    def __init__(self):
        self.settings = get_settings()
        self.client = OpenAI(
            api_key=self.settings.openrouter_api_key,
            base_url=self.settings.openrouter_base_url
        )
        
        # Store document texts for later retrieval
        self._document_texts: Dict[str, str] = {}
        
        # Chunking parameters
        self.chunk_size = self.settings.chunk_size
        self.chunk_overlap = self.settings.chunk_overlap
    
    def process_document(
        self,
        file_path: str,
        filename: str
    ) -> Tuple[str, List[Dict], List[List[float]]]:
        """
        Process a document: parse, chunk, and generate embeddings
        
        Returns:
            doc_id: Unique document identifier
            chunks: List of chunk dictionaries with text and metadata
            embeddings: List of embedding vectors
        """
        # Generate document ID
        doc_id = self._generate_doc_id(file_path, filename)
        
        # Parse document based on file type
        text = self._parse_document(file_path, filename)
        
        if not text or len(text.strip()) < 10:
            raise ValueError("Document appears to be empty or could not be parsed")
        
        # Store full text for extraction later
        self._document_texts[doc_id] = text
        
        # Create chunks with metadata
        chunks = self._create_chunks(text, filename)
        
        if not chunks:
            raise ValueError("No valid chunks could be created from document")
        
        # Generate embeddings for each chunk
        embeddings = self._generate_embeddings([c["text"] for c in chunks])
        
        return doc_id, chunks, embeddings
    
    def _parse_document(self, file_path: str, filename: str) -> str:
        """Parse document and extract text based on file type"""
        ext = os.path.splitext(filename)[1].lower()
        
        if ext == ".pdf":
            return self._parse_pdf(file_path)
        elif ext in [".docx", ".doc"]:
            return self._parse_docx(file_path)
        elif ext == ".txt":
            return self._parse_txt(file_path)
        else:
            raise ValueError(f"Unsupported file type: {ext}")
    
    def _parse_pdf(self, file_path: str) -> str:
        """Parse PDF using PyMuPDF"""
        try:
            import fitz  # PyMuPDF
            
            text_parts = []
            doc = fitz.open(file_path)
            
            for page_num, page in enumerate(doc, 1):
                page_text = page.get_text("text")
                if page_text.strip():
                    text_parts.append(f"[Page {page_num}]\n{page_text}")
            
            doc.close()
            return "\n\n".join(text_parts)
            
        except Exception as e:
            raise ValueError(f"Failed to parse PDF: {str(e)}")
    
    def _parse_docx(self, file_path: str) -> str:
        """Parse DOCX using python-docx"""
        try:
            from docx import Document
            
            doc = Document(file_path)
            paragraphs = []
            
            for para in doc.paragraphs:
                if para.text.strip():
                    paragraphs.append(para.text)
            
            # Also extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                    if row_text:
                        paragraphs.append(row_text)
            
            return "\n\n".join(paragraphs)
            
        except Exception as e:
            raise ValueError(f"Failed to parse DOCX: {str(e)}")
    
    def _parse_txt(self, file_path: str) -> str:
        """Parse plain text file"""
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()
        except Exception as e:
            raise ValueError(f"Failed to parse TXT: {str(e)}")
    
    def _create_chunks(self, text: str, filename: str) -> List[Dict]:
        """Split text into overlapping chunks with metadata"""
        chunks = []
        
        # Split into paragraphs first
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        
        current_chunk = ""
        current_page = 1
        
        for para in paragraphs:
            # Check for page markers
            if para.startswith("[Page "):
                try:
                    page_str = para.split("]")[0].replace("[Page ", "")
                    current_page = int(page_str)
                    para = para.split("]", 1)[1].strip() if "]" in para else para
                except:
                    pass
            
            # Add paragraph to current chunk
            if len(current_chunk) + len(para) < self.chunk_size:
                current_chunk += para + "\n\n"
            else:
                # Save current chunk if it has content
                if current_chunk.strip():
                    chunks.append({
                        "text": current_chunk.strip(),
                        "metadata": {
                            "filename": filename,
                            "page": current_page,
                            "chunk_index": len(chunks)
                        }
                    })
                
                # Start new chunk with overlap
                overlap_text = current_chunk[-self.chunk_overlap:] if len(current_chunk) > self.chunk_overlap else ""
                current_chunk = overlap_text + para + "\n\n"
        
        # Don't forget the last chunk
        if current_chunk.strip():
            chunks.append({
                "text": current_chunk.strip(),
                "metadata": {
                    "filename": filename,
                    "page": current_page,
                    "chunk_index": len(chunks)
                }
            })
        
        return chunks
    
    def _generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings using OpenRouter API"""
        embeddings = []
        
        for text in texts:
            try:
                response = self.client.embeddings.create(
                    model=self.settings.embedding_model,
                    input=text[:8000]  # Limit to avoid token limits
                )
                embeddings.append(response.data[0].embedding)
            except Exception as e:
                # Fallback: create a simple hash-based embedding for testing
                print(f"Embedding API error: {e}, using fallback")
                embeddings.append(self._fallback_embedding(text))
        
        return embeddings
    
    def _fallback_embedding(self, text: str) -> List[float]:
        """Create a simple fallback embedding when API fails"""
        import hashlib
        # Create a deterministic pseudo-embedding from text hash
        hash_bytes = hashlib.sha256(text.encode()).digest()
        # Expand to 1536 dimensions (OpenAI embedding size)
        embedding = []
        for i in range(1536):
            byte_idx = i % len(hash_bytes)
            embedding.append((hash_bytes[byte_idx] - 128) / 128.0)
        return embedding
    
    def _generate_doc_id(self, file_path: str, filename: str) -> str:
        """Generate unique document ID"""
        content_hash = hashlib.md5(f"{file_path}{filename}".encode()).hexdigest()[:8]
        return f"doc_{content_hash}_{uuid.uuid4().hex[:8]}"
    
    def get_document_text(self, doc_id: str) -> Optional[str]:
        """Retrieve stored document text for extraction"""
        return self._document_texts.get(doc_id)
    
    def get_embedding(self, text: str) -> List[float]:
        """Generate embedding for a single text (for queries)"""
        try:
            response = self.client.embeddings.create(
                model=self.settings.embedding_model,
                input=text[:8000]
            )
            return response.data[0].embedding
        except Exception as e:
            print(f"Query embedding error: {e}, using fallback")
            return self._fallback_embedding(text)
