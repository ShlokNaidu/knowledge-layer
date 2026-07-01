import asyncio
import argparse
import sys
import json
from knowledge_service.services.retrieval import RetrievalService
from knowledge_service.infrastructure.uow.sqlalchemy_uow import SQLAlchemyUnitOfWork
from knowledge_service.infrastructure.database.session import async_session_maker
from knowledge_service.domain.models.search import SearchRequest

async def do_retrieve(query: str):
    uow = SQLAlchemyUnitOfWork(async_session_maker)
    service = RetrievalService(uow=uow)
    request = SearchRequest(query=query)
    
    result = await service.retrieve(request)
    print("--- CONTEXT ---")
    print(result.assembled_prompt)
    print("\n--- METADATA ---")
    print(json.dumps(result.metadata, indent=2))

def main():
    parser = argparse.ArgumentParser(description="Knowledge CLI")
    parser.add_argument("command", choices=["retrieve"], help="Command to run")
    parser.add_argument("query", help="Query string")
    
    args = parser.parse_args()
    
    if args.command == "retrieve":
        asyncio.run(do_retrieve(args.query))

if __name__ == "__main__":
    main()
