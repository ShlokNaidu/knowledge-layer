from knowledge_service.core.chunking.strategies.recursive import RecursiveTokenChunker
from knowledge_service.core.chunking.strategies.markdown import MarkdownChunker
from knowledge_service.core.chunking.strategies.code import CodeChunker
from knowledge_service.core.chunking.strategies.table import TableChunker
from knowledge_service.domain.models.enums import ChunkingStrategy
from knowledge_service.core.chunking.base import BaseChunker

class ChunkFactory:
    """
    Routes document chunking requests to the appropriate strategy.
    """
    def __init__(self):
        self.strategies = {
            ChunkingStrategy.RECURSIVE: RecursiveTokenChunker(),
            ChunkingStrategy.MARKDOWN: MarkdownChunker(),
            ChunkingStrategy.CODE: CodeChunker(),
            ChunkingStrategy.TABLE: TableChunker(),
        }
        
    def get_chunker(self, strategy: ChunkingStrategy) -> BaseChunker:
        # Default to recursive if strategy is unknown
        return self.strategies.get(strategy, self.strategies[ChunkingStrategy.RECURSIVE])
