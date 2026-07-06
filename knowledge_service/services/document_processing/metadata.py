import re
from typing import Dict, Any

class MetadataExtractor:
    """
    Extracts heuristic metadata from text:
    word count, character count, dates, emails, URLs, keywords.
    """
    def extract(self, text: str) -> Dict[str, Any]:
        metadata = {}
        
        # Word and char count
        words = text.split()
        metadata["word_count"] = len(words)
        metadata["character_count"] = len(text)
        
        # Paragraph and heading count
        paragraphs = [p for p in text.split('\n\n') if p.strip()]
        metadata["paragraph_count"] = len(paragraphs)
        metadata["heading_count"] = len(re.findall(r'^#{1,6}\s', text, flags=re.MULTILINE))
        
        # Reading time (approx 200 words per minute)
        metadata["estimated_reading_time_minutes"] = max(1, len(words) // 200)
        
        # Emails
        emails = list(set(re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', text)))
        if emails:
            metadata["emails"] = emails[:10]  # Cap to prevent bloat
            
        # URLs
        urls = list(set(re.findall(r'https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+', text)))
        if urls:
            metadata["urls"] = urls[:10]
            
        # Estimated Language
        # Naive implementation for English
        if len(words) > 0:
            english_common_words = {"the", "be", "to", "of", "and", "a", "in", "that", "have", "i"}
            text_words_lower = set(w.lower() for w in words[:100])
            if len(english_common_words.intersection(text_words_lower)) > 2:
                metadata["estimated_language"] = "en"
            else:
                metadata["estimated_language"] = "unknown"
        else:
            metadata["estimated_language"] = "unknown"

        return metadata
