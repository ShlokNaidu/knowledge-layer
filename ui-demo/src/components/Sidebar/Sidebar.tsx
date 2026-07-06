import React from 'react';
import { useAppContext } from '../../hooks/AppContext';
import { MessageSquare, Settings, Plus, Trash2 } from 'lucide-react';
import clsx from 'clsx';

export const Sidebar = () => {
  const { devMode, setDevMode, sessions, activeSessionId, setActiveSessionId, setMessages, deleteSession } = useAppContext();

  const startNewChat = () => {
    setActiveSessionId(null);
    setMessages([]);
  };

  return (
    <aside className="w-64 bg-sidebar border-r border-border-default flex flex-col h-full shrink-0">
      <div className="p-4 flex items-center justify-between">
        <h1 className="font-medium text-text-primary">Knowledge AI</h1>
      </div>

      <div className="px-4 mb-4">
        <button 
          onClick={startNewChat}
          className="w-full flex items-center justify-center gap-2 bg-surface hover:bg-border-subtle border border-border-default text-text-primary py-2 rounded-lg text-sm transition-colors"
        >
          <Plus size={16} /> New Chat
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-2">
        <div className="space-y-1">
          <div className="px-3 pb-2 text-xs font-semibold text-text-muted uppercase tracking-wider">
            Conversations
          </div>
          {sessions.map(s => (
            <div
              key={s.id}
              className={clsx(
                "w-full px-3 py-2 text-sm rounded-md transition-colors flex items-center justify-between group",
                activeSessionId === s.id ? "bg-surface text-text-primary" : "text-text-secondary hover:bg-surface/50 hover:text-text-primary"
              )}
            >
              <button 
                onClick={() => setActiveSessionId(s.id)}
                className="truncate flex items-center gap-2 flex-1 text-left"
              >
                <MessageSquare size={14} className="shrink-0" />
                <span className="truncate">{s.created_at ? new Date(s.created_at).toLocaleDateString() + ' Chat' : 'New Chat'}</span>
              </button>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  deleteSession(s.id);
                }}
                className="opacity-0 group-hover:opacity-100 hover:text-red-400 transition-opacity p-1 shrink-0"
                title="Delete Chat"
              >
                <Trash2 size={14} />
              </button>
            </div>
          ))}
          {sessions.length === 0 && <p className="text-text-muted text-xs p-2">No conversations yet.</p>}
        </div>
      </div>

      <div className="p-4 border-t border-border-default flex items-center gap-2 text-text-muted hover:text-text-primary cursor-pointer transition-colors text-sm">
        <Settings size={16} />
        <span>Settings</span>
      </div>
    </aside>
  );
};
