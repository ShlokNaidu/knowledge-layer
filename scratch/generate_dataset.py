import json
from pathlib import Path
import random

INPUT_DIR = Path("task2.5_inputs")

queries = [
    # Research
    {"query": "What is the impact of AI on global employment?", "agent": "research", "keywords": ["employment", "job displacement"]},
    {"query": "How will artificial intelligence affect blue collar workers?", "agent": "research", "keywords": ["blue collar", "automation"]},
    {"query": "What are the latest AI models released in 2026?", "agent": "research", "keywords": ["2026", "GPT-5", "Claude"]},
    {"query": "Give me detailed research on autonomous vehicles.", "agent": "research", "keywords": ["autonomous", "driving"]},
    {"query": "Summarize the economic benefits of AI adoption.", "agent": "research", "keywords": ["economic", "GDP"]},
    {"query": "What is the timeline for AGI?", "agent": "research", "keywords": ["AGI", "timeline"]},
    # Code
    {"query": "Show the python implementation for vector search", "agent": "code", "keywords": ["vector search", "def"]},
    {"query": "How to implement a FastAPI endpoint for ingestion?", "agent": "code", "keywords": ["FastAPI", "router.post"]},
    {"query": "What is the code to calculate cosine similarity?", "agent": "code", "keywords": ["cosine", "np.dot"]},
    {"query": "Show me a React component for a chat interface.", "agent": "code", "keywords": ["React", "useState"]},
    {"query": "How do you connect to PostgreSQL using asyncpg?", "agent": "code", "keywords": ["asyncpg.connect"]},
    {"query": "Give me the Dockerfile configuration for pgvector.", "agent": "code", "keywords": ["Dockerfile", "pgvector"]},
    # Document Analysis
    {"query": "Summarize the uploaded financial report.", "agent": "document_analyzer", "keywords": ["financial", "Q3"]},
    {"query": "What are the key takeaways from the legal contract?", "agent": "document_analyzer", "keywords": ["liability", "clause"]},
    {"query": "Extract the names of all parties mentioned in the agreement.", "agent": "document_analyzer", "keywords": ["parties", "agreement"]},
    {"query": "What is the conclusion of the scientific paper?", "agent": "document_analyzer", "keywords": ["conclusion", "results"]},
    {"query": "Find all dates and deadlines in the project plan.", "agent": "document_analyzer", "keywords": ["deadline", "milestone"]},
    {"query": "What are the limitations listed in the methodology section?", "agent": "document_analyzer", "keywords": ["limitations", "methodology"]},
    # Visualization
    {"query": "What charts were generated for the sales data?", "agent": "visualization", "keywords": ["bar chart", "sales"]},
    {"query": "Show me the distribution of user ages.", "agent": "visualization", "keywords": ["histogram", "age"]},
    {"query": "Plot the monthly revenue over time.", "agent": "visualization", "keywords": ["line graph", "revenue"]},
    {"query": "Create a pie chart of market share.", "agent": "visualization", "keywords": ["pie chart", "market share"]},
    {"query": "Generate a scatter plot for height vs weight.", "agent": "visualization", "keywords": ["scatter plot", "correlation"]},
    {"query": "Visualize the geographic distribution of customers.", "agent": "visualization", "keywords": ["map", "geographic"]},
    # Document Generator
    {"query": "Draft a follow up email to the client.", "agent": "document_generator", "keywords": ["email", "Dear"]},
    {"query": "Create an executive summary for the board meeting.", "agent": "document_generator", "keywords": ["executive summary", "board"]},
    {"query": "Write a blog post about our new feature.", "agent": "document_generator", "keywords": ["blog", "feature"]},
    {"query": "Generate a standard NDA document.", "agent": "document_generator", "keywords": ["NDA", "confidential"]},
    {"query": "Write a press release for the product launch.", "agent": "document_generator", "keywords": ["press release", "launch"]},
    {"query": "Create an invoice template.", "agent": "document_generator", "keywords": ["invoice", "total"]}
]

def map_queries_to_files():
    dataset = []
    files = list(INPUT_DIR.rglob("*.json"))
    
    file_contents = {}
    for f in files:
        data = json.loads(f.read_text(encoding="utf-8"))
        agent = data.get("metadata", {}).get("source_agent", "")
        # The content could be in raw_text, markdown, etc. Just dump to string
        content = json.dumps(data).lower()
        file_contents[f.name] = {"agent": agent, "content": content}
        
    for q in queries:
        agent = q["agent"]
        matched_file = None
        
        # 1. Try to find a file from the same agent that contains the keywords
        for fname, info in file_contents.items():
            if info["agent"] == agent:
                if any(kw.lower() in info["content"] for kw in q["keywords"]):
                    matched_file = fname
                    break
                    
        # 2. If no keyword match, just pick a file from that agent
        if not matched_file:
            candidates = [fname for fname, info in file_contents.items() if info["agent"] == agent]
            if candidates:
                matched_file = random.choice(candidates)
            else:
                matched_file = random.choice(list(file_contents.keys()))
                
        dataset.append({
            "query": q["query"],
            "expected_agent": agent,
            "expected_file": matched_file
        })
        
    Path("scratch/retrieval_dataset.json").write_text(json.dumps(dataset, indent=2))
    print(f"Generated {len(dataset)} queries in retrieval_dataset.json")

if __name__ == "__main__":
    map_queries_to_files()
