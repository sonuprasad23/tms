"""
Ultra Doc-Intelligence - FastAPI Main Application
API endpoints for document upload, Q&A, and structured extraction
"""
import os
import tempfile
import shutil
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse

from .config import get_settings
from .models import (
    UploadResponse, AskRequest, AskResponse,
    ExtractRequest, ShipmentData,
    DocumentListResponse, DocumentInfo, HealthResponse
)
from .document_processor import DocumentProcessor
from .vector_store import VectorStore
from .rag_engine import RAGEngine
from .extractor import StructuredExtractor


# Global instances
doc_processor: DocumentProcessor = None
vector_store: VectorStore = None
rag_engine: RAGEngine = None
extractor: StructuredExtractor = None

# Frontend directory path
FRONTEND_DIR = Path(__file__).parent.parent / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize components on startup"""
    global doc_processor, vector_store, rag_engine, extractor
    
    # Initialize components
    doc_processor = DocumentProcessor()
    vector_store = VectorStore()
    rag_engine = RAGEngine(doc_processor, vector_store)
    extractor = StructuredExtractor()
    
    print("Ultra Doc-Intelligence initialized")
    
    yield
    
    # Cleanup on shutdown
    print("Shutting down Ultra Doc-Intelligence")


# Create FastAPI app
app = FastAPI(
    title="Ultra Doc-Intelligence",
    description="AI-powered logistics document Q&A system with RAG, guardrails, and structured extraction",
    version="1.0.0",
    lifespan=lifespan
)


# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ----- Static File Routes -----

@app.get("/")
async def serve_index():
    """Serve the frontend HTML"""
    index_path = FRONTEND_DIR / "index.html"
    if index_path.exists():
        return FileResponse(index_path, media_type="text/html")
    return HTMLResponse("<h1>Ultra Doc-Intelligence API</h1><p><a href='/docs'>API Docs</a></p>")


@app.get("/styles.css")
async def serve_css():
    """Serve CSS file"""
    css_path = FRONTEND_DIR / "styles.css"
    if css_path.exists():
        return FileResponse(css_path, media_type="text/css")
    raise HTTPException(status_code=404, detail="CSS not found")


@app.get("/app.js")
async def serve_js():
    """Serve JavaScript file"""
    js_path = FRONTEND_DIR / "app.js"
    if js_path.exists():
        return FileResponse(js_path, media_type="application/javascript")
    raise HTTPException(status_code=404, detail="JS not found")


# ----- API Endpoints -----

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return HealthResponse(status="healthy", version="1.0.0")


@app.post("/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)):
    """
    Upload and process a logistics document
    
    Supports: PDF, DOCX, TXT files
    """
    # Validate file type
    allowed_extensions = {".pdf", ".docx", ".doc", ".txt"}
    file_ext = os.path.splitext(file.filename)[1].lower()
    
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file_ext}. Allowed: {', '.join(allowed_extensions)}"
        )
    
    # Save file temporarily
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp_file:
            shutil.copyfileobj(file.file, tmp_file)
            tmp_path = tmp_file.name
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")
    
    try:
        # Process document
        doc_id, chunks, embeddings = doc_processor.process_document(
            file_path=tmp_path,
            filename=file.filename
        )
        
        # Store in vector database
        vector_store.create_collection(doc_id, file.filename)
        vector_store.add_chunks(doc_id, chunks, embeddings)
        
        return UploadResponse(
            doc_id=doc_id,
            filename=file.filename,
            chunks_count=len(chunks),
            message=f"Document processed successfully. Created {len(chunks)} chunks."
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Document processing failed: {str(e)}")
    
    finally:
        # Cleanup temp file
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


@app.post("/ask", response_model=AskResponse)
async def ask_question(request: AskRequest):
    """Ask a question about an uploaded document with optional conversation context"""
    try:
        response = rag_engine.ask(
            doc_id=request.doc_id,
            question=request.question,
            context=request.context
        )
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Question answering failed: {str(e)}")


@app.post("/extract")
async def extract_shipment_data(request: ExtractRequest):
    """
    Extract structured shipment data from an uploaded document
    
    Returns JSON with shipment fields (null for missing data)
    """
    # Get document text
    doc_text = doc_processor.get_document_text(request.doc_id)
    
    if not doc_text:
        raise HTTPException(
            status_code=404,
            detail=f"Document not found: {request.doc_id}"
        )
    
    try:
        shipment_data = extractor.extract(doc_text)
        return {"data": shipment_data}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Extraction failed: {str(e)}")


@app.get("/documents", response_model=DocumentListResponse)
async def list_documents():
    """List all uploaded documents"""
    docs = vector_store.list_documents()
    
    return DocumentListResponse(
        documents=[
            DocumentInfo(
                doc_id=d["doc_id"],
                filename=d["filename"],
                chunks_count=d["chunks_count"],
                uploaded_at=d["uploaded_at"]
            )
            for d in docs
        ]
    )


@app.delete("/documents/{doc_id}")
async def delete_document(doc_id: str):
    """Delete an uploaded document"""
    if not vector_store.document_exists(doc_id):
        raise HTTPException(status_code=404, detail="Document not found")
    
    success = vector_store.delete_document(doc_id)
    
    if success:
        return {"message": f"Document {doc_id} deleted successfully"}
    else:
        raise HTTPException(status_code=500, detail="Failed to delete document")
