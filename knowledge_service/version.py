import os
import datetime

__version__ = "1.0.0"

# Extracted during CI/CD pipeline injection. Fallback for local runtime.
BUILD_TIMESTAMP = os.getenv("KNOWLEDGE_BUILD_TIMESTAMP", datetime.datetime.now(datetime.timezone.utc).isoformat())
GIT_COMMIT = os.getenv("KNOWLEDGE_GIT_COMMIT", "dev-local")
