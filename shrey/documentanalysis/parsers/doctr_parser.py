import os
import time
import warnings
warnings.filterwarnings("ignore")

import sys

# Temporarily sanitize sys.path to prevent 'src/validators' from shadowing the pip 'validators' package.
# When api.py runs from inside src/, sys.path contains '' and '.' which resolve to src/ — these must
# also be removed, not just paths literally ending in 'src'.
_old_path = list(sys.path)
_old_modules = {}
# Remove any cached local 'validators' module so doctr can import the pip one
for mod_name in list(sys.modules.keys()):
    if mod_name == 'validators' or mod_name.startswith('validators.'):
        _old_modules[mod_name] = sys.modules.pop(mod_name)

sys.path = [p for p in sys.path if not (
    p == '' or p == '.' or
    p.endswith('src') or p.endswith('src/') or p.endswith('src\\')
)]
try:
    from doctr.io import DocumentFile
    from doctr.models import ocr_predictor
except ImportError as e:
    raise ImportError(
        f"DocTR is required for OCR but failed to import: {e}. "
        f"Install with: pip install python-doctr[torch]"
    ) from e
finally:
    sys.path = _old_path
    # Remove pip 'validators' entries that doctr may have cached in sys.modules,
    # so that subsequent 'from validators.math_validator import ...' finds the LOCAL validators/ dir.
    for mod_name in list(sys.modules.keys()):
        if mod_name == 'validators' or mod_name.startswith('validators.'):
            sys.modules.pop(mod_name, None)
    # Restore any local validators entries that were cached before doctr import
    sys.modules.update(_old_modules)

from schemas.ocr_contract import OCRResult, OCRException

class DoctrParser:
    def __init__(self):
        self.predictor = None

    def parse(self, file_path: str, preprocess: bool = True) -> OCRResult:
        if not os.path.exists(file_path):
            raise OCRException(f"Image not found at path: {file_path}", provider="doctr")

        if self.predictor is None:
            self.predictor = ocr_predictor(det_arch='db_mobilenet_v3_large', reco_arch='crnn_vgg16_bn', pretrained=True)

        try:
            doc = None
            temp_path = None
            if preprocess:
                try:
                    import cv2
                    import numpy as np
                    
                    image = cv2.imread(file_path)
                    if image is not None:
                        # Grayscale
                        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
                        # Upscaling for small text
                        gray = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
                        # Contrast enhancement
                        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
                        gray = clahe.apply(gray)
                        # Adaptive thresholding
                        gray = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
                        
                        # Deskew correction
                        coords = np.column_stack(np.where(gray > 0))
                        angle = cv2.minAreaRect(coords)[-1]
                        if angle < -45:
                            angle = -(90 + angle)
                        else:
                            angle = -angle
                            
                        # Only deskew if angle is significant
                        if abs(angle) > 0.5 and abs(angle) < 45:
                            (h, w) = gray.shape[:2]
                            center = (w // 2, h // 2)
                            M = cv2.getRotationMatrix2D(center, angle, 1.0)
                            gray = cv2.warpAffine(gray, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
                            
                        temp_path = file_path + "_preprocessed.png"
                        cv2.imwrite(temp_path, gray)
                        doc = DocumentFile.from_images(temp_path)
                except Exception as e:
                    # Fallback if cv2 fails or isn't installed
                    pass
            
            if doc is None:
                doc = DocumentFile.from_images(file_path)
                
            result = self.predictor(doc)
            
            extracted_text = ""
            total_confidence = 0.0
            word_count = 0
            
            for page in result.pages:
                for block in page.blocks:
                    for line in block.lines:
                        for word in line.words:
                            extracted_text += word.value + " "
                            total_confidence += word.confidence
                            word_count += 1
                        extracted_text += "\n"
                    extracted_text += "\n"

            import re
            
            def normalize_text(t: str) -> str:
                # Remove excessive whitespace
                t = re.sub(r'[ \t]+', ' ', t)
                # Remove repeated punctuation
                t = re.sub(r'\.{2,}', '.', t)
                # Repair broken line wrapping (lines not ending in punctuation)
                t = re.sub(r'([^\.\!\?\n\r\>\-\:] *)\n *([^\n\r])', r'\1 \2', t)
                return t.strip()

            text = normalize_text(extracted_text)
            
            if temp_path and os.path.exists(temp_path):
                os.remove(temp_path)
            
            if not text:
                raise OCRException("OCR returned empty text", provider="doctr")
                
            avg_confidence = (total_confidence / word_count) if word_count > 0 else 0.0

            return OCRResult(
                text=text,
                confidence=avg_confidence,
                provider="doctr",
                page_count=len(result.pages),
                raw_result=result
            )

        except OCRException:
            raise
        except Exception as e:
            raise OCRException(f"Failed to process image: {str(e)}", provider="doctr")
