import React, { useEffect, useState } from 'react';
import { Activity, Database, Cpu, Layers } from 'lucide-react';
import { getStats, healthCheck } from '../../api/client';
import { useAppContext } from '../../hooks/AppContext';
import clsx from 'clsx';

export const SystemStats = () => {
  const { health, setHealth, stats, setStats } = useAppContext();
  const [error, setError] = useState<string | null>(null);

  const fetchStatus = async () => {
    try {
      const h = await healthCheck();
      setHealth(h);
      const s = await getStats();
      setStats(s);
      setError(null);
    } catch (err: any) {
      setError(err.message || 'Backend Unavailable');
    }
  };

  useEffect(() => {
    fetchStatus();
    const interval = setInterval(fetchStatus, 5000);
    return () => clearInterval(interval);
  }, []);

  const StatusBadge = ({ label, ok }: { label: string, ok: boolean }) => (
    <div className={clsx("px-2 py-1 rounded text-xs font-medium flex items-center gap-1", ok ? "bg-primary/20 text-primary" : "bg-red-500/20 text-red-400")}>
      <div className={clsx("w-1.5 h-1.5 rounded-full", ok ? "bg-primary" : "bg-red-400")} />
      {label}
    </div>
  );

  return (
    <div className="bg-surface border border-border rounded-xl p-4">
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-sm font-semibold text-text-muted uppercase tracking-wider flex items-center gap-2">
          <Activity size={16} /> System Status
        </h2>
        {error ? (
          <StatusBadge label="Offline" ok={false} />
        ) : (
          <StatusBadge label="Online" ok={true} />
        )}
      </div>

      {error ? (
        <div className="text-sm text-red-400 p-3 bg-red-400/10 rounded-lg">
          Connection failed: {error}
        </div>
      ) : (
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-2">
            <StatusBadge label="PostgreSQL" ok={health?.postgresql === 'connected'} />
            <StatusBadge label="pgvector" ok={health?.pgvector === 'available'} />
            <StatusBadge label="BM25" ok={health?.bm25_loaded || false} />
            <StatusBadge label="Embedder" ok={health?.embedding_model_loaded || (stats?.embedding_model !== 'NOT_LOADED')} />
          </div>

          <div className="pt-4 border-t border-border space-y-3 text-sm">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-text-muted"><Database size={14} /> Documents</div>
              <div className="font-mono">{stats?.total_documents || 0}</div>
            </div>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-text-muted"><Layers size={14} /> Chunks</div>
              <div className="font-mono">{stats?.total_chunks || 0}</div>
            </div>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-text-muted"><Cpu size={14} /> Device</div>
              <div className="font-mono text-xs bg-background px-2 py-0.5 rounded">{stats?.device || 'cpu'}</div>
            </div>
            
            <div className="flex flex-col gap-1 mt-2 p-2 bg-background rounded border border-border text-xs">
              <div className="text-text-muted">Embedding Model</div>
              <div className="font-mono truncate" title={stats?.embedding_model}>{stats?.embedding_model || 'N/A'}</div>
              <div className="text-text-muted mt-1">Cross-Encoder</div>
              <div className="font-mono truncate" title={stats?.reranker_model}>{stats?.reranker_model || 'N/A'}</div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
