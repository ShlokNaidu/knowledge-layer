# Revised Knowledge Service MVP Implementation Plan

This document represents the complete, architecture-grade redesign of the Knowledge Service MVP implementation plan. It addresses architectural issues in the preliminary design and introduces sophisticated layering, dependency injection, advanced data modeling, and decoupling mechanisms to ensure the service is highly modular, SOLID, testable, and future-proof.

## 1. Revised Implementation Phases

The phase ordering has been restructured to prioritize foundation, data persistence, and core capabilities before adding the orchestrating pipelines and external interfaces.

### Phase 1: Core Foundation & Telemetry
**Justification**: Telemetry, configuration, and dependency injection are cross-cutting concerns that must be present before any business logic is written.
- Dependency Injection Container (`dependencies.py`)
- Configuration Strategy (App, DB, Embedding, Chunking, Retrieval, API Configs)
- Telemetry (Logging, Metrics, Tracing)
- Domain, API, and Database Model hierarchies
- Alembic database migrations and core schema

### Phase 2: Persistence, Vector Store, & Embeddings
**Justification**: Abstracting the storage and embedding logic correctly is required before pipelines can ingest data.
- BaseRepository, DocumentRepository, ChunkRepository, EmbeddingRepository, RelationshipRepository
- Vector Store Layer (pgvector abstraction)
- Embedding Layer (OpenAI implementation, BaseProvider abstraction)

### Phase 3: Adapters, Chunking, & Ingestion Services
**Justification**: With persistence ready, we can process documents into chunks and embeddings.
- Adapter Architecture (extract, normalize, preferred configurations)
- Chunking Architecture (ChunkFactory, ChunkConfig, ChunkContext, Chunker Implementations)
- IngestionService, DocumentService
- Background Tasks for async ingestion

### Phase 4: Retrieval, Context Assembly, & Knowledge Graph
**Justification**: Retrieval relies on ingested chunks. Adding context assembly ensures the orchestrator gets prompt-ready output.
- Retrieval Architecture (Strategies, Factory, Query, Metadata filters)
- Reranking Strategies
- Knowledge Relationships (`knowledge_links`)
- Prompt Assembly Layer (PromptBuilder, ContextAssembler, ContextBudgetManager)
- RetrievalService

### Phase 5: API, CLI, & Advanced Testing
**Justification**: Interfaces and system-level validation wrap up the MVP.
- FastAPI endpoints (including debug/benchmark endpoints)
- Comprehensive CLI implementation
- Integration, benchmark, and evaluation test suites

---

## 2. Revised Folder Structure

```text
knowledge_service/
├── alembic/                    # Database migrations
├── config/                     # Configuration schemas by domain
│   ├── app.py
│   ├── database.py
│   ├── embedding.py
│   └── retrieval.py
├── container/                  # Dependency Injection setup
│   └── dependencies.py
├── domain/                     # Pure business logic and interfaces
│   ├── models/                 # Domain models (Document, Chunk, Relationship)
│   ├── interfaces/             # Abstract Base Classes (Repositories, Providers)
│   ├── exceptions.py           # Domain-specific errors
│   └── identity.py             # Identity model hierarchy (user_id, chat_id, etc.)
├── infrastructure/             # External adapters (DB, APIs)
│   ├── database/               # SQLAlchemy models and connection
│   │   ├── session.py
│   │   └── models/             # ORM models (distinct from Domain models)
│   ├── repositories/           # Implementations of domain repository interfaces
│   ├── vector_store/           # pgvector (and future Qdrant/Pinecone) implementations
│   ├── embeddings/             # OpenAI (and future BGE/Voyage) implementations
│   └── telemetry/              # Logging, Tracing, Metrics setup
├── services/                   # Application Service Layer (orchestration logic)
│   ├── ingestion.py            # Orchestrates ingestion pipeline
│   ├── retrieval.py            # Orchestrates retrieval and assembly
│   ├── document.py             # Document management
│   └── health.py               # System health checks
├── core/                       # Core domain engines
│   ├── adapters/               # Agent-specific document converters
│   ├── chunking/               # ChunkFactory, Strategies (Recursive, Markdown, etc.)
│   ├── retrieval/              # Retrieval Strategies (Dense, Sparse, Hybrid), Query parsing
│   ├── reranking/              # CrossEncoder, deduplication
│   └── context_assembly/       # PromptBuilder, ContextBudgetManager
├── tasks/                      # Background task definitions (e.g., Celery/arq/asyncio)
│   ├── ingest.py
│   ├── reindex.py
│   └── cleanup.py
├── api/                        # FastAPI presentation layer
│   ├── router.py
│   ├── dependencies.py         # API-specific DI (e.g., extracting from container)
│   ├── schemas/                # Pydantic API Models (Requests/Responses)
│   └── endpoints/              # Route handlers
├── cli/                        # Typer CLI application
│   ├── commands/               # Modular CLI commands
│   └── main.py
└── tests/                      # Testing strategy implementation
    ├── unit/                   # Pure business logic tests
    ├── integration/            # DB and API tests
    ├── fixtures/               # Test data and DB state
    ├── sample_documents/       # Real-world data for testing
    └── benchmarks/             # Latency and evaluation tests
```

