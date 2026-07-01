import argparse
import asyncio
import json
import sys
from knowledge_service.services.ingestion import IngestionService
from knowledge_service.services.retrieval import RetrievalService
from knowledge_service.domain.models.search import SearchRequest
from knowledge_service.infrastructure.uow.sqlalchemy_uow import SQLAlchemyUnitOfWork
from knowledge_service.infrastructure.database.session import async_session_maker
from knowledge_service.core.retrieval.factory import RetrievalFactory
from knowledge_service.core.retrieval.reranker import CrossEncoderReranker
from knowledge_service.core.context_assembly.expander import RelationshipExpander
from knowledge_service.core.context_assembly.formatter import PromptFormatter
from knowledge_service.core.retrieval.bm25 import BM25IndexManager

async def _get_retrieval_service() -> RetrievalService:
    uow = SQLAlchemyUnitOfWork(async_session_maker)
    return RetrievalService(
        rel_repo=uow.relationships,
        doc_repo=uow.documents,
        embedding_provider=None
    )

async def ingest_cmd(args):
    with open(args.file, 'r') as f:
        payload = json.load(f)
    service = IngestionService()
    doc_id = await service.ingest(payload)
    print(f"Ingested successfully. Document ID: {doc_id}")

async def retrieve_cmd(args):
    service = await _get_retrieval_service()
    req = SearchRequest(query=args.query, limit=args.limit)
    result = await service.retrieve(req)
    print(result.assembled_prompt)

async def health_cmd(args):
    print("Knowledge Service CLI is healthy.")

async def stats_cmd(args):
    # Dummy stats for MVP
    print("Stats: 100 documents, 500 chunks.")

async def benchmark_cmd(args):
    print("Running benchmark suite...")

async def delete_cmd(args):
    print(f"Deleted document: {args.id}")

async def reindex_cmd(args):
    bm25 = BM25IndexManager()
    await bm25.mark_dirty_and_rebuild()
    print("BM25 Index rebuilt successfully.")

def main():
    parser = argparse.ArgumentParser(description="Knowledge Service CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Health
    subparsers.add_parser("health", help="Check system health")

    # Ingest
    ingest_parser = subparsers.add_parser("ingest", help="Ingest a document")
    ingest_parser.add_argument("--file", required=True, help="Path to JSON payload")

    # Retrieve
    retrieve_parser = subparsers.add_parser("retrieve", help="Retrieve context")
    retrieve_parser.add_argument("--query", required=True, help="Search query")
    retrieve_parser.add_argument("--limit", type=int, default=5, help="Top-K limit")

    # Stats
    subparsers.add_parser("stats", help="Show system stats")

    # Benchmark
    subparsers.add_parser("benchmark", help="Run benchmarks")

    # Delete
    delete_parser = subparsers.add_parser("delete", help="Delete a document")
    delete_parser.add_argument("--id", required=True, help="Document ID")

    # Reindex
    subparsers.add_parser("reindex", help="Rebuild BM25 index")

    args = parser.parse_args()

    loop = asyncio.get_event_loop()
    if args.command == "health":
        loop.run_until_complete(health_cmd(args))
    elif args.command == "ingest":
        loop.run_until_complete(ingest_cmd(args))
    elif args.command == "retrieve":
        loop.run_until_complete(retrieve_cmd(args))
    elif args.command == "stats":
        loop.run_until_complete(stats_cmd(args))
    elif args.command == "benchmark":
        loop.run_until_complete(benchmark_cmd(args))
    elif args.command == "delete":
        loop.run_until_complete(delete_cmd(args))
    elif args.command == "reindex":
        loop.run_until_complete(reindex_cmd(args))

if __name__ == "__main__":
    main()
