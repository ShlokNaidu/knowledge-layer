import json
from typing import Optional

class ParsedDocument:
    def __init__(self, title: str, text: str, metadata: dict, file_type: str):
        self.title = title
        self.text = text
        self.metadata = metadata
        self.file_type = file_type

class DocumentParser:
    """
    Parses raw bytes into a Normalized ParsedDocument.
    Supports txt, md, json.
    """
    def parse(self, raw_bytes: bytes, content_type: str) -> ParsedDocument:
        title = "Untitled Document"
        metadata = {}
        
        try:
            text = raw_bytes.decode("utf-8")
        except UnicodeDecodeError:
            text = raw_bytes.decode("utf-8", errors="replace")

        if content_type == "application/json" or text.strip().startswith("{"):
            try:
                data = json.loads(text)
                if isinstance(data, dict):
                    title = data.get("title", title)
                    text = data.get("content", data.get("text", text))
                    metadata = {k: v for k, v in data.items() if k not in ["content", "text"]}
                file_type = "json"
            except json.JSONDecodeError:
                file_type = "txt"
        elif content_type == "text/markdown" or text.strip().startswith("#"):
            file_type = "md"
            # Very basic title extraction from markdown
            lines = text.split('\n')
            for line in lines:
                if line.startswith("# "):
                    title = line.replace("# ", "").strip()
                    break
        else:
            file_type = "txt"
            
        return ParsedDocument(title=title, text=text, metadata=metadata, file_type=file_type)