---

## 3. Revised Architecture

### Separation of Concerns
1. **API Layer**: Strictly handles HTTP/CLI parsing, validation (via API Models), and response formatting.
2. **Service Layer**: The brain of the application. It orchestrates domain engines (Chunkers, Retrievers) and Infrastructure (Repositories). It implements transaction boundaries.
3. **Core Layer**: Pure domain logic. Stateless engines for Chunking, Assembling, Reranking.
4. **Infrastructure Layer**: Concrete implementations of Domain Interfaces (DB, OpenAI).
5. **Data Layer**: Distinct models. `API Models` (Pydantic) -> `Domain Models` (Dataclasses/Pydantic) -> `Database Models` (SQLAlchemy).

### Component Diagram

```mermaid
graph TD
    Client[Master Orchestrator / CLI] --> API[API Layer]
    API --> Services[Service Layer]
    Services --> Context[Context Assembly]
    Services --> DI[DI Container]
    
    Services --> CoreChunk[Chunking Factory]
    Services --> CoreRet[Retrieval Factory]
    Services --> CoreAdapt[Adapters]
    
    Services --> InfraRepo[Repositories]
    Services --> InfraVec[Vector Store]
    Services --> InfraEmb[Embedding Provider]
    
    InfraRepo --> DB[(PostgreSQL)]
    InfraVec --> DB
    
    Tasks[Background Tasks] --> Services
    DI -.-> InfraRepo
    DI -.-> InfraVec
    DI -.-> InfraEmb
```

---

## 4. Revised Database Schema

Separating vectors, raw documents, and relationships into distinct tables.

```mermaid
erDiagram
    DOCUMENT {
        uuid id PK
        uuid source_agent_id
        string document_type
        jsonb raw_content
        jsonb normalized_content
        string markdown_content
        jsonb metadata
        timestamp created_at
        timestamp updated_at
        int version
    }
    
    CHUNK {
        uuid id PK
        uuid document_id FK
        string chunk_text
        int chunk_index
        string section_title
        jsonb metadata
        timestamp created_at
    }
    
    EMBEDDING {
        uuid id PK
        uuid chunk_id FK
        vector embedding
        string provider
        string model_name
    }
    
    KNOWLEDGE_LINK {
        uuid id PK
        uuid source_id FK
        uuid target_id FK
        string relationship_type
        float confidence_score
        timestamp created_at
    }
    
    DOCUMENT ||--o{ CHUNK : contains
    CHUNK ||--o{ EMBEDDING : has
    DOCUMENT ||--o{ KNOWLEDGE_LINK : linked_to
    CHUNK ||--o{ KNOWLEDGE_LINK : linked_to
```
- **Knowledge Links**: Supports graph-like queries natively (generated_from, visualizes, references).

---

## 5. Revised Interfaces

### 5.1 Repository Layer
```python
class BaseRepository(Generic[ModelType]):
    async def get(self, id: UUID) -> ModelType: ...
    async def create(self, obj: ModelType) -> ModelType: ...

class DocumentRepository(BaseRepository[Document]): ...
class ChunkRepository(BaseRepository[Chunk]): ...
class EmbeddingRepository(BaseRepository[Embedding]): ...
```

