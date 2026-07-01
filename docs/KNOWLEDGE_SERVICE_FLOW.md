# Knowledge Service Flow

This document details the architectural execution flows of the Knowledge Service.

## 1. Ingestion Flow

```mermaid
graph TD
    A[Agent Payload] --> B[Adapter Detection]
    B --> C[Specific Adapter]
    C --> D[KnowledgeDocument]
    D --> E[ChunkFactory]
    E --> F[Chunker]
    F --> G[Chunks]
    G --> H[Embedding Provider]
    H --> I[Repositories]
    I --> J[PostgreSQL]
    J --> K[pgvector]
    K --> L[Commit]
    L --> M[BM25 Refresh Trigger]
```

## 2. Retrieval Flow

```mermaid
graph TD
    A[User Query] --> B[Query Rewriter]
    B --> C[Query Parser]
    C --> D[QueryContext]
    D --> E[Dense Retriever]
    D --> F[Sparse Retriever]
    E --> G[Hybrid RRF]
    F --> G
    G --> H[Cross Encoder]
    H --> I[Relationship Expansion]
    I --> J[Context Assembly]
    J --> K[Budget Manager]
    K --> L[Prompt Formatter]
    L --> M[Orchestrator]
```

## 3. Database Model

```mermaid
erDiagram
    DOCUMENT {
        uuid id PK
        string title
        string type
        json metadata
    }
    CHUNK {
        uuid id PK
        uuid document_id FK
        string content
        int chunk_index
    }
    EMBEDDING {
        uuid chunk_id FK
        vector embedding
        string provider
    }
    KNOWLEDGE_LINK {
        uuid source_id FK
        uuid target_id FK
        string relation_type
    }

    DOCUMENT ||--o{ CHUNK : contains
    CHUNK ||--o| EMBEDDING : has
    DOCUMENT ||--o{ KNOWLEDGE_LINK : links_to
```
- **DOCUMENT**: The canonical root representation of ingested knowledge.
- **CHUNK**: Sub-sections of a document (max 512 tokens).
- **EMBEDDING**: The dense vector representation of a chunk.
- **KNOWLEDGE_LINK**: Graph edges connecting documents.

## 4. Component Responsibilities

### Adapters
- **Purpose**: Normalizes diverse payloads into `KnowledgeDocument` schemas.
- **Inputs**: Raw JSON payload.
- **Outputs**: `KnowledgeDocument`.
- **Failure Modes**: Missing required fields, unknown agent schema.

### Chunkers
- **Purpose**: Splits content into embeddable token segments.
- **Inputs**: Raw text, metadata.
- **Outputs**: List of `Chunk` entities.
- **Dependencies**: `tiktoken`.
- **Failure Modes**: Empty content, oversized segments.

### Embeddings
- **Purpose**: Converts chunk text into mathematical vectors.
- **Inputs**: List of strings.
- **Outputs**: List of dense float arrays.
- **Dependencies**: SentenceTransformers (local model inference).
- **Failure Modes**: RAM/VRAM exhaustion, input too large.

### Vector Store
- **Purpose**: Persists and queries dense vectors.
- **Inputs**: Vectors and metadata filters.
- **Outputs**: Ordered search results.
- **Dependencies**: PostgreSQL + pgvector.

### BM25
- **Purpose**: Sparse lexical search index.
- **Inputs**: Text queries.
- **Outputs**: BM25 scored results.
- **Dependencies**: Memory RAM, `rank-bm25`.

### Dense Retrieval
- **Purpose**: Fetches semantic matches from pgvector.
- **Inputs**: Query embedding + filters.
- **Outputs**: Unfused search results.

### Sparse Retrieval
- **Purpose**: Fetches keyword matches from BM25.
- **Inputs**: Parsed text query.
- **Outputs**: Unfused search results.

### Hybrid Retrieval
- **Purpose**: Merges Dense and Sparse using Reciprocal Rank Fusion (RRF).
- **Inputs**: Dense & Sparse result sets.
- **Outputs**: Fused and resorted search results.

### Cross Encoder
- **Purpose**: Accurately reranks top candidates.
- **Inputs**: Query and Top-K chunk text pairs.
- **Outputs**: Reranked results.
- **Dependencies**: `BAAI/bge-reranker-base`.

### Relationship Expansion
- **Purpose**: Traverses the Knowledge Graph up to depth=2 to pull in related context.
- **Inputs**: Top-K chunks.
- **Outputs**: Expanded chunk list.
- **Failure Modes**: Infinite cycles (prevented by strict limits).

### Context Assembly
- **Purpose**: Merges chunks into a coherent block.
- **Inputs**: Final chunk list.
- **Outputs**: Sorted context blocks.

### Prompt Formatter
- **Purpose**: Formats the final injected prompt.
- **Inputs**: Context blocks.
- **Outputs**: Markdown string injected into LLM context window.
