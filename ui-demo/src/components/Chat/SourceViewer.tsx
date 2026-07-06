import React, { useState } from 'react';
import { Citation } from '../../types';
import { FileText, ChevronRight, ChevronDown } from 'lucide-react';
import clsx from 'clsx';
import { useAppContext } from '../../hooks/AppContext';

export const SourceViewer: React.FC<{ citations: Citation[] }> = ({ citations }) => {
  const [expanded, setExpanded] = useState<string | null>(null);
  const { setActiveDocument, documents } = useAppContext();

  const handleSourceClick = (c: Citation) => {
    // Also open the document explorer on the right side if the user clicks the source
    const doc = documents.find(d => d.id === c.document_id);
    if (doc) setActiveDocument(doc);
    setExpanded(expanded === c.chunk_id ? null : c.chunk_id);
  };

  return (
    <div className="space-y-2">
      <h4 className="text-xs font-semibold text-text-muted uppercase tracking-wider mb-3">Sources</h4>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
        {citations.map((c, idx) => (
          <div key={c.chunk_id || idx} className="bg-surface border border-border-default rounded-xl overflow-hidden transition-colors hover:border-border-hover">
            <button 
              onClick={() => handleSourceClick(c)}
              className="w-full flex items-center justify-between p-3 text-left"
            >
              <div className="flex items-center gap-3 overflow-hidden">
                <FileText size={16} className="text-trace-embedding-text shrink-0" />
                <div className="truncate">
                  <div className="text-sm font-medium text-text-primary truncate">
                    {c.document_name || c.document_id.substring(0, 8)}
                  </div>
                  <div className="text-xs text-text-muted flex gap-2">
                    <span>Sim: {(c.similarity_score * 100).toFixed(1)}%</span>
                    <span>Rank: {(c.reranker_score * 100).toFixed(1)}%</span>
                  </div>
                </div>
              </div>
              {expanded === c.chunk_id ? <ChevronDown size={16} className="text-text-muted" /> : <ChevronRight size={16} className="text-text-muted" />}
            </button>
            
            {expanded === c.chunk_id && (
              <div className="p-3 pt-0 border-t border-border-subtle bg-background/50">
                <p className="text-xs text-text-secondary leading-relaxed font-mono">
                  {c.chunk_preview || "Chunk content preview not available."}
                </p>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};
