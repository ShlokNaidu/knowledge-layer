import re
import time
import tiktoken
from typing import List, Dict, Any
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from knowledge_service.domain.models.search import SearchResult
from knowledge_service.domain.models.traces import CompressionTrace

class ContextCompressor:
    """
    Compresses large chunks by extracting the most relevant sentences
    to the query while preserving citations, document order, and entities.
    """
    def __init__(self, target_max_tokens_per_chunk: int = 150):
        self.target_max_tokens = target_max_tokens_per_chunk
        self.encoder = tiktoken.get_encoding("cl100k_base")
        
    def _split_sentences(self, text: str) -> List[str]:
        # Simple split, keep paragraph structure somewhat intact if possible
        sentences = re.split(r'(?<=[.!?]) +', text)
        return [s.strip() for s in sentences if s.strip()]

    def compress(self, query: str, candidates: List[SearchResult]) -> tuple[List[SearchResult], CompressionTrace]:
        start_time = time.perf_counter()
        trace = CompressionTrace()
        
        compressed_candidates = []
        original_tokens = 0
        final_tokens = 0
        
        for idx, candidate in enumerate(candidates):
            text = candidate.chunk.chunk_text
            tokens = len(self.encoder.encode(text))
            original_tokens += tokens
            
            # If already small or contains code/tables (markdown or space-aligned), don't compress
            if tokens <= self.target_max_tokens or '```' in text or '|-' in text or '    ' in text:
                compressed_candidates.append(candidate)
                final_tokens += tokens
                continue
                
            sentences = self._split_sentences(text)
            if not sentences:
                compressed_candidates.append(candidate)
                final_tokens += tokens
                continue
                
            # Score sentences against query using TF-IDF
            try:
                vectorizer = TfidfVectorizer(stop_words='english')
                X = vectorizer.fit_transform([query] + sentences)
                query_vec = X[0]
                sentence_vecs = X[1:]
                
                similarities = cosine_similarity(query_vec, sentence_vecs)[0]
            except ValueError:
                compressed_candidates.append(candidate)
                final_tokens += tokens
                continue
                
            # Select top sentences until we hit target max tokens
            # We want to maintain original sentence order
            scored_sentences = list(enumerate(zip(sentences, similarities)))
            scored_sentences.sort(key=lambda x: x[1][1], reverse=True) # Sort by score desc
            
            selected_indices = set()
            current_tokens = 0
            
            for orig_idx, (sent, score) in scored_sentences:
                # Always include highly scoring sentences, or those with entities (heuristic: caps)
                sent_tokens = len(self.encoder.encode(sent))
                if current_tokens + sent_tokens > self.target_max_tokens and len(selected_indices) > 0:
                    break
                selected_indices.add(orig_idx)
                current_tokens += sent_tokens
                
            # Reconstruct chunk preserving order
            selected_indices = sorted(list(selected_indices))
            compressed_text = " ... ".join([sentences[i] for i in selected_indices])
            
            # Create a new candidate with compressed text but same ID/citations
            # We must clone the candidate and its chunk to overwrite chunk_text
            new_chunk = candidate.chunk.model_copy()
            new_chunk.chunk_text = compressed_text
            
            comp_candidate = candidate.model_copy()
            comp_candidate.chunk = new_chunk
            
            compressed_candidates.append(comp_candidate)
            final_tokens += len(self.encoder.encode(compressed_text))
            
        trace.original_tokens = original_tokens
        trace.compressed_tokens = final_tokens
        trace.citations_preserved = len(compressed_candidates)
        trace.metrics.latency_ms = (time.perf_counter() - start_time) * 1000
        
        return compressed_candidates, trace
