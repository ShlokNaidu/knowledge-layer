import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { Message } from '../../types';
import { useAppContext } from '../../hooks/AppContext';
import clsx from 'clsx';
import { ChevronDown, ChevronRight, CheckCircle2, Clock } from 'lucide-react';
import { PipelineInspector } from '../Inspector/PipelineInspector';
import { SourceViewer } from './SourceViewer';

export const MessageBubble: React.FC<{ message: Message }> = ({ message }) => {
  const { devMode } = useAppContext();
  const isUser = message.role === 'user';
  const [showInspector, setShowInspector] = useState(false);

  if (isUser) {
    return (
      <div className="w-full py-6">
        <div className="max-w-[820px] mx-auto px-4 flex justify-end">
          <div className="bg-surface border border-border-default px-5 py-3 rounded-2xl rounded-tr-sm max-w-[80%] text-text-primary">
            <div className="prose prose-invert prose-p:leading-relaxed prose-pre:bg-background prose-pre:border prose-pre:border-border-default">
              <ReactMarkdown>
                {message.content}
              </ReactMarkdown>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="w-full py-6">
      <div className="max-w-[820px] mx-auto px-4">
        
        {/* Answer Content */}
        <div className="text-text-primary w-full animate-fade-in">
          <div className="prose prose-invert max-w-none prose-p:leading-relaxed prose-pre:bg-background prose-pre:border prose-pre:border-border-default prose-a:text-trace-streaming-text">
            <ReactMarkdown>
              {message.content || '...'}
            </ReactMarkdown>
          </div>
        </div>

        {/* Sources */}
        {message.citations && message.citations.length > 0 && (
          <div className="mt-6 pt-4 border-t border-border-subtle">
            <SourceViewer citations={message.citations} />
          </div>
        )}

        {/* Dev Mode Inspector Toggle */}
        {devMode && message.metadata && (
          <div className="mt-6 animate-fade-in">
            <button 
              onClick={() => setShowInspector(!showInspector)}
              className="flex items-center gap-2 text-xs font-medium text-text-muted hover:text-text-primary transition-colors bg-surface border border-border-default px-3 py-1.5 rounded-full"
            >
              {showInspector ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
              <CheckCircle2 size={12} className="text-trace-retrieval-text" />
              View Processing Pipeline
              <span className="flex items-center gap-1 ml-2 text-border-hover">
                <Clock size={12} /> {Math.round(message.metadata.latency_ms?.total || 0)}ms
              </span>
            </button>

            {showInspector && (
              <div className="mt-4">
                <PipelineInspector metadata={message.metadata} />
              </div>
            )}
          </div>
        )}

      </div>
    </div>
  );
};
