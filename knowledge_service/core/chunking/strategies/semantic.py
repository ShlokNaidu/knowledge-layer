import re
import numpy as np
from typing import List, Dict, Any
from uuid import UUID
from knowledge_service.core.chunking.base import BaseChunker

# We'll use a fast local embedding method for semantic drift detection
# SentenceTransformers is the default provider, but we don't want to async await inside here if possible.
# We will do a heuristic approach first: sentence boundaries + TF-IDF cosine similarity for speed,
# since this is executed synchronously during pipeline.
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import tiktoken

class SemanticChunker(BaseChunker):
    """
    Chunks text by analyzing semantic drift between sentences.
    Preserves boundaries, respects topic changes, and bounds token counts.
    """
    def __init__(self, min_tokens: int = 100, max_tokens: int = 1000, drift_threshold: float = 0.5):
        self.min_tokens = min_tokens
        self.max_tokens = max_tokens
        self.drift_threshold = drift_threshold
        self.encoder = tiktoken.get_encoding("cl100k_base")
        
    def _get_sentences(self, text: str) -> List[str]:
        # Simple sentence splitter preserving paragraphs
        sentences = re.split(r'(?<=[.!?]) +', text)
        return [s.strip() for s in sentences if s.strip()]

    def chunk(self, text: str, document_id: UUID, metadata: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        metadata = metadata or {}
        sentences = self._get_sentences(text)
        
        if not sentences:
            return []
            
        if len(sentences) == 1:
            return [{"document_id": document_id, "chunk_text": text, "metadata": metadata.copy()}]
            
        # Fast semantic embedding of sentences using TF-IDF
        vectorizer = TfidfVectorizer(stop_words='english')
        try:
            X = vectorizer.fit_transform(sentences)
        except ValueError:
            # If vocabulary is empty (e.g. only stop words)
            return [{"document_id": document_id, "chunk_text": text, "metadata": metadata.copy()}]
            
        # Compute adjacent cosine similarities
        similarities = []
        for i in range(len(sentences) - 1):
            sim = cosine_similarity(X[i], X[i+1])[0][0]
            similarities.append(sim)
            
        chunks = []
        current_chunk_sentences = [sentences[0]]
        current_tokens = len(self.encoder.encode(sentences[0]))
        
        for i in range(1, len(sentences)):
            sentence = sentences[i]
            tokens = len(self.encoder.encode(sentence))
            
            # Semantic drift detected (similarity below threshold)
            is_drift = similarities[i-1] < self.drift_threshold
            
            # Conditions to split
            hit_max = current_tokens + tokens > self.max_tokens
            can_split = current_tokens >= self.min_tokens
            
            if hit_max or (is_drift and can_split):
                chunks.append(" ".join(current_chunk_sentences))
                current_chunk_sentences = [sentence]
                current_tokens = tokens
            else:
                current_chunk_sentences.append(sentence)
                current_tokens += tokens
                
        if current_chunk_sentences:
            chunks.append(" ".join(current_chunk_sentences))
            
        results = []
        for i, ctext in enumerate(chunks):
            results.append({
                "document_id": document_id,
                "chunk_text": ctext,
                "metadata": metadata.copy()
            })
            
        return results
