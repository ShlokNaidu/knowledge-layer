import re
from typing import Tuple, List

class DocumentCleaner:
    """
    Cleans raw text by removing excessive whitespace, duplicate lines, and normalization.
    Documents all cleaning operations applied.
    """
    def clean(self, text: str) -> Tuple[str, List[str]]:
        operations_applied = []
        
        # 1. Unicode cleanup (remove null bytes, weird control chars)
        original_len = len(text)
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', text)
        if len(text) < original_len:
            operations_applied.append("unicode_cleanup")
            
        # 2. Multiple blank lines to double blank lines
        original_len = len(text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        if len(text) < original_len:
            operations_applied.append("multiple_blank_lines_removed")
            
        # 3. Trailing/leading whitespace per line
        original_len = len(text)
        lines = text.split('\n')
        cleaned_lines = [line.strip() for line in lines]
        text = '\n'.join(cleaned_lines)
        if len(text) < original_len:
            operations_applied.append("trailing_whitespace_removed")
            
        # 4. Duplicate line removal (if consecutive)
        deduped_lines = []
        prev_line = None
        duplicates_removed = 0
        for line in cleaned_lines:
            if line == prev_line and line.strip() != "":
                duplicates_removed += 1
                continue
            deduped_lines.append(line)
            prev_line = line
            
        if duplicates_removed > 0:
            text = '\n'.join(deduped_lines)
            operations_applied.append(f"duplicate_lines_removed_count_{duplicates_removed}")
            
        # 5. Excessive separator cleanup (e.g. ------ or =====)
        original_len = len(text)
        text = re.sub(r'[-=]{10,}', '---', text)
        if len(text) < original_len:
            operations_applied.append("excessive_separators_normalized")

        return text.strip(), operations_applied
