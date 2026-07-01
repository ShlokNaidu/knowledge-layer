import asyncio
import time
import logging
from knowledge_service.infrastructure.uow.sqlalchemy_uow import SQLAlchemyUnitOfWork
from knowledge_service.infrastructure.database.session import async_session_maker
from knowledge_service.core.retrieval.parser import QueryParser
from knowledge_service.core.retrieval.factory import RetrievalFactory
from knowledge_service.core.retrieval.dedup import Deduplicator
from knowledge_service.core.retrieval.reranker import CrossEncoderReranker
from knowledge_service.core.context_assembly.expander import RelationshipExpander
from knowledge_service.core.context_assembly.assembler import ContextAssembler
from knowledge_service.core.context_assembly.budget import ContextBudgetManager
from knowledge_service.core.context_assembly.formatter import PromptFormatter
from knowledge_service.infrastructure.embeddings.sentence_transformer_provider import SentenceTransformerEmbeddingProvider
from knowledge_service.domain.models.search import SearchRequest
from knowledge_service.core.retrieval.bm25 import BM25IndexManager

async def main():
    uow = SQLAlchemyUnitOfWork(async_session_maker)
    provider = SentenceTransformerEmbeddingProvider()
    
    # Pre-build BM25 for the test since we are outside the app lifecycle
    bm25 = BM25IndexManager()
    await bm25.build_index()
    
    parser = QueryParser()
    factory = RetrievalFactory()
    dedup = Deduplicator()
    reranker = CrossEncoderReranker()
    assembler = ContextAssembler()
    budget_manager = ContextBudgetManager(max_tokens=8000)
    formatter = PromptFormatter()
    
    queries = [
        "What is this report about?",
        "Summarize the main findings."
    ]
    
    async with uow:
        expander = RelationshipExpander(uow.relationships, uow.documents)
        for q in queries:
            print(f"\n{'='*60}")
            print(f"QUERY: {q}")
            print(f"{'='*60}")
            
            # Query Parser / Rewriter (MVP has combined)
            req = SearchRequest(query=q)
            context = parser.parse(req.model_dump())
            print(f"1. Query Rewriter & Parser:")
            print(f"   Original: {context.raw_query}")
            print(f"   Semantic: {context.semantic_query}")
            print(f"   Filters: {context.filters}")
            
            # Embed
            embed_res = await provider.embed(context.semantic_query)
            context.query_embedding = embed_res.embedding
            print(f"2. Query Embedding:")
            print(f"   Dimensions: {len(context.query_embedding)}")
            
            # Retrieve (Hybrid does dense and sparse)
            retriever = factory.get_retriever(context.strategy)
            print(f"3. Base Retrieval ({type(retriever).__name__}):")
            results = await retriever.retrieve(context)
            print(f"   Candidates returned: {len(results)}")
            for r in results[:3]:
                print(f"     - Chunk: {r.chunk_id} | Score: {r.similarity_score:.4f}")
            
            # Dedup
            results = dedup.deduplicate(results)
            
            # Rerank
            print(f"4. Cross Encoder Reranker:")
            results = reranker.rerank(context, results)
            print(f"   Reranked Candidates: {len(results)}")
            for r in results[:3]:
                print(f"     - Chunk: {r.chunk_id} | Rerank Score: {r.reranker_score:.4f}")
                
            # Expand
            print(f"5. Relationship Expansion:")
            expanded = await expander.expand(results)
            print(f"   Expanded chunks: {len(expanded)} (was {len(results)})")
            if len(expanded) == len(results):
                print("   No eligible relationships existed for expansion.")
                
            # Assemble
            print(f"6. Context Assembly:")
            assembled = assembler.assemble(expanded)
            print(f"   Assembled into groups.")
            
            # Budget
            print(f"7. Budget Manager:")
            budgeted = budget_manager.trim(assembled)
            print(f"   Final chunk count within budget: {len(budgeted)}")
            
            # Format
            print(f"8. Prompt Formatter:")
            prompt = formatter.format(budgeted)
            print(f"   --- FORMATTED PROMPT PREVIEW ---")
            print(prompt[:500] + "\n... [TRUNCATED]")

if __name__ == "__main__":
    logging.basicConfig(level=logging.ERROR)
    asyncio.run(main())
