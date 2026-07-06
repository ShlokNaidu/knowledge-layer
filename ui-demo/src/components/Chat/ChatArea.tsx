import React from 'react';
import { useAppContext } from '../../hooks/AppContext';
import { MessageBubble } from './MessageBubble';
import { ChatInput } from './ChatInput';
import { MessageSquare } from 'lucide-react';

export const ChatArea = () => {
  const { messages } = useAppContext();

  return (
    <div className="flex flex-col h-full w-full relative">
      <div className="flex-1 overflow-y-auto">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-text-muted">
            <MessageSquare size={48} className="mb-4 opacity-20" />
            <h2 className="text-xl font-medium text-text-primary mb-2">How can I help you today?</h2>
            <p className="text-sm">Search documents, generate reports, or ask questions.</p>
          </div>
        ) : (
          <div className="pb-32 pt-8">
            {messages.map(m => (
              <MessageBubble key={m.id} message={m} />
            ))}
          </div>
        )}
      </div>

      <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-background via-background to-transparent pt-10">
        <ChatInput />
      </div>
    </div>
  );
};