### 5.2 Adapter Architecture
```python
class BaseAdapter(ABC):
    @abstractmethod
    def extract_documents(self, raw_payload: dict) -> List[Document]: ...
    
    @abstractmethod
    def extract_metadata(self, raw_payload: dict) -> dict: ...
    
    def preferred_chunker(self) -> ChunkConfig: ...
    def preferred_retrieval(self) -> RetrievalConfig: ...
    def normalize(self, raw_payload: dict) -> dict: ...
```

### 5.3 Chunking Architecture
```python
class ChunkContext(BaseModel):
    document_id: UUID
    agent: str
    metadata: dict

class ChunkFactory:
    def get_chunker(self, config: ChunkConfig) -> BaseChunker: ...
```

### 5.4 Retrieval Architecture
```python
class BaseRetrievalStrategy(ABC):
    @abstractmethod
    async def retrieve(self, query: Query, filter: MetadataFilter) -> List[ScoredChunk]: ...

class RetrievalFactory:
    def get_strategy(self, strategy_name: str) -> BaseRetrievalStrategy: ...
```

---

## 6. Revised Dependency Graph

```mermaid
graph TD
    KnowledgeService --> DocumentRepository
    KnowledgeService --> ChunkRepository
    
    IngestionService --> DocumentRepository
    IngestionService --> BaseAdapter
    IngestionService --> ChunkFactory
    IngestionService --> EmbeddingProvider
    IngestionService --> BackgroundTasks
    
    RetrievalService --> RetrievalFactory
    RetrievalService --> ContextAssembler
    RetrievalService --> Reranker
    
    ContextAssembler --> PromptBuilder
    ContextAssembler --> ContextBudgetManager
```

---

## 7. Revised API Design

### Endpoints
- **POST /ingest**: Sync/Async ingestion of agent payloads.
- **POST /retrieve**: Returns assembled context (not just raw chunks).
- **GET /documents/{id}**: Retrieve document and its relationships.
- **POST /documents/{id}/reindex**: Trigger re-chunking/re-embedding.
- **DELETE /documents/{id}**: Cascade delete chunks, embeddings, relationships.
- **GET /health**: System health and dependency health.
- **POST /debug/retrieval**: Detailed explanation of retrieval (scores, strategies, time taken).
- **POST /debug/chunking**: Dry-run chunking to inspect output without saving.
- **GET /benchmark/latency**: Retrieve latency stats.

---

## 8. Revised Testing Strategy

1. **Unit Tests**: Test Adapters, Chunkers, PromptBuilders, and Domain Models completely decoupled from the database and external APIs using mocks and fixed fixtures.
2. **Integration Tests**: Test Repositories against a local test PostgreSQL+pgvector instance. Test API endpoints using HTTPX.
3. **Fixtures & Sample Documents**: Maintain a `tests/sample_documents/` folder with real examples of Agent Outputs (Research, Code, Data) to validate adapters.
4. **Benchmark Tests**: Assert that `POST /retrieve` resolves within X milliseconds.
5. **Retrieval Evaluation**: Define standard queries and expected chunks. Assert that BM25, Dense, and Hybrid retrieve the expected chunks in the top K.

---

## 9. Context Assembly Layer

A robust Context Assembly Layer is essential for the orchestrator to immediately use the retrieved knowledge without formatting it manually.
- **ContextBudgetManager**: Ensures the final retrieved context fits within the target LLM token window (e.g., truncating lower-scored chunks).
- **PromptBuilder**: Formats the chunks into Markdown XML-like tags (e.g., `<context><document>...</document></context>`).

---

## 10. Background Tasks & Telemetry

- **Tasks**: Long-running ingestion will be pushed to a task queue (e.g., `asyncio` background tasks or a lightweight task runner). Ingestion API returns `202 Accepted` with a `task_id`.
- **Telemetry**: 
  - Standardized structlog logging with `execution_id` and `request_id` bound to the context.
  - OpenTelemetry tracing for the lifecycle: `API -> Service -> DB -> Embedding Provider`.

---

## 11. Sequence Diagrams

### Document Ingestion Sequence

