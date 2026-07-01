import React, { useState } from 'react';
import { Layers, FileText, ChevronDown, ChevronRight } from 'lucide-react';
import { useAppContext } from '../../hooks/AppContext';
import { SearchResult } from '../../types';
import clsx from 'clsx';

const ChunkCard = ({ result, rank }: { result: SearchResult, rank: number }) => {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="bg-background border border-border rounded-lg overflow-hidden mb-3 text-sm">
      <div 
        className="p-3 cursor-pointer hover:bg-surface/50 flex items-start gap-3"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="flex-shrink-0 w-6 h-6 rounded bg-primary/20 text-primary flex items-center justify-center font-bold text-xs mt-0.5">
          #{rank}
        </div>
        <div className="flex-1 min-w-0">
          <div className="font-medium truncate text-text">{result.originating_document.title || 'Untitled Document'}</div>
          <div className="flex items-center gap-3 mt-1 text-xs text-text-muted">
            <span className="flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-blue-400"></span>
              Sim: {result.similarity_score.toFixed(3)}
            </span>
            {result.reranker_score !== null && (
              <span className="flex items-center gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-purple-400"></span>
                Rerank: {result.reranker_score.toFixed(3)}
              </span>
            )}
            <span className="px-1.5 py-0.5 bg-surface rounded text-[10px] uppercase">
              {result.retrieval_strategy}
            </span>
          </div>
        </div>
        <div className="text-text-muted">
          {expanded ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
        </div>
      </div>

      {expanded && (
        <div className="p-3 border-t border-border bg-surface/30 space-y-3 text-xs">
          <div className="grid grid-cols-2 gap-2 text-text-muted font-mono text-[10px]">
            <div>ID: <span className="text-text">{result.chunk_id.split('-')[0]}</span></div>
            <div>Agent: <span className="text-text">{result.originating_document.source_agent}</span></div>
          </div>
          
          <div>
            <div className="font-semibold text-text-muted mb-1 uppercase tracking-wider text-[10px]">Chunk Text</div>
            <div className="bg-background p-2 rounded border border-border text-text whitespace-pre-wrap max-h-48 overflow-y-auto font-serif">
              {result.chunk.chunk_text}
            </div>
          </div>
          
          {Object.keys(result.chunk.metadata || {}).length > 0 && (
            <div>
              <div className="font-semibold text-text-muted mb-1 uppercase tracking-wider text-[10px]">Metadata</div>
              <pre className="bg-background p-2 rounded border border-border text-text overflow-x-auto text-[10px]">
                {JSON.stringify(result.chunk.metadata, null, 2)}
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export const ChunkPanel = () => {
  const { devMode, debugData } = useAppContext();

  if (!devMode) {
    return (
      <div className="h-full bg-surface border border-border rounded-xl p-4 flex flex-col items-center justify-center text-text-muted text-center opacity-50">
        <Layers size={48} className="mb-4" />
        <p className="text-sm">Turn on Developer Mode to view retrieved chunks and intermediate candidates.</p>
      </div>
    );
  }

  if (!debugData) {
    return (
      <div className="h-full bg-surface border border-border rounded-xl p-4 flex flex-col items-center justify-center text-text-muted text-center opacity-50">
        <FileText size={48} className="mb-4" />
        <p className="text-sm">Execute a query to see the retrieved chunks.</p>
      </div>
    );
  }

  const results = debugData.post_rerank_candidates || debugData.pre_rerank_candidates || [];

  return (
    <div className="flex flex-col h-full bg-surface border border-border rounded-xl overflow-hidden">
      <div className="p-4 border-b border-border bg-surface/50 backdrop-blur flex justify-between items-center">
        <h2 className="text-sm font-semibold text-text-muted uppercase tracking-wider flex items-center gap-2">
          <Layers size={16} /> Final Retrieved Chunks
        </h2>
        <span className="text-xs bg-background px-2 py-1 rounded-full border border-border">
          {results.length} chunks
        </span>
      </div>
      
      <div className="flex-1 overflow-y-auto p-4">
        {results.length === 0 ? (
          <div className="text-center text-sm text-text-muted mt-10">No chunks retrieved.</div>
        ) : (
          results.map((res, i) => (
            <ChunkCard key={res.chunk_id || i} result={res} rank={i + 1} />
          ))
        )}
      </div>
    </div>
  );
};
