"""
Pydantic models for API requests and responses
"""
from typing import Optional, List
from pydantic import BaseModel, Field
from datetime import datetime


# === Request Models ===

class AskRequest(BaseModel):
    """Request model for /ask endpoint"""
    doc_id: str = Field(..., description="Document ID to query")
    question: str = Field(..., description="Question to ask about the document")
    context: Optional[str] = Field(None, description="Conversation context for memory")


class ExtractRequest(BaseModel):
    """Request model for /extract endpoint"""
    doc_id: str = Field(..., description="Document ID to extract data from")


# === Response Models ===

class SourceChunk(BaseModel):
    """Source chunk with metadata"""
    text: str = Field(..., description="Chunk text content")
    page: Optional[int] = Field(None, description="Page number if available")
    similarity: float = Field(..., description="Similarity score 0-1")


class UploadResponse(BaseModel):
    """Response from document upload"""
    doc_id: str = Field(..., description="Unique document identifier")
    filename: str = Field(..., description="Original filename")
    chunks_count: int = Field(..., description="Number of chunks created")
    message: str = Field("Document processed successfully", description="Status message")


class AskResponse(BaseModel):
    """Response from question answering"""
    answer: str = Field(..., description="Generated answer")
    sources: List[SourceChunk] = Field(default_factory=list, description="Source chunks used")
    confidence: float = Field(..., description="Confidence score 0-1")
    guardrail_triggered: bool = Field(False, description="Whether a guardrail was triggered")
    guardrail_reason: Optional[str] = Field(None, description="Reason if guardrail triggered")


class ShipmentData(BaseModel):
    """Structured shipment data extraction"""
    shipment_id: Optional[str] = Field(None, description="Shipment/Load ID")
    shipper: Optional[str] = Field(None, description="Shipper name and address")
    consignee: Optional[str] = Field(None, description="Consignee name and address")
    pickup_datetime: Optional[str] = Field(None, description="Pickup date/time in ISO format")
    delivery_datetime: Optional[str] = Field(None, description="Delivery date/time in ISO format")
    equipment_type: Optional[str] = Field(None, description="Equipment type (e.g., Dry Van, Reefer)")
    mode: Optional[str] = Field(None, description="Transport mode (e.g., FTL, LTL)")
    rate: Optional[float] = Field(None, description="Rate amount")
    currency: Optional[str] = Field(None, description="Currency code (e.g., USD)")
    weight: Optional[str] = Field(None, description="Weight with unit")
    carrier_name: Optional[str] = Field(None, description="Carrier/Trucking company name")


class DocumentInfo(BaseModel):
    """Document information"""
    doc_id: str
    filename: str
    chunks_count: int
    uploaded_at: str


class DocumentListResponse(BaseModel):
    """Response for listing documents"""
    documents: List[DocumentInfo] = Field(default_factory=list)


class HealthResponse(BaseModel):
    """Health check response"""
    status: str = "healthy"
    version: str = "1.0.0"
