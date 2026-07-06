from typing import Dict, Any, Tuple
from .parser import DocumentParser, ParsedDocument
from .cleaner import DocumentCleaner
from .metadata import MetadataExtractor
from .summarizer import HierarchicalSummarizer

class NormalizedDocument:
    def __init__(self, title: str, text: str, metadata: Dict[str, Any], file_type: str, cleaning_ops: list):
        self.title = title
        self.text = text
        self.metadata = metadata
        self.file_type = file_type
        self.cleaning_ops = cleaning_ops

class DocumentProcessor:
    """
    Orchestrates the entire Document Processing pipeline:
    Parser -> Cleaner -> Metadata Extractor -> Summarizer
    """
    def __init__(self):
        self.parser = DocumentParser()
        self.cleaner = DocumentCleaner()
        self.metadata_extractor = MetadataExtractor()
        self.summarizer = HierarchicalSummarizer()
        
    def process(self, raw_bytes: bytes, content_type: str) -> NormalizedDocument:
        # 1. Parse
        parsed_doc: ParsedDocument = self.parser.parse(raw_bytes, content_type)
        
        # 2. Clean
        cleaned_text, ops = self.cleaner.clean(parsed_doc.text)
        
        # 3. Metadata Extraction
        extracted_meta = self.metadata_extractor.extract(cleaned_text)
        
        # 4. Summarization
        summary = self.summarizer.summarize(cleaned_text)
        
        # Combine metadata
        import hashlib
        doc_hash = hashlib.sha256(cleaned_text.encode('utf-8')).hexdigest()
        
        final_meta = parsed_doc.metadata.copy()
        final_meta.update(extracted_meta)
        final_meta["extracted_summary"] = summary
        final_meta["cleaning_operations"] = ops
        final_meta["document_hash"] = doc_hash
        
        return NormalizedDocument(
            title=parsed_doc.title,
            text=cleaned_text,
            metadata=final_meta,
            file_type=parsed_doc.file_type,
            cleaning_ops=ops
        )
