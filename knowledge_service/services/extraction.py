import pdfplumber
import io

class DocumentExtractor:
    """
    Extracts text from raw bytes based on content type.
    Includes advanced extraction for PDF tables.
    """
    @staticmethod
    def extract(content_bytes: bytes, content_type: str) -> str:
        if content_type == "application/pdf":
            return DocumentExtractor._extract_pdf(content_bytes)
        else:
            # Fallback to plain text decoding
            try:
                return content_bytes.decode("utf-8")
            except UnicodeDecodeError:
                return content_bytes.decode("latin-1", errors="replace")
                
    @staticmethod
    def _extract_pdf(content_bytes: bytes) -> str:
        pages_text = []
        with pdfplumber.open(io.BytesIO(content_bytes)) as pdf:
            for i, page in enumerate(pdf.pages):
                # Extract text using pdfplumber's layout-preserving extraction
                text = page.extract_text(layout=True)
                
                # Also try to extract tables specifically to preserve their structure
                tables = page.extract_tables()
                table_text = ""
                if tables:
                    for table in tables:
                        # Format as basic markdown/csv style
                        for row in table:
                            # Filter out None values
                            clean_row = [str(cell).replace("\n", " ").strip() if cell else "" for cell in row]
                            table_text += " | ".join(clean_row) + "\n"
                        table_text += "\n"
                
                # Combine standard text and explicit tables (if table extraction got something standard text missed)
                # Note: extract_text usually gets the text, but tables layout is better.
                # We append tables at the end of the page or replace if extract_text is poor.
                page_content = f"--- Page {i+1} ---\n"
                if text:
                    page_content += text + "\n\n"
                if table_text:
                    page_content += "--- TABLES ---\n" + table_text + "\n"
                    
                pages_text.append(page_content)
                
        return "\n\n".join(pages_text)
