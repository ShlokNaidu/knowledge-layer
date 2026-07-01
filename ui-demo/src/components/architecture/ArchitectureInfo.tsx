import React, { useState } from 'react';
import { BookOpen, ChevronDown, ChevronUp } from 'lucide-react';
import clsx from 'clsx';

export const ArchitectureInfo = () => {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="bg-surface border border-border rounded-xl mt-4 overflow-hidden flex-shrink-0">
      <div 
        className="p-4 flex justify-between items-center cursor-pointer hover:bg-surface/50 transition-colors"
        onClick={() => setExpanded(!expanded)}
      >
        <h2 className="text-sm font-semibold text-text-muted uppercase tracking-wider flex items-center gap-2">
          <BookOpen size={16} /> Architecture Guide
        </h2>
        <div className="text-text-muted">
          {expanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
        </div>
      </div>

      {expanded && (
        <div className="p-4 pt-0 border-t border-border mt-2 space-y-4 max-h-[40vh] overflow-y-auto custom-scrollbar text-xs">
          <div>
            <h3 className="font-bold text-primary mb-2">Chunking Strategies</h3>
            <ul className="space-y-2 text-text-muted">
              <li><strong className="text-text">RECURSIVE (500 tokens):</strong> Standard paragraph splitting (used for Research/Text).</li>
              <li><strong className="text-text">MARKDOWN (500 tokens):</strong> Splits text logically by # Headers (used for Markdown docs).</li>
              <li><strong className="text-text">CODE (800 tokens):</strong> Syntax-aware chunking that doesn't break functions in half (used by the Code agent).</li>
              <li><strong className="text-text">TABLE (500 tokens):</strong> Specialized chunking that keeps row/column headers intact (used by the Visualization agent).</li>
            </ul>
          </div>

          <div>
            <h3 className="font-bold text-primary mb-2">Retrieval Strategies</h3>
            <ul className="space-y-2 text-text-muted">
              <li><strong className="text-text">DENSE:</strong> Semantic search using Vector Embeddings in PostgreSQL (pgvector). It understands the meaning of your query.</li>
              <li><strong className="text-text">SPARSE:</strong> Lexical search using the in-memory BM25 index. It looks for exact keyword matches (great for finding specific UUIDs, names, or IDs).</li>
              <li><strong className="text-text">HYBRID (Ultimate):</strong> Runs Dense and Sparse simultaneously, merges their results using Reciprocal Rank Fusion (RRF), and passes the combined top chunks through a heavy Cross-Encoder Reranker AI to perfectly sort them.</li>
            </ul>
          </div>
        </div>
      )}
    </div>
  );
};
