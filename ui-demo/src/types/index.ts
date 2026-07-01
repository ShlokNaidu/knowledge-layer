export interface HealthStatus {
  status: string;
  postgresql: string;
  pgvector: string;
  bm25_loaded: boolean;
  version: string;
  git_commit: string;
  embedding_model_loaded: boolean;
  embedding_device: string;
  reranker_model_loaded: boolean;
  reranker_device: string;
}

export interface Stats {
  total_documents: number;
  total_chunks: number;
  total_embeddings: number;
  bm25_corpus_size: number;
  average_chunk_size: number;
  embedding_provider: string;
  embedding_model: string;
  embedding_dimensions: number;
  device: string;
  reranker_model: string;
  uptime: string;
  version: string;
  build_timestamp: string;
  git_commit: string;
}

export interface Chunk {
  chunk_text: string;
  chunk_index: number;
  metadata: Record<string, any>;
}

export interface Document {
  title: string;
  source_agent: string;
}

export interface SearchResult {
  chunk_id: string;
  knowledge_id: string;
  document_id: string;
  chunk: Chunk;
  originating_document: Document;
  similarity_score: number;
  reranker_score: number | null;
  retrieval_strategy: string;
  latency_ms: number;
  ranking_position: number;
  metadata?: Record<string, any>;
}

export interface DebugRetrievalResponse {
  query: string;
  rewritten_query: string;
  strategy: string;
  embedding_dimension: number;
  dense_candidates: SearchResult[];
  sparse_candidates: SearchResult[];
  hybrid_candidates: SearchResult[];
  pre_rerank_candidates: SearchResult[];
  post_rerank_candidates: SearchResult[];
  post_expansion_candidates: SearchResult[];
  returned_context: string;
  latencies: {
    embedding_latency_ms: number;
    retriever_latency_ms: number;
    reranker_latency_ms: number;
    total_latency_ms: number;
  };
}