```mermaid
sequenceDiagram
    participant API
    participant IngestService
    participant Adapter
    participant ChunkFactory
    participant EmbedProvider
    participant DB
    participant Tasks

    API->>IngestService: ingest(payload)
    IngestService->>Adapter: extract_documents()
    Adapter-->>IngestService: Documents
    IngestService->>DB: save(Documents)
    IngestService->>Tasks: trigger_background_indexing(doc_ids)
    Tasks->>IngestService: process_index_task()
    IngestService->>ChunkFactory: generate_chunks()
    ChunkFactory-->>IngestService: Chunks
    IngestService->>DB: save(Chunks)
    IngestService->>EmbedProvider: generate_embeddings(Chunks)
    EmbedProvider-->>IngestService: Vectors
    IngestService->>DB: save(Embeddings)
```

### Chat Retrieval Sequence

```mermaid
sequenceDiagram
    participant API
    participant RetService
    participant EmbedProvider
    participant RetFactory
    participant Reranker
    participant Assembler
    
    API->>RetService: retrieve(query, filters)
    RetService->>EmbedProvider: embed(query)
    EmbedProvider-->>RetService: Query Vector
    RetService->>RetFactory: get_strategy(Hybrid)
    RetFactory-->>RetService: Scored Chunks
    RetService->>Reranker: cross_encode(Query, Chunks)
    Reranker-->>RetService: Top N Chunks
    RetService->>Assembler: assemble(Top N, BudgetLimit)
    Assembler-->>RetService: Formatted Prompt Context
    RetService-->>API: Response Payload
```

---

## 12. Extensibility and Future-proofing

- **Multiple Vector Stores**: The `dependencies.py` injects `VectorStoreInterface`. Switching from `pgvector` to `Qdrant` only requires writing a new class implementing the interface and updating the configuration.
- **Knowledge Graph**: The `knowledge_links` table and `RelationshipRepository` immediately allow traversing graph connections between concepts.
- **Semantic Chunking**: A new `SemanticChunker` class can be added to `core/chunking/` and registered in `ChunkFactory` without modifying pipeline logic.
- **HyDE / Multi-Query**: Implemented as decorators or wrappers in the `core/retrieval/strategies/` directory, orchestrating multiple sub-queries before combining results.

## User Review Required
> [!IMPORTANT]
> The architectural plan has been completely overhauled to meet Enterprise-grade Staff Engineer standards. Please review the layered design, interface abstractions, and new components (like PromptAssembly and KnowledgeLinks). If this design is approved, I will generate the project structure and scaffolding.


1st revision for phase 2
# Revised Knowledge Service MVP Implementation Plan

This document represents the complete, architecture-grade redesign of the Knowledge Service MVP implementation plan. It addresses architectural issues in the preliminary design and introduces sophisticated layering, dependency injection, advanced data modeling, and decoupling mechanisms to ensure the service is highly modular, SOLID, testable, and future-proof.

## 1. Revised Implementation Phases

The phase ordering has been restructured to prioritize foundation, data persistence, and core capabilities before adding the orchestrating pipelines and external interfaces.

### Phase 1: Core Foundation & Telemetry
**Justification**: Telemetry, configuration, and dependency injection are cross-cutting concerns that must be present before any business logic is written.
- Dependency Injection Container (`dependencies.py`)
- Configuration Strategy (App, DB, Embedding, Chunking, Retrieval, API Configs)
- Telemetry (Logging, Metrics, Tracing)
- Domain, API, and Database Model hierarchies
- Alembic database migrations and core schema

