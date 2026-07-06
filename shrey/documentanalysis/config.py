"""
Inscriptor V2 — Configuration Module

Centralized settings for the Document Intelligence Platform.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env file (API keys, config overrides)
load_dotenv()

# ─── LLM Provider (Groq / LiteLLM Proxy) ──────────────────
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
GROQ_BASE_URL = os.environ.get("GROQ_BASE_URL", None) # e.g., http://localhost:4000/v1
GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
GROQ_FAST_MODEL = os.environ.get("GROQ_FAST_MODEL", "openai/gpt-oss-120b")
ROUTER_MODEL_SMALL = os.environ.get("ROUTER_MODEL_SMALL", "openai/gpt-oss-120b")
ROUTER_MODEL_LARGE = os.environ.get("ROUTER_MODEL_LARGE", "groq/compound")

# ─── Model Hardware Limits (from Groq Console) ──────────────────
GROQ_MODEL_LIMITS = {
    "groq/compound": {"tpm": 70000, "tpd": 0},
    "groq/compound-mini": {"tpm": 70000, "tpd": 0},
    "openai/gpt-oss-120b": {"tpm": 8000, "tpd": 200000},
    "llama-3.3-70b-versatile": {"tpm": 12000, "tpd": 100000},
    "llama-3.1-8b-instant": {"tpm": 6000, "tpd": 500000},
    "meta-llama/llama-4-scout-17b-16e-instruct": {"tpm": 30000, "tpd": 500000},
    "meta-llama/llama-prompt-guard-2-22m": {"tpm": 15000, "tpd": 500000},
    "meta-llama/llama-prompt-guard-2-86m": {"tpm": 15000, "tpd": 500000},
    "canopylabs/orpheus-v1-english": {"tpm": 1200, "tpd": 3600},
    "canopylabs/orpheus-arabic-saudi": {"tpm": 1200, "tpd": 3600},
    "allam-2-7b": {"tpm": 6000, "tpd": 500000}
}

# ─── Cloudinary ─────────────────────────────────────────
CLOUDINARY_URL = os.environ.get("CLOUDINARY_URL", "")

if not GROQ_MODEL:
    raise ValueError("Configuration Error: GROQ_MODEL cannot be empty")
if not GROQ_FAST_MODEL:
    raise ValueError("Configuration Error: GROQ_FAST_MODEL cannot be empty")

# ─── RAG Settings ───────────────────────────────────────────────
USE_MOCK_RAG = os.environ.get("USE_MOCK_RAG", "True").lower() in ("true", "1", "yes")


# ─── File Handling ──────────────────────────────────────────────
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)
MAX_FILE_SIZE_MB = 20
SUPPORTED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".tiff", ".bmp", ".md", ".txt"}

# ─── API Settings ───────────────────────────────────────────────
API_HOST = "0.0.0.0"
API_PORT = 8000
API_TITLE = "Inscriptor V2 — Document Intelligence Platform"
API_VERSION = "2.0.0"

# ─── Supported Document Types ──────────────────────────────────
DOCUMENT_TYPES = [
    "invoice",
    "purchase_order",
    "contract",
    "resume",
    "policy",
    "technical_doc",
    "meeting_notes",
    "knowledge_doc",
    "unknown",
]