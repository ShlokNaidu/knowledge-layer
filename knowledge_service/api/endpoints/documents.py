from fastapi import APIRouter, Depends, HTTPException
from typing import List, Dict, Any
from uuid import UUID
from knowledge_service.infrastructure.uow.sqlalchemy_uow import SQLAlchemyUnitOfWork
from knowledge_service.infrastructure.database.session import async_session_maker
from knowledge_service.infrastructure.database.models.document import DBDocument
from sqlalchemy.future import select

router = APIRouter()

def get_uow() -> SQLAlchemyUnitOfWork:
    return SQLAlchemyUnitOfWork(async_session_maker)

@router.get("/documents")
async def list_documents(uow: SQLAlchemyUnitOfWork = Depends(get_uow)):
    async with uow:
        stmt = select(DBDocument).limit(100)
        result = await uow.session.execute(stmt)
        docs = result.scalars().all()
        return [
            {
                "id": str(d.id),
                "source_agent": d.source_agent,
                "metadata": d.metadata_
            }
            for d in docs
        ]

@router.get("/documents/{doc_id}")
async def get_document(doc_id: UUID, uow: SQLAlchemyUnitOfWork = Depends(get_uow)):
    async with uow:
        stmt = select(DBDocument).where(DBDocument.id == doc_id)
        result = await uow.session.execute(stmt)
        doc = result.scalars().first()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
            
        return {
            "id": str(doc.id),
            "source_agent": doc.source_agent,
            "metadata": doc.metadata_
        }

@router.delete("/documents/{doc_id}")
async def delete_document(doc_id: UUID, uow: SQLAlchemyUnitOfWork = Depends(get_uow)):
    async with uow:
        stmt = select(DBDocument).where(DBDocument.id == doc_id)
        result = await uow.session.execute(stmt)
        doc = result.scalars().first()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
            
        await uow.session.delete(doc)
        await uow.session.commit()
        return {"status": "success", "message": f"Document {doc_id} deleted."}