### Phase 2: Persistence, Vector Store, & Embeddings (Architecturally Enhanced)
**Justification**: Abstracting the storage and embedding logic correctly is required before pipelines can ingest data.
- **Repository Layer**: Advanced async repositories with domain methods (`get_by_document()`, `bulk_insert()`, `delete_document_cascade()`).
- **Transaction Management**: Unit of Work pattern to handle atomic operations across multiple repositories without leaking transaction management to the service layer.
- **Vector Store**: Advanced abstraction supporting `insert_vectors()`, `batch_similarity_search()`, and `reindex_document()`, designed to easily swap pgvector with Qdrant, Milvus, or Pinecone.
- **Embedding Provider**: Robust OpenAI implementation with `embed_many()`, exponential backoff retries, timeouts, rate limiting, and batching.
- **Dependency Injection**: Register all repositories, vector store, embedding provider, and Unit of Work in the DI container. No manual instantiation.
- **Database Performance**: Explicit indexing for `document_id`, `chunk_id`, `knowledge_id`, `user_id`, `chat_id`, `execution_id`, and vector indexing (e.g., HNSW or IVFFlat).
- **Error Handling**: Mapping infrastructure errors (SQLAlchemy/OpenAI) to Domain Exceptions.
- **Extensive Testing & Benchmarking**: Comprehensive testing and a benchmarking suite to validate latency before advancing to Phase 3.

### Phase 3: Adapters, Chunking, & Ingestion Services
**Justification**: With persistence ready, we can process documents into chunks and embeddings.
- Adapter Architecture (extract, normalize, preferred configurations)
- Chunking Architecture (ChunkFactory, ChunkConfig, ChunkContext, Chunker Implementations)
- IngestionService, DocumentService
- Background Tasks for async ingestion

### Phase 4: Retrieval, Context Assembly, & Knowledge Graph
**Justification**: Retrieval relies on ingested chunks. Adding context assembly ensures the orchestrator gets prompt-ready output.
- Retrieval Architecture (Strategies, Factory, Query, Metadata filters)
- Reranking Strategies
- Knowledge Relationships (`knowledge_links`)
- Prompt Assembly Layer (PromptBuilder, ContextAssembler, ContextBudgetManager)
- RetrievalService

### Phase 5: API, CLI, & Advanced Testing
**Justification**: Interfaces and system-level validation wrap up the MVP.
- FastAPI endpoints (including debug/benchmark endpoints)
- Comprehensive CLI implementation
- Integration, benchmark, and evaluation test suites

---

## 2. Revised Folder Structure

```text
knowledge_service/
├── alembic/                    # Database migrations
├── config/                     # Configuration schemas by domain
├── container/                  # Dependency Injection setup
├── domain/                     # Pure business logic and interfaces
│   ├── models/                 # Domain models (Document, Chunk, Relationship)
│   ├── interfaces/             # Abstract Base Classes (Repositories, UoW, Providers)
│   ├── exceptions.py           # Domain-specific errors
│   └── identity.py             # Identity model hierarchy
├── infrastructure/             # External adapters (DB, APIs)
│   ├── database/               # SQLAlchemy models and connection
│   ├── repositories/           # Implementations of domain repository interfaces
│   ├── uow/                    # Unit of Work implementations
│   ├── vector_store/           # pgvector abstractions
│   ├── embeddings/             # Robust OpenAI implementations (retries, rate limits)
│   └── telemetry/              # Logging, Tracing, Metrics setup
├── services/                   # Application Service Layer
├── core/                       # Core domain engines
├── tasks/                      # Background task definitions
├── api/                        # FastAPI presentation layer
├── cli/                        # Typer CLI application
└── tests/                      # Testing strategy implementation
    ├── unit/
    ├── integration/
    ├── benchmarks/             # Latency, throughput, and db size benchmarks
    └── fixtures/
```

---

## 3. Revised Database Schema & Performance

Separating vectors, raw documents, and relationships into distinct tables. Schema now includes embedding versioning and performance indexes.

```mermaid
erDiagram
    DOCUMENT {
        uuid id PK
        uuid source_agent_id
        string document_type
        jsonb raw_content
        jsonb normalized_content
        string markdown_content
        jsonb metadata
        timestamp created_at
        timestamp updated_at
        int version
    }
    
    CHUNK {
        uuid id PK
        uuid document_id FK
        string chunk_text
        int chunk_index
        string section_title
        jsonb metadata
        timestamp created_at
    }
    
    EMBEDDING {
        uuid id PK
        uuid chunk_id FK
        vector embedding
        string provider
        string model_name
        string model_version
        int embedding_dimensions
        timestamp embedding_created_at
    }
    
    KNOWLEDGE_LINK {
        uuid id PK
        uuid source_id FK
        uuid target_id FK
        string relationship_type
        float confidence_score
        timestamp created_at
    }
```
**Performance Indexing**:
- B-Tree indexes on: `document_id`, `chunk_id`, `source_id`, `target_id`.
- Support for Identity fields (e.g. `user_id`, `chat_id`) inside the `metadata` JSONB column with GIN indexing.
- Vector indexes (HNSW or IVFFlat) applied to the `embedding` column for rapid similarity search.
- Correctly configured cascade deletes (e.g., deleting a Document automatically drops its Chunks and Embeddings).

