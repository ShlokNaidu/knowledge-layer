import React from 'react';
import { motion } from 'framer-motion';
import { useAppContext } from '../../hooks/AppContext';
import { ArrowRight, Activity } from 'lucide-react';
import clsx from 'clsx';

const stages = [
  { id: 'query', label: 'Query Parser' },
  { id: 'embed', label: 'Query Embedding', key: 'embedding_latency_ms' },
  { id: 'dense', label: 'Dense Retrieval', key: 'retriever_latency_ms' },
  { id: 'sparse', label: 'Sparse Retrieval', key: 'retriever_latency_ms' },
  { id: 'hybrid', label: 'Hybrid RRF', key: 'retriever_latency_ms' },
  { id: 'rerank', label: 'Cross Encoder', key: 'reranker_latency_ms' },
  { id: 'expand', label: 'Relationship Expand' },
  { id: 'assemble', label: 'Context Assembly' },
  { id: 'budget', label: 'Budget Manager' },
  { id: 'format', label: 'Prompt Formatter' }
];

const Node = ({ label, latency, active }: { label: string, latency?: number, active: boolean }) => (
  <motion.div 
    initial={{ opacity: 0.5, y: 10 }}
    animate={{ opacity: active ? 1 : 0.5, y: 0 }}
    className={clsx(
      "flex flex-col items-center justify-center p-3 rounded-lg border min-w-[120px] text-center transition-colors",
      active ? "bg-primary/10 border-primary shadow-[0_0_15px_rgba(16,185,129,0.15)]" : "bg-surface border-border"
    )}
  >
    <div className={clsx("text-xs font-semibold mb-1", active ? "text-primary" : "text-text-muted")}>
      {label}
    </div>
    <div className="text-[10px] text-text-muted font-mono bg-background px-1.5 py-0.5 rounded">
      {active && latency !== undefined ? `${latency.toFixed(1)}ms` : (active ? '< 1ms' : 'Wait')}
    </div>
  </motion.div>
);

export const PipelineViz = () => {
  const { devMode, debugData } = useAppContext();

  if (!devMode) return null;

  const latencies = debugData?.latencies;
  const isHybrid = debugData?.strategy === 'HYBRID';

  return (
    <div className="bg-surface border border-border rounded-xl p-4 mt-4 overflow-x-auto">
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-sm font-semibold text-text-muted uppercase tracking-wider flex items-center gap-2">
          <Activity size={16} /> Runtime Pipeline Execution
        </h2>
        {latencies && (
          <div className="text-xs bg-primary/20 text-primary px-3 py-1 rounded-full font-mono font-medium">
            Total: {latencies.total_latency_ms.toFixed(1)}ms
          </div>
        )}
      </div>

      <div className="flex items-center gap-2 min-w-max pb-4">
        {stages.map((stage, idx) => {
          // Determine if active based on strategy
          let active = !!debugData;
          if (stage.id === 'dense' && debugData?.strategy === 'SPARSE') active = false;
          if (stage.id === 'sparse' && debugData?.strategy === 'DENSE') active = false;
          if (stage.id === 'hybrid' && !isHybrid) active = false;

          let latencyValue = undefined;
          if (active && stage.key && latencies) {
            latencyValue = (latencies as any)[stage.key];
          }

          return (
            <React.Fragment key={stage.id}>
              <Node label={stage.label} active={active} latency={latencyValue} />
              {idx < stages.length - 1 && (
                <ArrowRight size={16} className={clsx(active ? "text-primary" : "text-border")} />
              )}
            </React.Fragment>
          );
        })}
      </div>
    </div>
  );
};
