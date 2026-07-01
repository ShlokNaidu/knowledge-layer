import json
import uuid
import os

agents = ["RESEARCH", "CODE", "DOCUMENT_ANALYSIS", "DOCUMENT_GENERATOR", "VISUALIZATION"]
queries_per_agent = 15

dataset = []
for agent in agents:
    for i in range(queries_per_agent):
        dataset.append({
            "query": f"Evaluation query {i} for {agent}",
            "expected_chunk_ids": [str(uuid.uuid4())],
            "expected_document_ids": [str(uuid.uuid4())],
            "metadata_filters": {"source_agent": agent} if i % 2 == 0 else {}
        })

file_path = os.path.join(os.path.dirname(__file__), "retrieval_dataset.json")
with open(file_path, "w") as f:
    json.dump(dataset, f, indent=2)

print(f"Generated {len(dataset)} queries at {file_path}")
