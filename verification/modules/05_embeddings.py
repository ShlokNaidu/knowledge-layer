from typing import Dict, Any
from verification.framework.base_module import VerificationModule
from verification.framework.timing import timing_framework
from verification.framework.error_classifier import classify
from knowledge_service.infrastructure.database.session import async_session_maker
from knowledge_service.infrastructure.database.models.chunk import DBChunk, DBEmbedding
from sqlalchemy.future import select

class EmbeddingsModule(VerificationModule):
    @property
    def name(self) -> str:
        return "05_Embeddings"
        
    @property
    def description(self) -> str:
        return "Checks vector integrity, orphan embeddings, and missing embeddings."
        
    async def execute(self, config: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        metrics = {}
        logs = []
        errors = []
        status = "PASS"
        
        
        evidence = {
            "key_observations": [],
            "artifact_paths": []
        }
        error_class = None
        with timing_framework.measure(self.name, "vector_integrity"):
            try:
                async with async_session_maker() as session:
                    chunks = (await session.execute(select(DBChunk.id))).scalars().all()
                    embeddings = (await session.execute(select(DBEmbedding.chunk_id))).scalars().all()
                    
                    chunk_set = set(chunks)
                    embed_set = set(embeddings)
                    
                    orphans = embed_set - chunk_set
                    missing = chunk_set - embed_set
                    
                    metrics["total_embeddings"] = len(embed_set)
                    metrics["orphan_embeddings"] = len(orphans)
                    metrics["missing_embeddings"] = len(missing)
                    
                    if orphans:
                        errors.append(f"Found {len(orphans)} orphan embeddings!")
                        status = "FAIL"
                    if missing:
                        errors.append(f"Found {len(missing)} chunks missing embeddings!")
                        status = "FAIL"
                        
                    logs.append(f"Embeddings intact. Missing: {len(missing)}, Orphans: {len(orphans)}")
            except Exception as e:
                errors.append(f"Failed to verify embeddings via DB: {repr(e)}")
                # We do not fail hard if DB is not accessible in black-box mode
                # But runner.py passes mode in kwargs. If mode == 'black-box', we could skip.
                # Assuming white-box is default for full cert.
                status = "FAIL"
                
        return {
            "status": status,
            "metrics": metrics,
            "logs": logs,
            "errors": errors,
            "artifacts": {},
            "evidence": evidence,
            "error_classification": error_class
        }
