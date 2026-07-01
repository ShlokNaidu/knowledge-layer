from typing import List, Dict, Any
import ast
import re
from uuid import UUID
import tiktoken
from knowledge_service.core.chunking.base import BaseChunker

class CodeChunker(BaseChunker):
    """
    Language-aware chunking.
    Uses AST for Python. Fallback to regex for JS/TS/Java.
    """
    def __init__(self, chunk_size: int = 800):
        self.chunk_size = chunk_size
        self.encoder = tiktoken.get_encoding("cl100k_base")

    def _chunk_python_ast(self, text: str, document_id: UUID, metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        lines = text.splitlines(keepends=True)
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return self._chunk_regex_fallback(text, document_id, metadata)
            
        chunks = []
        global_idx = 0
        
        # Collect top-level imports and module docstring
        module_preamble = []
        for node in tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                start = node.lineno - 1
                end = getattr(node, "end_lineno", node.lineno)
                module_preamble.append("".join(lines[start:end]))
            elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                start = node.lineno - 1
                end = getattr(node, "end_lineno", node.lineno)
                module_preamble.append("".join(lines[start:end]))
                
        preamble_str = "".join(module_preamble)
        
        # Now chunk classes and functions
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                # extract full text of this node including decorators
                # ast decorators don't always cleanly give line numbers extending backwards in older Pythons,
                # but in Python 3.8+ node.lineno usually starts at the decorator.
                start = node.lineno - 1
                end = getattr(node, "end_lineno", node.lineno)
                
                node_text = "".join(lines[start:end])
                
                # Prepend preamble for context if it's the first major chunk
                chunk_text = preamble_str + "\n" + node_text if global_idx == 0 and preamble_str else node_text
                
                chunks.append({
                    "document_id": document_id,
                    "chunk_text": chunk_text.strip(),
                    "chunk_index": global_idx,
                    "metadata": {**metadata, "node_type": type(node).__name__, "node_name": node.name}
                })
                global_idx += 1
                
        # If no classes or functions found, just return the whole text as one chunk
        if not chunks:
            chunks.append({
                "document_id": document_id,
                "chunk_text": text.strip(),
                "chunk_index": 0,
                "metadata": metadata.copy()
            })
            
        return chunks

    def _chunk_regex_fallback(self, text: str, document_id: UUID, metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        # Intelligent regex fallback for JS/Java
        # Split on class or function/method definitions roughly
        pattern = r'\n(?=(?:public |private |protected |static |async )*(?:class|function|interface) )'
        raw_sections = re.split(pattern, text)
        
        results = []
        for i, section in enumerate(raw_sections):
            if section.strip():
                results.append({
                    "document_id": document_id,
                    "chunk_text": section.strip(),
                    "chunk_index": i,
                    "metadata": metadata.copy()
                })
        return results

    def chunk(self, text: str, document_id: UUID, metadata: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        metadata = metadata or {}
        language = metadata.get("language", "unknown").lower()
        
        if language == "python" or text.lstrip().startswith("import ") or text.lstrip().startswith("def ") or text.lstrip().startswith("class "):
            return self._chunk_python_ast(text, document_id, metadata)
        else:
            return self._chunk_regex_fallback(text, document_id, metadata)
