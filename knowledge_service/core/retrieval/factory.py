from knowledge_service.domain.interfaces.retrieval import BaseRetriever
from knowledge_service.domain.models.enums import RetrievalStrategy
from .dense import DenseRetriever
from .sparse import SparseRetriever
from .hybrid import HybridRetriever

class RetrievalFactory:
    def __init__(self):
        # In a real app, these are injected
        self.dense = DenseRetriever()
        self.sparse = SparseRetriever()
        self.hybrid = HybridRetriever(self.dense, self.sparse)
        
    def get_retriever(self, strategy: RetrievalStrategy) -> BaseRetriever:
        if strategy == RetrievalStrategy.DENSE:
            return self.dense
        elif strategy == RetrievalStrategy.SPARSE:
            return self.sparse
        elif strategy == RetrievalStrategy.HYBRID:
            return self.hybrid
        return self.hybrid # default
