export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  created_at: string;
  citations?: Citation[];
  metadata?: MessageMetadata;
}

export interface Citation {
  document_id: string;
  knowledge_id: string;
  chunk_id: string;
  source_agent: string;
  similarity_score: number;
  reranker_score: number;
  chunk_preview?: string;
  document_name?: string;
}

export interface MessageMetadata {
  chat_id?: string;
  planner?: any;
  retrieval_metadata?: any;
  latency_ms?: {
    planner: number;
    retrieval: number;
    llm: number;
    total: number;
  };
}

export interface ChatSession {
  id: string;
  user_id: string | null;
  created_at: string;
}

export interface DocumentInfo {
  id: string;
  source_agent: string;
  metadata: any;
}
