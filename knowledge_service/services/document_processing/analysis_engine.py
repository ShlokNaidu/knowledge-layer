import re
import time
import math
from typing import Dict, Any, Optional
from knowledge_service.domain.models.traces import AnalysisTrace
from knowledge_service.domain.models.document import KnowledgeDocument

class AnalysisEngine:
    """
    Stage 1: Computes deep statistical and structural metrics from a document
    without making any routing decisions.
    """
    
    def analyze(self, text: str, metadata: Optional[Dict[str, Any]] = None, query: Optional[str] = None) -> AnalysisTrace:
        start_time = time.perf_counter()
        
        trace = AnalysisTrace()
        trace.document_size_bytes = len(text.encode('utf-8'))
        
        if not text.strip() and not query:
            trace.metrics.latency_ms = (time.perf_counter() - start_time) * 1000
            return trace
            
        if text.strip():
            # 1. Structural percentages
            lines = text.split('\n')
            total_lines = len(lines)
            
            code_lines = 0
            in_code_block = False
            table_lines = 0
            heading_lines = 0
            
            for line in lines:
                stripped = line.strip()
                if stripped.startswith('```'):
                    in_code_block = not in_code_block
                    code_lines += 1
                    continue
                
                if in_code_block or stripped.startswith('    ') or stripped.startswith('\t'):
                    code_lines += 1
                elif ('|' in stripped and '-' in stripped and len(stripped.split('|')) > 2) or ('    ' in line and not stripped.startswith('    ')):
                    # Basic markdown table row heuristic OR space-aligned column heuristic
                    table_lines += 1
                elif stripped.startswith('#'):
                    heading_lines += 1
                    level = len(stripped) - len(stripped.lstrip('#'))
                    trace.heading_hierarchy_depth = max(trace.heading_hierarchy_depth, level)
                    
            trace.code_percentage = code_lines / total_lines if total_lines > 0 else 0
            trace.table_percentage = table_lines / total_lines if total_lines > 0 else 0
            
            # 2. Text Statistics
            paragraphs = [p for p in text.split('\n\n') if p.strip()]
            sentences = re.split(r'(?<=[.!?]) +', text)
            words = text.split()
            
            trace.average_paragraph_length = len(words) / len(paragraphs) if paragraphs else 0
            trace.average_sentence_length = len(words) / len(sentences) if sentences else 0
            
            # 3. Probabilities (Heuristic rules)
            probs = {}
            probs["code"] = min(1.0, trace.code_percentage * 1.5)
            probs["markdown"] = min(1.0, (heading_lines / total_lines) * 10) if total_lines > 0 else 0.2
            probs["prose"] = max(0.0, 1.0 - probs["code"] - trace.table_percentage - probs["markdown"])
            trace.document_structure_probabilities = probs
            
            # 4. Entropy calculation (character level approximation of information density)
            char_counts = {}
            for c in text:
                char_counts[c] = char_counts.get(c, 0) + 1
            entropy = 0.0
            for count in char_counts.values():
                p = count / len(text)
                entropy -= p * math.log2(p)
            trace.document_entropy = entropy
            
            # 5. Cohesion & Complexity
            # Long average sentences & deep hierarchy = higher complexity
            trace.estimated_structural_complexity = min(1.0, (trace.heading_hierarchy_depth / 6.0) * 0.5 + (trace.average_sentence_length / 30.0) * 0.5)
            
            # High prose = higher cohesion.
            trace.estimated_semantic_cohesion = probs["prose"]
            
            # 6. Redundancy (Simple duplicate line check)
            unique_lines = len(set([l.strip() for l in lines if l.strip()]))
            non_empty_lines = len([l for l in lines if l.strip()])
            trace.estimated_redundancy = 1.0 - (unique_lines / non_empty_lines) if non_empty_lines > 0 else 0.0
            
        # 7. Query characteristics
        if query:
            q_words = query.split()
            trace.query_characteristics = {
                "length": len(q_words),
                "is_question": "?" in query or any(w.lower() in ["what", "how", "why", "where", "who", "when"] for w in q_words),
                "has_metadata_filters": metadata is not None and len(metadata) > 0
            }
            
        trace.metrics.latency_ms = (time.perf_counter() - start_time) * 1000
        return trace
