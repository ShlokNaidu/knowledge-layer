from enum import Enum
from typing import Optional
import httpx

class ErrorCategory(str, Enum):
    CONFIGURATION_ERROR = "Configuration Error"
    INFRASTRUCTURE_ERROR = "Infrastructure Error"
    NETWORK_ERROR = "Network Error"
    APPLICATION_BUG = "Application Bug"
    REGRESSION = "Regression"
    VERIFICATION_FAILURE = "Verification Failure"
    EXTERNAL_DEPENDENCY = "External Dependency"
    RATE_LIMIT = "Rate Limit"

def classify(exception: Exception, context: str = "") -> ErrorCategory:
    """Classify an exception and context into a standard ErrorCategory."""
    msg = str(exception).lower() + " " + context.lower()
    
    if isinstance(exception, (httpx.ReadTimeout, httpx.ConnectTimeout, httpx.TimeoutException)):
        return ErrorCategory.NETWORK_ERROR
        
    if isinstance(exception, httpx.ConnectError) or "connection refused" in msg:
        return ErrorCategory.INFRASTRUCTURE_ERROR
        
    if "429" in msg or "rate limit" in msg:
        return ErrorCategory.RATE_LIMIT
        
    if "mismatch" in msg or "expected" in msg or "assertion" in msg or "exceeded" in msg:
        # Depending on context, it could be regression or app bug. 
        if "regression" in msg:
            return ErrorCategory.REGRESSION
        return ErrorCategory.APPLICATION_BUG
        
    if "configuration error" in msg or "not found" in msg or "missing" in msg:
        if "dataset" in msg or "fixture" in msg:
            return ErrorCategory.CONFIGURATION_ERROR
            
    # Default fallback
    if "verification failure" in msg:
        return ErrorCategory.VERIFICATION_FAILURE
        
    return ErrorCategory.APPLICATION_BUG
