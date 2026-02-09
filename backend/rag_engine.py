"""
RAG Engine Module
Handles question answering with retrieval, guardrails, and confidence scoring via OpenRouter
"""
from typing import List, Dict, Any, Tuple, Optional
import re

from openai import OpenAI

from .config import get_settings
from .document_processor import DocumentProcessor
from .vector_store import VectorStore
from .models import AskResponse, SourceChunk


class RAGEngine:
    """RAG Engine for document Q&A with guardrails and confidence scoring"""
    
    def __init__(
        self,
        document_processor: DocumentProcessor,
        vector_store: VectorStore
    ):
        self.settings = get_settings()
        self.doc_processor = document_processor
        self.vector_store = vector_store
        
        # Initialize OpenAI client with OpenRouter endpoint
        self.openai_client = OpenAI(
            api_key=self.settings.openrouter_api_key,
            base_url=self.settings.openrouter_base_url
        )
    
    def ask(self, doc_id: str, question: str, context: str = None) -> AskResponse:
        """Answer a question using LLM with full context - no pre-generation blocking"""
        
        # Check document exists
        if not self.vector_store.document_exists(doc_id):
            return AskResponse(
                answer="Document not found. Please upload a document first.",
                sources=[],
                confidence=0.0,
                guardrail_triggered=True,
                guardrail_reason="Document not found"
            )
        
        # Store conversation context
        self.conversation_context = context
        
        # Get query embedding and search for relevant chunks
        query_embedding = self.doc_processor.get_embedding(question)
        search_results = self.vector_store.search(
            doc_id=doc_id,
            query_embedding=query_embedding,
            top_k=self.settings.top_k_chunks
        )
        
        # Build context from chunks (even if low similarity - let LLM decide)
        doc_context = self._build_context(search_results) if search_results else "No document chunks retrieved."
        
        # Generate answer - ALWAYS send to LLM, let it figure out what's answerable
        answer = self._generate_answer(question, doc_context)
        
        # Calculate confidence based on search results and answer quality
        confidence = self._calculate_confidence(search_results, answer, question) if search_results else 0.5
        
        return AskResponse(
            answer=answer,
            sources=self._format_sources(search_results) if search_results else [],
            confidence=confidence,
            guardrail_triggered=False
        )
    
    def _apply_guardrails(
        self,
        search_results: List[Dict[str, Any]],
        question: str
    ) -> Dict[str, Any]:
        """
        Apply pre-retrieval guardrails
        
        Guardrails:
        1. Similarity threshold - reject if best match is too low
        2. Context relevance - check if question terms appear in context
        """
        # Guardrail 1: Similarity threshold
        best_similarity = max(r["similarity"] for r in search_results)
        
        if best_similarity < self.settings.similarity_threshold:
            return {
                "triggered": True,
                "reason": f"Low retrieval similarity ({best_similarity:.2f})",
                "message": "I couldn't find relevant information in the document to answer this question. The content may not be present in the uploaded document.",
                "confidence": best_similarity * 0.5
            }
        
        # Guardrail 2: Context relevance check
        question_keywords = self._extract_keywords(question)
        context_text = " ".join(r["text"].lower() for r in search_results)
        
        keyword_matches = sum(1 for kw in question_keywords if kw.lower() in context_text)
        keyword_ratio = keyword_matches / len(question_keywords) if question_keywords else 0
        
        if keyword_ratio < 0.2 and best_similarity < 0.5:
            return {
                "triggered": True,
                "reason": "Question keywords not found in context",
                "message": "The question doesn't seem to relate to the content in this document. Please ask about information contained in the uploaded document.",
                "confidence": (best_similarity + keyword_ratio) * 0.3
            }
        
        return {"triggered": False}
    
    def _build_context(self, search_results: List[Dict[str, Any]]) -> str:
        """Build context string from search results"""
        context_parts = []
        
        for i, result in enumerate(search_results, 1):
            section = result.get("section", "")
            page = result.get("page", "")
            text = result["text"]
            
            header = f"[Source {i}"
            if section:
                header += f" - {section}"
            if page:
                header += f" (Page {page})"
            header += "]"
            
            context_parts.append(f"{header}\n{text}")
        
        return "\n\n---\n\n".join(context_parts)
    
    def _generate_answer(self, question: str, context: str) -> str:
        """Generate answer using LLM with grounding, chain-of-thought, and strict guardrails"""
        
        system_prompt = """You are a helpful logistics document assistant. Your goal is to provide accurate, friendly answers based ONLY on the provided information.

## GROUNDING RULES (NEVER VIOLATE):
1. **ONLY use information explicitly present** in the provided context
2. **NEVER hallucinate** or make up information not in the context
3. **Quote exact values** - dates, amounts, names, addresses must match the source exactly
4. **If information is NOT found**, clearly say: "I don't see [X] in the documents provided"
5. **Distinguish between documents** - when multiple documents exist, specify which document contains what

## RESPONSE STYLE:
- Be **friendly and conversational** like a helpful colleague
- Be **concise** - no unnecessary filler words
- Use **formatting** for readability (bullet points for multiple items)
- **Cite the source** when quoting specific data (e.g., "According to the carrier rate confirmation...")

## CHAIN OF THOUGHT (internal reasoning):
Before answering, mentally:
1. Identify what the user is asking for
2. Search the context for relevant information
3. If found → quote it exactly with source
4. If NOT found → say so clearly, don't guess

## HANDLING MISSING INFO:
- Don't apologize excessively, just be direct
- Suggest what IS available if relevant
- Example: "I don't see a phone number in this document, but I did find the shipper's address: [address]"

## CONVERSATION AWARENESS:
- Consider conversation history to understand follow-up questions
- "it", "that", "those" likely refer to previously discussed items"""

        # Build user prompt with context
        conv_context = ""
        if hasattr(self, 'conversation_context') and self.conversation_context:
            conv_context = f"## Recent Conversation:\n{self.conversation_context}\n\n"

        user_prompt = f"""{conv_context}## Document Context:
{context}

---

**User Question:** {question}

**Instructions:** 
- Answer based ONLY on the context above
- If you find the answer, quote it with the source
- If you don't find it, say so clearly - don't guess
- Be friendly but precise"""

        response = self.openai_client.chat.completions.create(
            model=self.settings.generation_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.2,
            max_tokens=400  # Reduced for faster responses
        )
        
        return response.choices[0].message.content.strip()
    
    def _calculate_confidence(
        self,
        search_results: List[Dict[str, Any]],
        answer: str,
        question: str
    ) -> float:
        """
        Calculate confidence score based on multiple factors:
        1. Average similarity score (30%)
        2. Chunk agreement (20%)
        3. Context coverage (20%)
        4. Answer quality (30%) - boosted for good answers
        """
        # Factor 1: Average similarity score (boosted by 0.3 to normalize low embedding scores)
        similarities = [r["similarity"] for r in search_results]
        avg_similarity = sum(similarities) / len(similarities) if similarities else 0
        boosted_similarity = min(1.0, avg_similarity + 0.3)
        
        # Factor 2: Chunk agreement - do multiple chunks contain similar info?
        chunk_agreement = self._calculate_chunk_agreement(search_results)
        
        # Factor 3: Context coverage - how many answer terms are in context?
        context_coverage = self._calculate_context_coverage(answer, search_results)
        
        # Factor 4: Answer quality - is the answer reasonable length and not a refusal?
        answer_quality = self._calculate_answer_quality(answer)
        
        # Weighted combination with higher base for valid answers
        confidence = (
            0.30 * boosted_similarity +
            0.20 * chunk_agreement +
            0.20 * context_coverage +
            0.30 * answer_quality
        )
        
        # Boost valid answers
        if answer_quality > 0.5:
            confidence = min(1.0, confidence + 0.15)
        
        return min(1.0, max(0.0, confidence))
    
    def _calculate_chunk_agreement(self, search_results: List[Dict[str, Any]]) -> float:
        """Calculate how much the top chunks agree with each other"""
        if len(search_results) < 2:
            return 0.5
        
        # Simple heuristic: if top chunks have similar similarity scores, they agree
        similarities = [r["similarity"] for r in search_results[:3]]
        if not similarities:
            return 0.5
        
        max_sim = max(similarities)
        min_sim = min(similarities)
        
        # If range is small, chunks agree more
        agreement = 1.0 - (max_sim - min_sim)
        
        # Also check for overlapping terms
        texts = [r["text"].lower() for r in search_results[:3]]
        if len(texts) >= 2:
            words_0 = set(texts[0].split())
            words_1 = set(texts[1].split())
            overlap = len(words_0 & words_1) / max(len(words_0 | words_1), 1)
            agreement = (agreement + overlap) / 2
        
        return agreement
    
    def _calculate_context_coverage(
        self,
        answer: str,
        search_results: List[Dict[str, Any]]
    ) -> float:
        """Calculate how much of the answer is grounded in context"""
        # Extract key terms from answer
        answer_terms = self._extract_keywords(answer)
        
        if not answer_terms:
            return 0.5
        
        # Check how many terms appear in context
        context_text = " ".join(r["text"].lower() for r in search_results)
        
        matches = sum(1 for term in answer_terms if term.lower() in context_text)
        
        return matches / len(answer_terms)
    
    def _calculate_answer_quality(self, answer: str) -> float:
        """Calculate answer quality heuristic"""
        # Penalize very short or very long answers
        word_count = len(answer.split())
        
        if word_count < 3:
            return 0.2
        elif word_count > 200:
            return 0.6
        else:
            quality = 0.8
        
        # Penalize refusal answers
        refusal_phrases = [
            "not found", "cannot find", "no information",
            "not mentioned", "not available"
        ]
        
        if any(phrase in answer.lower() for phrase in refusal_phrases):
            return 0.3
        
        return quality
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract meaningful keywords from text"""
        # Remove common stop words
        stop_words = {
            "the", "a", "an", "is", "are", "was", "were", "be", "been",
            "being", "have", "has", "had", "do", "does", "did", "will",
            "would", "could", "should", "may", "might", "can", "this",
            "that", "these", "those", "i", "you", "he", "she", "it",
            "we", "they", "what", "which", "who", "whom", "where",
            "when", "why", "how", "for", "to", "from", "in", "on",
            "at", "by", "with", "about", "of", "and", "or", "but"
        }
        
        # Extract words
        words = re.findall(r'\b[a-zA-Z0-9]+\b', text.lower())
        
        # Filter stop words and short words
        keywords = [w for w in words if w not in stop_words and len(w) > 2]
        
        return keywords[:20]  # Limit to top 20
    
    def _format_sources(self, search_results: List[Dict[str, Any]]) -> List[SourceChunk]:
        """Format search results as SourceChunk objects"""
        sources = []
        
        for result in search_results:
            sources.append(SourceChunk(
                text=result["text"][:500],  # Truncate for display
                page=result.get("page"),
                similarity=round(result["similarity"], 3)
            ))
        
        return sources
