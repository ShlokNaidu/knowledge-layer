from typing import List, Dict, Any
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, update
from knowledge_service.domain.interfaces.vector_store import VectorStoreInterface, ScoredChunk
from knowledge_service.domain.models.chunk import Chunk
from knowledge_service.infrastructure.database.models.chunk import DBChunk, DBEmbedding
from knowledge_service.infrastructure.database.models.document import DBDocument

class PgVectorStore(VectorStoreInterface):
    def __init__(self, session_factory):
        self.session_factory = session_factory

    async def insert_vector(self, chunk_id: UUID, embedding: List[float], metadata: Dict[str, Any]) -> None:
        async with self.session_factory() as session:
            db_embedding = DBEmbedding(
                chunk_id=chunk_id,
                embedding=embedding,
                provider=metadata.get("provider", "unknown"),
                model_name=metadata.get("model_name", "unknown"),
                model_version=metadata.get("model_version", "unknown"),
                embedding_dimensions=len(embedding)
            )
            session.add(db_embedding)
            await session.commit()

    async def insert_vectors(self, vectors: List[Dict[str, Any]]) -> None:
        async with self.session_factory() as session:
            db_embeddings = [
                DBEmbedding(
                    chunk_id=v["chunk_id"],
                    embedding=v["embedding"],
                    provider=v["metadata"].get("provider", "unknown"),
                    model_name=v["metadata"].get("model_name", "unknown"),
                    model_version=v["metadata"].get("model_version", "unknown"),
                    embedding_dimensions=len(v["embedding"])
                ) for v in vectors
            ]
            session.add_all(db_embeddings)
            await session.commit()

    async def delete_vector(self, chunk_id: UUID) -> None:
        async with self.session_factory() as session:
            await session.execute(delete(DBEmbedding).where(DBEmbedding.chunk_id == chunk_id))
            await session.commit()

    async def delete_vectors(self, chunk_ids: List[UUID]) -> None:
        async with self.session_factory() as session:
            await session.execute(delete(DBEmbedding).where(DBEmbedding.chunk_id.in_(chunk_ids)))
            await session.commit()

    async def similarity_search(self, query_vector: List[float], top_k: int, filters: Dict[str, Any] = None) -> List[ScoredChunk]:
        async with self.session_factory() as session:
            stmt = (
                select(DBChunk, DBEmbedding.embedding.cosine_distance(query_vector).label("distance"))
                .join(DBEmbedding, DBChunk.id == DBEmbedding.chunk_id)
                .join(DBDocument, DBChunk.document_id == DBDocument.id)
            )
            
            if filters:
                if filters.get("user_id"):
                    stmt = stmt.where(DBDocument.metadata_["user_id"].astext == str(filters["user_id"]))
                if filters.get("source_agent"):
                    stmt = stmt.where(DBDocument.source_agent_id == filters["source_agent"])
                # Could add other specific filters here
                
            stmt = stmt.order_by("distance").limit(top_k)
            result = await session.execute(stmt)
            scored_chunks = []
            for db_chunk, distance in result.all():
                # map DBChunk to Chunk
                data = {attr_name: getattr(db_chunk, attr_name) for attr_name in ["id", "document_id", "chunk_text", "chunk_index", "section_title", "created_at"]}
                data["metadata"] = getattr(db_chunk, "metadata_", {})
                chunk = Chunk(**data)
                # Cosine distance to similarity score
                similarity = 1.0 - float(distance)
                scored_chunks.append(ScoredChunk(chunk=chunk, score=similarity))
            return scored_chunks

    async def batch_similarity_search(self, query_vectors: List[List[float]], top_k: int) -> List[List[ScoredChunk]]:
        # In a real app this would execute in parallel or use a specialized query.
        results = []
        for qv in query_vectors:
            results.append(await self.similarity_search(qv, top_k))
        return results

    async def update_embedding(self, chunk_id: UUID, embedding: List[float]) -> None:
        async with self.session_factory() as session:
            await session.execute(
                update(DBEmbedding)
                .where(DBEmbedding.chunk_id == chunk_id)
                .values(embedding=embedding)
            )
            await session.commit()

    async def reindex_document(self, document_id: UUID, new_vectors: List[Dict[str, Any]]) -> None:
        async with self.session_factory() as session:
            # Delete old vectors
            subq = select(DBChunk.id).where(DBChunk.document_id == document_id)
            await session.execute(delete(DBEmbedding).where(DBEmbedding.chunk_id.in_(subq)))
            
            # Insert new ones
            db_embeddings = [
                DBEmbedding(
                    chunk_id=v["chunk_id"],
                    embedding=v["embedding"],
                    provider=v["metadata"].get("provider", "unknown"),
                    model_name=v["metadata"].get("model_name", "unknown"),
                    model_version=v["metadata"].get("model_version", "unknown"),
                    embedding_dimensions=len(v["embedding"])
                ) for v in new_vectors
            ]
            session.add_all(db_embeddings)
            await session.commit()
