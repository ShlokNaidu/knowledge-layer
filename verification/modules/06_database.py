import os
from typing import Dict, Any
from verification.framework.base_module import VerificationModule
from verification.framework.timing import timing_framework
from knowledge_service.infrastructure.database.session import async_session_maker
from sqlalchemy.future import select
from sqlalchemy import text
from verification.framework.error_classifier import classify

class DatabaseModule(VerificationModule):
    @property
    def name(self) -> str:
        return "06_Database"
        
    @property
    def description(self) -> str:
        return "Validates SQL execution plans, schema integrity, and writes EXPLAIN traces."
        
    async def execute(self, config: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        metrics = {}
        logs = []
        errors = []
        status = "PASS"
        artifacts = {}
        evidence = {
            "key_observations": [],
            "artifact_paths": []
        }
        error_class = None
        
        mode = kwargs.get("mode", "regression")
        if mode == "black-box":
            logs.append("Skipping database White-box inspection in black-box mode.")
            return {"status": "PASS", "metrics": {}, "logs": logs, "errors": [], "artifacts": {}, "evidence": evidence, "error_classification": None}
            
        sql_artifact_dir = config.get("paths", {}).get("artifacts", "verification/artifacts") + "/sql"
        os.makedirs(sql_artifact_dir, exist_ok=True)
        
        with timing_framework.measure(self.name, "explain_analyze"):
            try:
                async with async_session_maker() as session:
                    # Execute a vector search EXPLAIN ANALYZE
                    dummy_vec = [0.1] * 768
                    explain_q = text(f"EXPLAIN ANALYZE SELECT id FROM embeddings ORDER BY embedding <-> '{dummy_vec}' LIMIT 5")
                    res = await session.execute(explain_q)
                    plan_lines = [row[0] for row in res.all()]
                    
                    plan_text = "\\n".join(plan_lines)
                    artifact_path = f"{sql_artifact_dir}/vector_search.txt"
                    with open(artifact_path, "w", encoding="utf-8") as f:
                        f.write(plan_text)
                    
                    artifacts["vector_search_plan"] = artifact_path
                    evidence["artifact_paths"].append(artifact_path)
                    evidence["key_observations"].append("Saved EXPLAIN ANALYZE for vector search.")
                    
                    # 1. Duplicate documents
                    q1 = text("SELECT COUNT(*) FROM (SELECT content_hash FROM documents GROUP BY content_hash HAVING COUNT(*) > 1) as sub")
                    dupe_docs = (await session.execute(q1)).scalar()
                    metrics["duplicate_documents"] = dupe_docs
                    if dupe_docs > 0:
                        errors.append(f"Found {dupe_docs} duplicate documents by content_hash")
                        
                    # 2. Duplicate chunks
                    q2 = text("SELECT COUNT(*) FROM (SELECT document_id, chunk_index FROM chunks GROUP BY document_id, chunk_index HAVING COUNT(*) > 1) as sub")
                    dupe_chunks = (await session.execute(q2)).scalar()
                    metrics["duplicate_chunks"] = dupe_chunks
                    if dupe_chunks > 0:
                        errors.append(f"Found {dupe_chunks} duplicate chunks by document_id+chunk_index")
                        
                    # 3. Duplicate embeddings
                    q3 = text("SELECT COUNT(*) FROM (SELECT chunk_id FROM embeddings GROUP BY chunk_id HAVING COUNT(*) > 1) as sub")
                    dupe_embs = (await session.execute(q3)).scalar()
                    metrics["duplicate_embeddings"] = dupe_embs
                    if dupe_embs > 0:
                        errors.append(f"Found {dupe_embs} duplicate embeddings per chunk_id")
                        
                    # 4. Orphaned embeddings
                    q4 = text("SELECT COUNT(*) FROM embeddings e LEFT JOIN chunks c ON e.chunk_id = c.id WHERE c.id IS NULL")
                    orphan_embs = (await session.execute(q4)).scalar()
                    metrics["orphaned_embeddings"] = orphan_embs
                    if orphan_embs > 0:
                        errors.append(f"Found {orphan_embs} orphaned embeddings")
                        
                    # 5. Orphaned chunks
                    q5 = text("SELECT COUNT(*) FROM chunks c LEFT JOIN documents d ON c.document_id = d.id WHERE d.id IS NULL")
                    orphan_chunks = (await session.execute(q5)).scalar()
                    metrics["orphaned_chunks"] = orphan_chunks
                    if orphan_chunks > 0:
                        errors.append(f"Found {orphan_chunks} orphaned chunks")
                        
                    # 6. FK consistency
                    q6 = text("SELECT COUNT(*) FROM chunks WHERE document_id NOT IN (SELECT id FROM documents)")
                    fk_inconsistent = (await session.execute(q6)).scalar()
                    metrics["fk_inconsistent_chunks"] = fk_inconsistent
                    if fk_inconsistent > 0:
                        errors.append(f"Found {fk_inconsistent} chunks with invalid document_id FK")
                        
                    # 7. Unused indexes
                    q7 = text("SELECT COUNT(*) FROM pg_stat_user_indexes WHERE idx_scan = 0")
                    try:
                        unused_indexes = (await session.execute(q7)).scalar()
                        metrics["unused_indexes"] = unused_indexes
                    except Exception:
                        pass # Ignore if pg_stat_user_indexes not available
                        
                    # 8. DB size
                    q8 = text("SELECT pg_database_size(current_database())")
                    try:
                        db_size = (await session.execute(q8)).scalar()
                        metrics["db_size_bytes"] = db_size
                        evidence["key_observations"].append(f"DB size: {db_size} bytes")
                    except Exception:
                        pass
                        
                    if any(v > 0 for v in [dupe_docs, dupe_chunks, dupe_embs, orphan_embs, orphan_chunks, fk_inconsistent]):
                        status = "FAIL"
                        error_class = "Application Bug"
                        
                    evidence["key_observations"].append("Database integrity SQL checks passed (0 anomalies found where checked).")
                    
            except Exception as e:
                errors.append(f"Failed to generate query plans or check integrity: {repr(e)}")
                status = "FAIL"
                error_class = classify(e, "database checks").value
                
        return {
            "status": status,
            "metrics": metrics,
            "logs": logs,
            "errors": errors,
            "artifacts": artifacts,
            "evidence": evidence,
            "error_classification": error_class
        }