---

## 4. Revised Interfaces (Phase 2 Focus)

### 4.1 Unit of Work & Repositories
```python
class UnitOfWork(ABC):
    documents: DocumentRepository
    chunks: ChunkRepository
    relationships: KnowledgeRelationshipRepository
    
    async def __aenter__(self) -> 'UnitOfWork': ...
    async def __aexit__(self, exc_type, exc_val, exc_tb): ...
    async def commit(self): ...
    async def rollback(self): ...

class BaseRepository(Generic[ModelType], ABC):
    async def get(self, id: UUID) -> ModelType: ...
    async def bulk_insert(self, objs: List[ModelType]) -> None: ...
    async def bulk_update(self, objs: List[ModelType]) -> None: ...
    async def bulk_delete(self, ids: List[UUID]) -> None: ...

class DocumentRepository(BaseRepository[Document]):
    async def delete_document_cascade(self, document_id: UUID) -> None: ...
```

### 4.2 Advanced Vector Store
```python
class VectorStoreInterface(ABC):
    async def insert_vector(self, chunk_id: UUID, embedding: List[float], metadata: dict) -> None: ...
    async def insert_vectors(self, vectors: List[Dict[str, Any]]) -> None: ...
    async def delete_vector(self, chunk_id: UUID) -> None: ...
    async def delete_vectors(self, chunk_ids: List[UUID]) -> None: ...
    async def similarity_search(self, query_vector: List[float], top_k: int) -> List[ScoredChunk]: ...
    async def batch_similarity_search(self, query_vectors: List[List[float]], top_k: int) -> List[List[ScoredChunk]]: ...
    async def update_embedding(self, chunk_id: UUID, embedding: List[float]) -> None: ...
    async def reindex_document(self, document_id: UUID, new_vectors: List[Dict[str, Any]]) -> None: ...
```

### 4.3 Robust Embedding Provider
```python
class BaseEmbeddingProvider(ABC):
    async def embed(self, text: str) -> EmbeddingResult: ...
    async def embed_many(self, texts: List[str]) -> List[EmbeddingResult]: ...
    # Implementations must handle rate limiting, exponential backoff, and token counting natively.
```

---

## 5. Extensive Testing & Benchmarking Strategy

### Testing (Phase 2)
1. **Repository & UoW**: CRUD tests, transaction rollback validation, bulk insert/delete tests, cascade deletion tests.
2. **Vector Store**: Insert, delete, and similarity search tests running against a real PostgreSQL + pgvector test database (no mocks).
3. **Embeddings**: Tests for `embed_many`, ensuring exponential backoff logic works under simulated timeouts and rate limit (429) errors.

### Benchmarking Suite (Phase 2 Gate)
Do not proceed to Phase 3 without passing the following benchmarks:
- **Latency**: Measure `embedding latency`, `vector insertion latency`, and `similarity search latency`.
- **Throughput**: Evaluate `bulk insertion performance` across thousands of chunks.
- **Storage**: Analyze `database size` bloat when vector indexes are created.
- **Retrieval**: Calculate `average retrieval time` with various index configurations.

## User Review Required
> [!IMPORTANT]
> The implementation plan for Phase 2 has been heavily revised to mandate a Staff-level data access architecture: Unit of Work for transactions, robust vector store methods, resilient embedding providers, explicit embedding versioning, and rigorous testing/benchmarking requirements. If you approve these changes, I will update our task list and begin implementing Phase 2 immediately.



Recommendation for Future Refactoring: Transition LocalModelManager to a Registry Pattern using register(name, loader) and get(name) to arbitrarily support OCR models, custom embedding variants, or vision models without requiring manual class property additions for every new ML capability.