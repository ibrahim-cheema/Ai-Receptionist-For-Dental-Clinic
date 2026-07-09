import os
import json
import numpy as np
from typing import List, Dict, Any, Optional
import pypdf
import docx2txt
from openai import OpenAI
from app.core.config import settings

# Base storage path for uploaded documents and vector index
KB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "rag", "storage")
INDEX_PATH = os.path.join(KB_DIR, "index.json")

class RagService:
    @staticmethod
    def initialize():
        """Ensures storage directory exists."""
        os.makedirs(KB_DIR, exist_ok=True)
        if not os.path.exists(INDEX_PATH):
            with open(INDEX_PATH, "w") as f:
                json.dump({"documents": {}, "chunks": []}, f)

    @classmethod
    def get_openai_client(cls) -> Optional[OpenAI]:
        if not settings.OPENAI_API_KEY or "your_openai" in settings.OPENAI_API_KEY:
            return None
        return OpenAI(api_key=settings.OPENAI_API_KEY)

    @classmethod
    def list_documents(cls) -> List[Dict[str, Any]]:
        cls.initialize()
        try:
            with open(INDEX_PATH, "r") as f:
                data = json.load(f)
            docs = []
            for name, meta in data.get("documents", {}).items():
                docs.append({
                    "filename": name,
                    "uploaded_at": meta.get("uploaded_at"),
                    "char_count": meta.get("char_count"),
                    "chunk_count": meta.get("chunk_count")
                })
            return docs
        except Exception as e:
            print(f"Error listing documents: {e}")
            return []

    @classmethod
    def extract_text(cls, filepath: str) -> str:
        ext = os.path.splitext(filepath)[1].lower()
        if ext == ".pdf":
            text = ""
            with open(filepath, "rb") as f:
                reader = pypdf.PdfReader(f)
                for page in reader.pages:
                    content = page.extract_text()
                    if content:
                        text += content + "\n"
            return text
        elif ext in [".docx", ".doc"]:
            return docx2txt.process(filepath)
        elif ext == ".txt":
            with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()
        else:
            raise ValueError(f"Unsupported file extension: {ext}")

    @classmethod
    def chunk_text(cls, text: str, chunk_size: int = 600, overlap: int = 150) -> List[str]:
        chunks = []
        words = text.split()
        if not words:
            return []
            
        step = chunk_size - overlap
        current = 0
        while current < len(words):
            chunk_words = words[current:current + chunk_size]
            chunks.append(" ".join(chunk_words))
            if current + chunk_size >= len(words):
                break
            current += step
        return chunks

    @classmethod
    def get_embedding(cls, text: str, client: OpenAI) -> List[float]:
        try:
            response = client.embeddings.create(
                model="text-embedding-3-small",
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            print(f"OpenAI embedding generation failed: {e}")
            # Return dummy zero-vector if failure occurs
            return [0.0] * 1536

    @classmethod
    def index_document(cls, filename: str, content: bytes) -> bool:
        cls.initialize()
        filepath = os.path.join(KB_DIR, filename)
        
        # Save file to disk
        with open(filepath, "wb") as f:
            f.write(content)
            
        try:
            # Extract text
            text = cls.extract_text(filepath)
            chunks = cls.chunk_text(text)
            
            with open(INDEX_PATH, "r") as f:
                index_data = json.load(f)
                
            client = cls.get_openai_client()
            
            # Generate embeddings
            new_chunks = []
            if client:
                print(f"Generating OpenAI embeddings for {len(chunks)} chunks...")
                for idx, chunk in enumerate(chunks):
                    emb = cls.get_embedding(chunk, client)
                    new_chunks.append({
                        "id": f"{filename}_{idx}",
                        "source": filename,
                        "text": chunk,
                        "embedding": emb
                    })
            else:
                # Local keyword fallback placeholder embeddings (zeros)
                print("No OpenAI API key found, indexing text chunks for local keyword search fallback.")
                for idx, chunk in enumerate(chunks):
                    new_chunks.append({
                        "id": f"{filename}_{idx}",
                        "source": filename,
                        "text": chunk,
                        "embedding": [0.0] * 1536
                    })
                    
            # Update index
            from datetime import datetime, timezone
            index_data["documents"][filename] = {
                "uploaded_at": datetime.now(timezone.utc).isoformat(),
                "char_count": len(text),
                "chunk_count": len(chunks)
            }
            
            # Remove previous chunks of this document if it was re-uploaded
            index_data["chunks"] = [c for c in index_data["chunks"] if c["source"] != filename]
            index_data["chunks"].extend(new_chunks)
            
            with open(INDEX_PATH, "w") as f:
                json.dump(index_data, f)
                
            return True
        except Exception as e:
            print(f"Failed to index document {filename}: {e}")
            if os.path.exists(filepath):
                os.remove(filepath)
            return False

    @classmethod
    def delete_document(cls, filename: str) -> bool:
        cls.initialize()
        filepath = os.path.join(KB_DIR, filename)
        if os.path.exists(filepath):
            os.remove(filepath)
            
        try:
            with open(INDEX_PATH, "r") as f:
                index_data = json.load(f)
                
            if filename in index_data.get("documents", {}):
                del index_data["documents"][filename]
                
            index_data["chunks"] = [c for c in index_data["chunks"] if c["source"] != filename]
            
            with open(INDEX_PATH, "w") as f:
                json.dump(index_data, f)
            return True
        except Exception as e:
            print(f"Failed to delete document {filename} from index: {e}")
            return False

    @classmethod
    def query_knowledge_base(cls, query: str, limit: int = 3) -> str:
        """
        Queries the indexed knowledge base using cosine similarity of OpenAI embeddings.
        Falls back to keyword matching if OpenAI is not configured.
        """
        cls.initialize()
        try:
            with open(INDEX_PATH, "r") as f:
                index_data = json.load(f)
                
            chunks = index_data.get("chunks", [])
            if not chunks:
                return ""
                
            client = cls.get_openai_client()
            if client:
                query_emb = cls.get_embedding(query, client)
                
                # Perform cosine similarity
                similarities = []
                for chunk in chunks:
                    v1 = np.array(query_emb)
                    v2 = np.array(chunk["embedding"])
                    dot = np.dot(v1, v2)
                    norm_v1 = np.linalg.norm(v1)
                    norm_v2 = np.linalg.norm(v2)
                    if norm_v1 > 0 and norm_v2 > 0:
                        sim = dot / (norm_v1 * norm_v2)
                    else:
                        sim = 0.0
                    similarities.append((sim, chunk["text"]))
                    
                # Sort by similarity desc
                similarities.sort(key=lambda x: x[0], reverse=True)
                top_chunks = [item[1] for item in similarities[:limit]]
                return "\n\n".join(top_chunks)
            else:
                # Basic token matching fallback
                query_tokens = set(query.lower().split())
                matches = []
                for chunk in chunks:
                    chunk_text = chunk["text"].lower()
                    score = sum(1 for token in query_tokens if token in chunk_text)
                    matches.append((score, chunk["text"]))
                    
                matches.sort(key=lambda x: x[0], reverse=True)
                top_chunks = [item[1] for item in matches[:limit] if item[0] > 0]
                return "\n\n".join(top_chunks)
        except Exception as e:
            print(f"Error querying knowledge base: {e}")
            return ""
            
    @classmethod
    def reindex_all(cls) -> bool:
        """Re-indexes all files in the KB_DIR from scratch."""
        cls.initialize()
        try:
            files = [f for f in os.listdir(KB_DIR) if os.path.isfile(os.path.join(KB_DIR, f)) and f != "index.json"]
            print(f"Re-indexing {len(files)} files...")
            
            # Reset index file
            with open(INDEX_PATH, "w") as f:
                json.dump({"documents": {}, "chunks": []}, f)
                
            for filename in files:
                filepath = os.path.join(KB_DIR, filename)
                with open(filepath, "rb") as f:
                    content = f.read()
                cls.index_document(filename, content)
            return True
        except Exception as e:
            print(f"Error reindexing all files: {e}")
            return False
