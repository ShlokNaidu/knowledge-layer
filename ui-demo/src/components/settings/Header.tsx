import React from 'react';
import { Settings, DatabaseZap, Code2 } from 'lucide-react';
import { useAppContext } from '../../hooks/AppContext';
import clsx from 'clsx';

export const Header = () => {
  const { devMode, setDevMode, strategy, setStrategy } = useAppContext();

  return (
    <header className="bg-surface border-b border-border py-3 px-6 flex justify-between items-center sticky top-0 z-10">
      <div className="flex items-center gap-3">
        <div className="w-8 h-8 rounded-lg bg-primary/20 text-primary flex items-center justify-center">
          <DatabaseZap size={18} />
        </div>
        <div>
          <h1 className="text-sm font-bold tracking-wide text-text">KNOWLEDGE SERVICE</h1>
          <p className="text-[10px] text-text-muted uppercase tracking-wider">RAG Pipeline Visualization</p>
        </div>
      </div>

      <div className="flex items-center gap-6">
        <div className="flex items-center gap-2">
          <span className="text-xs text-text-muted font-medium">Strategy</span>
          <select 
            value={strategy}
            onChange={(e) => setStrategy(e.target.value)}
            className="bg-background border border-border rounded text-xs px-2 py-1 text-text focus:outline-none focus:border-primary cursor-pointer"
          >
            <option value="HYBRID">Hybrid (Dense + Sparse)</option>
            <option value="DENSE">Dense Only (Vector)</option>
            <option value="SPARSE">Sparse Only (BM25)</option>
          </select>
        </div>

        <div className="h-6 w-px bg-border"></div>

        <button 
          onClick={() => setDevMode(!devMode)}
          className={clsx(
            "flex items-center gap-2 text-xs font-medium px-3 py-1.5 rounded transition-colors border",
            devMode 
              ? "bg-yellow-500/10 text-yellow-500 border-yellow-500/30" 
              : "bg-background text-text-muted border-border hover:border-text-muted hover:text-text"
          )}
        >
          <Code2 size={14} />
          {devMode ? 'Developer Mode: ON' : 'Developer Mode: OFF'}
        </button>
      </div>
    </header>
  );
};
