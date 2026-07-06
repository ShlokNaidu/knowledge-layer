import React from 'react';
import { useAppContext } from '../../hooks/AppContext';
import { X, FileText, Database, Layers, BrainCircuit, Calendar } from 'lucide-react';

export const DocumentExplorer = () => {
  const { activeDocument, setActiveDocument } = useAppContext();

  if (!activeDocument) return null;

  const meta = activeDocument.metadata || {};
  const summary = meta.hierarchical_summary || "No summary available for this document.";

  return (
    <div className="flex flex-col h-full bg-surface text-text-primary">
      <div className="p-4 border-b border-border-default flex items-center justify-between sticky top-0 bg-surface z-10">
        <div className="flex items-center gap-2 overflow-hidden">
          <FileText size={18} className="text-trace-embedding-text shrink-0" />
          <h2 className="font-semibold text-sm truncate">{meta.filename || activeDocument.id.substring(0, 8)}</h2>
        </div>
        <button 
          onClick={() => setActiveDocument(null)}
          className="text-text-muted hover:text-text-primary p-1 transition-colors"
        >
          <X size={18} />
        </button>
      </div>

      <div className="p-4 flex-1 overflow-y-auto space-y-6">
        
        {/* Stats Grid */}
        <div className="grid grid-cols-2 gap-3">
          <div className="bg-background border border-border-default rounded-lg p-3 flex flex-col gap-1">
            <span className="text-text-muted flex items-center gap-1 text-xs uppercase tracking-wider font-semibold">
              <Layers size={12} /> Chunks
            </span>
            <span className="text-sm font-medium">{meta.chunking_trace?.chunks_produced || 0}</span>
          </div>
          <div className="bg-background border border-border-default rounded-lg p-3 flex flex-col gap-1">
            <span className="text-text-muted flex items-center gap-1 text-xs uppercase tracking-wider font-semibold">
              <Database size={12} /> Size
            </span>
            <span className="text-sm font-medium">{meta.analysis_trace?.document_size_bytes || 0} B</span>
          </div>
          <div className="bg-background border border-border-default rounded-lg p-3 flex flex-col gap-1">
            <span className="text-text-muted flex items-center gap-1 text-xs uppercase tracking-wider font-semibold">
              <BrainCircuit size={12} /> Type
            </span>
            <span className="text-sm font-medium">{activeDocument.source_agent || "RESEARCH"}</span>
          </div>
          <div className="bg-background border border-border-default rounded-lg p-3 flex flex-col gap-1">
            <span className="text-text-muted flex items-center gap-1 text-xs uppercase tracking-wider font-semibold">
              <Calendar size={12} /> Uploaded
            </span>
            <span className="text-sm font-medium">{new Date().toLocaleDateString()}</span>
          </div>
        </div>

        {/* AI Summary */}
        <div>
          <h3 className="text-xs font-semibold text-text-muted uppercase tracking-wider mb-2">Generated Summary</h3>
          <div className="text-sm text-text-secondary leading-relaxed bg-background p-3 rounded-lg border border-border-default">
            {summary}
          </div>
        </div>

        {/* Technical Traces (if present) */}
        {meta.analysis_trace && (
          <div>
            <h3 className="text-xs font-semibold text-text-muted uppercase tracking-wider mb-2">Content Analysis</h3>
            <div className="bg-background border border-border-default rounded-lg p-3 space-y-2 text-sm text-text-secondary">
              <div className="flex justify-between">
                <span>Code Density</span>
                <span>{((meta.analysis_trace.code_percentage || 0) * 100).toFixed(1)}%</span>
              </div>
              <div className="flex justify-between">
                <span>Table Density</span>
                <span>{((meta.analysis_trace.table_percentage || 0) * 100).toFixed(1)}%</span>
              </div>
              <div className="flex justify-between">
                <span>Heading Depth</span>
                <span>{meta.analysis_trace.heading_hierarchy_depth || 0}</span>
              </div>
            </div>
          </div>
        )}

      </div>
    </div>
  );
};
