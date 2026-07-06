import React, { useState } from 'react';
import { ChevronRight, ChevronDown, CheckCircle2 } from 'lucide-react';
import clsx from 'clsx';

const TimelineNode: React.FC<{
  title: string;
  color: string;
  timeMs?: number;
  details?: React.ReactNode;
  isLast?: boolean;
}> = ({ title, color, timeMs, details, isLast }) => {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="flex gap-4 relative">
      {!isLast && <div className="absolute left-2.5 top-6 bottom-0 w-px bg-border-default -ml-px" />}
      <div className="mt-1">
        <CheckCircle2 size={18} className={color} />
      </div>
      <div className="flex-1 pb-4">
        <div 
          className="flex items-center justify-between cursor-pointer group"
          onClick={() => setExpanded(!expanded)}
        >
          <span className="font-medium text-sm text-text-primary group-hover:text-white transition-colors">{title}</span>
          <div className="flex items-center gap-2">
            {timeMs !== undefined && <span className="text-xs text-text-muted">{timeMs.toFixed(1)}ms</span>}
            {details && (expanded ? <ChevronDown size={14} className="text-text-muted" /> : <ChevronRight size={14} className="text-text-muted" />)}
          </div>
        </div>
        
        {expanded && details && (
          <div className="mt-2 bg-background border border-border-default rounded-lg p-3 text-xs text-text-secondary animate-fade-in">
            {details}
          </div>
        )}
      </div>
    </div>
  );
};

export const PipelineInspector: React.FC<{ metadata: any }> = ({ metadata }) => {
  const planner = metadata.planner;
  const retrieval = metadata.retrieval_metadata?.retrieval_trace;
  const decision = metadata.retrieval_metadata?.decision_trace;
  const latency = metadata.latency_ms;

  return (
    <div className="bg-surface border border-border-default rounded-xl p-4 w-full">
      <h3 className="text-sm font-semibold text-text-primary mb-4 flex items-center gap-2">
        Execution Timeline
      </h3>

      <div className="flex flex-col">
        {/* Planner */}
        <TimelineNode 
          title="Planner" 
          color="text-trace-planner-text"
          timeMs={latency?.planner}
          details={
            <div className="grid grid-cols-2 gap-2">
              <div><span className="text-text-muted block mb-1">Intent</span>{planner?.intent}</div>
              <div><span className="text-text-muted block mb-1">Strategy</span>{planner?.retrieval_strategy}</div>
            </div>
          }
        />

        {/* Decision Engine */}
        {decision && (
          <TimelineNode 
            title="Decision Engine" 
            color="text-trace-chunking-text"
            details={
              <div className="grid grid-cols-2 gap-2">
                <div><span className="text-text-muted block mb-1">Retrieval Pipeline</span>{decision?.retrieval_pipeline?.join(" -> ")}</div>
                <div><span className="text-text-muted block mb-1">Compression</span>{decision?.compression_strategy || "None"}</div>
              </div>
            }
          />
        )}

        {/* Retrieval */}
        <TimelineNode 
          title="Retrieval Pipeline" 
          color="text-trace-retrieval-text"
          timeMs={latency?.retrieval}
          details={
            <div className="grid grid-cols-2 gap-2">
              <div><span className="text-text-muted block mb-1">Dense Candidates</span>{retrieval?.dense_candidates}</div>
              <div><span className="text-text-muted block mb-1">Sparse Candidates</span>{retrieval?.sparse_candidates}</div>
              <div><span className="text-text-muted block mb-1">Merged</span>{retrieval?.merged_candidates}</div>
              <div><span className="text-text-muted block mb-1">Final Ranked</span>{retrieval?.final_chunks}</div>
            </div>
          }
        />

        {/* LLM */}
        <TimelineNode 
          title="LLM Generation" 
          color="text-trace-llm-text"
          timeMs={latency?.llm}
          isLast
          details={
            <div className="grid grid-cols-2 gap-2">
              <div><span className="text-text-muted block mb-1">Provider</span>Groq</div>
              <div><span className="text-text-muted block mb-1">Status</span>Streamed</div>
            </div>
          }
        />
      </div>
    </div>
  );
};
