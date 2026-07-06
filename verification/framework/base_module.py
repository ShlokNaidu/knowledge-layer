from abc import ABC, abstractmethod
from typing import Dict, Any

class VerificationModule(ABC):
    """
    Interface for all verification modules.
    """
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Name of the verification subsystem."""
        pass
        
    @property
    @abstractmethod
    def description(self) -> str:
        """Description of what this module verifies."""
        pass
        
    @abstractmethod
    async def execute(self, config: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """
        Execute the verification logic.
        Should return a dictionary containing:
        - status: str ("PASS", "PARTIAL", "FAIL")
        - metrics: Dict (any metrics gathered)
        - logs: List[str] (trace logs)
        - errors: List[str] (any error strings)
        - artifacts: Dict (any paths to artifacts generated)
        """
        pass
