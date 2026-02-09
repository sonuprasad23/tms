"""
Vector Store Module using NumPy
In-memory vector storage with cosine similarity search
"""
import json
import pickle
from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path

import numpy as np

from .config import get_settings


class VectorStore:
    """NumPy-based in-memory vector store for document embeddings"""
    
    def __init__(self):
        self.settings = get_settings()
        
        # Ensure persist directory exists
        self.persist_dir = Path(self.settings.chroma_persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        
        # In-memory storage
        self._collections: Dict[str, Dict[str, Any]] = {}
        self._doc_metadata: Dict[str, Dict[str, Any]] = {}
        
        # Load existing data
        self._load_from_disk()
    
    def _load_from_disk(self):
        """Load existing collections from disk"""
        index_file = self.persist_dir / "index.json"
        if index_file.exists():
            try:
                with open(index_file, "r") as f:
                    self._doc_metadata = json.load(f)
                
                # Load each collection
                for doc_id in self._doc_metadata.keys():
                    collection_file = self.persist_dir / f"{doc_id}.pkl"
                    if collection_file.exists():
                        with open(collection_file, "rb") as f:
                            self._collections[doc_id] = pickle.load(f)
            except Exception as e:
                print(f"Warning: Failed to load vector store: {e}")
    
    def _save_to_disk(self):
        """Save collections to disk"""
        try:
            # Save index
            index_file = self.persist_dir / "index.json"
            with open(index_file, "w") as f:
                json.dump(self._doc_metadata, f, indent=2)
            
            # Save each collection
            for doc_id, collection in self._collections.items():
                collection_file = self.persist_dir / f"{doc_id}.pkl"
                with open(collection_file, "wb") as f:
                    pickle.dump(collection, f)
        except Exception as e:
            print(f"Warning: Failed to save vector store: {e}")
    
    def create_collection(
        self,
        doc_id: str,
        filename: str
    ):
        """Create a new collection for a document"""
        # Initialize empty collection
        self._collections[doc_id] = {
            "embeddings": None,
            "documents": [],
            "metadatas": [],
            "ids": []
        }
        
        # Store metadata
        self._doc_metadata[doc_id] = {
            "filename": filename,
            "uploaded_at": datetime.now().isoformat(),
            "chunks_count": 0
        }
        
        self._save_to_disk()
    
    def add_chunks(
        self,
        doc_id: str,
        chunks: List[Dict],
        embeddings: List[List[float]]
    ):
        """Add chunks with embeddings to the document collection
        
        Args:
            doc_id: Document ID
            chunks: List of chunk dictionaries with 'text' and 'metadata' keys
            embeddings: List of embedding vectors
        """
        if doc_id not in self._collections:
            raise ValueError(f"Collection {doc_id} does not exist")
        
        collection = self._collections[doc_id]
        
        # Store embeddings as numpy array
        collection["embeddings"] = np.array(embeddings)
        collection["documents"] = [chunk["text"] for chunk in chunks]
        collection["ids"] = [f"{doc_id}_chunk_{i}" for i in range(len(chunks))]
        collection["metadatas"] = [
            {
                "doc_id": doc_id,
                "page": chunk.get("metadata", {}).get("page", 0),
                "chunk_index": chunk.get("metadata", {}).get("chunk_index", i)
            }
            for i, chunk in enumerate(chunks)
        ]
        
        # Update metadata
        self._doc_metadata[doc_id]["chunks_count"] = len(chunks)
        
        self._save_to_disk()
    
    def search(
        self,
        doc_id: str,
        query_embedding: List[float],
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Search for similar chunks in a document using cosine similarity
        
        Returns:
            List of results with text, metadata, and similarity scores
        """
        if doc_id not in self._collections:
            return []
        
        collection = self._collections[doc_id]
        
        if collection["embeddings"] is None or len(collection["documents"]) == 0:
            return []
        
        # Convert query to numpy array
        query_vec = np.array(query_embedding)
        
        # Compute cosine similarity
        embeddings = collection["embeddings"]
        
        # Normalize vectors
        query_norm = query_vec / (np.linalg.norm(query_vec) + 1e-10)
        embeddings_norm = embeddings / (np.linalg.norm(embeddings, axis=1, keepdims=True) + 1e-10)
        
        # Compute similarities
        similarities = np.dot(embeddings_norm, query_norm)
        
        # Get top-k indices
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        # Prepare results
        results = []
        for idx in top_indices:
            results.append({
                "text": collection["documents"][idx],
                "metadata": collection["metadatas"][idx],
                "similarity": float(similarities[idx]),
                "page": collection["metadatas"][idx].get("page")
            })
        
        return results
    
    def get_document_info(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """Get information about a stored document"""
        return self._doc_metadata.get(doc_id)
    
    def list_documents(self) -> List[Dict[str, Any]]:
        """List all stored documents"""
        documents = []
        
        for doc_id, metadata in self._doc_metadata.items():
            documents.append({
                "doc_id": doc_id,
                "filename": metadata.get("filename", "Unknown"),
                "chunks_count": metadata.get("chunks_count", 0),
                "uploaded_at": metadata.get("uploaded_at", "")
            })
        
        return documents
    
    def document_exists(self, doc_id: str) -> bool:
        """Check if a document exists in the store"""
        return doc_id in self._doc_metadata
    
    def delete_document(self, doc_id: str) -> bool:
        """Delete a document and its collection"""
        try:
            # Remove from memory
            if doc_id in self._collections:
                del self._collections[doc_id]
            if doc_id in self._doc_metadata:
                del self._doc_metadata[doc_id]
            
            # Remove from disk
            collection_file = self.persist_dir / f"{doc_id}.pkl"
            if collection_file.exists():
                collection_file.unlink()
            
            self._save_to_disk()
            return True
        except Exception:
            return False
