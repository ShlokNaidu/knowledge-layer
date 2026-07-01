import React, { useState } from 'react';
import { Send, TerminalSquare } from 'lucide-react';
import { retrieve } from '../../api/client';
import { useAppContext } from '../../hooks/AppContext';
import { toast } from 'react-hot-toast';
import ReactMarkdown from 'react-markdown';
import clsx from 'clsx';

export const ChatPanel = () => {
  const [query, setQuery] = useState('');
  const { 
    devMode, strategy, 
    setDebugData, setFinalContext, 
    isLoading, setIsLoading,
    messages, setMessages
  } = useAppContext();

  const handleSend = async () => {
    if (!query.trim() || isLoading) return;
    
    const userMessage = { role: 'user', content: query };
    setMessages([...messages, userMessage]);
    setQuery('');
    setIsLoading(true);

    try {
      const { final, debug } = await retrieve(userMessage.content, strategy, 5, devMode);
      
      if (devMode && debug) {
        setDebugData(debug);
      }
      
      setFinalContext(final.context);
      
      setMessages(prev => [...prev, { 
        role: 'assistant', 
        content: final.context 
      }]);

    } catch (err: any) {
      console.error(err);
      toast.error('Retrieval failed: ' + (err.message || 'Unknown error'));
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex flex-col h-full bg-surface border border-border rounded-xl overflow-hidden">
      <div className="p-4 border-b border-border flex justify-between items-center bg-surface/50 backdrop-blur">
        <h2 className="text-sm font-semibold text-text-muted uppercase tracking-wider flex items-center gap-2">
          <TerminalSquare size={16} /> RAG Context Retrieval
        </h2>
        {devMode && (
          <span className="text-[10px] uppercase font-bold px-2 py-0.5 bg-yellow-500/20 text-yellow-500 rounded">
            Dev Mode Active
          </span>
        )}
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-text-muted opacity-50">
            <TerminalSquare size={48} className="mb-4" />
            <p>Ask a question to see retrieved context.</p>
          </div>
        ) : (
          messages.map((m, i) => (
            <div key={i} className={clsx(
              "p-4 rounded-xl max-w-[90%]",
              m.role === 'user' ? "bg-primary/10 text-primary ml-auto" : "bg-background border border-border mr-auto w-full"
            )}>
              <div className="text-[10px] uppercase font-bold opacity-50 mb-2">
                {m.role === 'user' ? 'User Query' : 'Knowledge Context (LLM Prompt)'}
              </div>
              <div className={clsx(
                "prose prose-invert max-w-none text-sm", 
                m.role === 'user' ? "text-primary" : "max-h-[50vh] overflow-y-auto pr-2"
              )}>
                {m.role === 'assistant' ? (
                  <ReactMarkdown>{m.content}</ReactMarkdown>
                ) : (
                  m.content
                )}
              </div>
            </div>
          ))
        )}
        {isLoading && (
          <div className="p-4 bg-background border border-border rounded-xl w-3/4 animate-pulse flex items-center gap-2">
            <div className="w-4 h-4 border-2 border-primary border-t-transparent rounded-full animate-spin" />
            <span className="text-sm text-text-muted">Retrieving context...</span>
          </div>
        )}
      </div>

      <div className="p-4 bg-background border-t border-border">
        <div className="relative">
          <textarea
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask about the ingested documents..."
            className="w-full bg-surface border border-border rounded-lg pl-4 pr-12 py-3 text-sm focus:outline-none focus:border-primary resize-none h-12 overflow-hidden"
            rows={1}
          />
          <button 
            onClick={handleSend}
            disabled={!query.trim() || isLoading}
            className="absolute right-2 top-2 p-1.5 bg-primary text-background rounded hover:bg-primary-dark disabled:opacity-50 transition-colors"
          >
            <Send size={16} />
          </button>
        </div>
      </div>
    </div>
  );
};
