import os
import json
import logging
from knowledge_service.services.document_processing.processor import DocumentProcessor
from knowledge_service.services.planner.router import PlannerRouter
from knowledge_service.services.llm.prompt_builder import PromptBuilder
from knowledge_service.domain.models.enums import RetrievalStrategy

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("Verification")

def run_verification():
    # 1. Document Processor
    processor = DocumentProcessor()
    raw_payload = b"This is a test document. It has several words. \n\nWe need to test the cleaner.\n\n\nContact us at test@example.com."
    doc = processor.process(raw_payload, "text/plain")
    logger.info(f"DocumentProcessor Result: word_count={doc.metadata.get('word_count')} emails={doc.metadata.get('emails')}")
    assert doc.metadata.get('word_count') > 0
    assert "test@example.com" in doc.metadata.get('emails', [])

    # 2. Planner
    planner = PlannerRouter()
    
    q1 = "Can you summarize the document?"
    p1 = planner.plan(q1)
    logger.info(f"Planner Result (Summary): Intent={p1.intent} Strategy={p1.retrieval_strategy} Template={p1.prompt_template}")
    assert p1.intent == "SUMMARY"
    
    q2 = "Compare the two approaches"
    p2 = planner.plan(q2)
    logger.info(f"Planner Result (Compare): Intent={p2.intent} Strategy={p2.retrieval_strategy} Template={p2.prompt_template}")
    assert p2.intent == "COMPARE"
    
    q3 = "What is the capital of France?"
    p3 = planner.plan(q3)
    logger.info(f"Planner Result (General): Intent={p3.intent} Strategy={p3.retrieval_strategy} Template={p3.prompt_template}")
    
    # 3. Prompt Builder
    builder = PromptBuilder()
    sys_prompt = builder.build_system_prompt("qa.md", "Contextual info")
    user_prompt = builder.build_user_prompt("Hello", [{"role": "user", "content": "Hi"}])
    logger.info("Prompt Builder executed successfully.")
    assert "Contextual info" in sys_prompt
    assert "Hi" in user_prompt

    print("ALL VERIFICATIONS PASSED")

if __name__ == "__main__":
    run_verification()
