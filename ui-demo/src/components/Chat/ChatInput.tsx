import React, { useState, useRef, useEffect } from 'react';
import { ArrowUp, Paperclip } from 'lucide-react';
import { useAppContext } from '../../hooks/AppContext';
import toast from 'react-hot-toast';

export const ChatInput = () => {
  const [query, setQuery] = useState("");
  const { sendMessage, isStreaming, fetchDocuments } = useAppContext();
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const handleSend = () => {
    if (!query.trim() || isStreaming) return;
    sendMessage(query.trim());
    setQuery("");
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  // Auto-resize
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 200)}px`;
    }
  }, [query]);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const [isUploading, setIsUploading] = useState(false);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setIsUploading(true);
    const toastId = toast.loading(`Uploading ${file.name}...`);
    
    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("source_agent", "DOCUMENT_ANALYSIS");

      // @ts-ignore
      const axios = (await import('axios')).default;
      const res = await axios.post('http://localhost:8000/api/v1/knowledge/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      
      const { task_id } = res.data;
      if (task_id) {
        const { pollIngestionProgress } = await import('../../utils/polling');
        pollIngestionProgress(task_id, file.name, toastId, () => {
          if (fetchDocuments) fetchDocuments();
          setIsUploading(false);
          if (fileInputRef.current) fileInputRef.current.value = '';
        });
      }
    } catch (err) {
      console.error(err);
      toast.error(`Failed to upload ${file.name}`, { id: toastId });
      setIsUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  return (
    <div className="w-full max-w-[820px] mx-auto px-4 pb-6 pt-2">
      <div className="bg-surface border border-border-default rounded-2xl p-2 shadow-sm focus-within:border-border-hover transition-colors relative flex items-end gap-2">
        
        <input type="file" ref={fileInputRef} className="hidden" onChange={handleUpload} />
        <button 
          onClick={() => fileInputRef.current?.click()}
          disabled={isUploading}
          className={`p-2 transition-colors rounded-xl hover:bg-background ${isUploading ? 'text-text-primary animate-pulse' : 'text-text-muted hover:text-text-primary'}`}
          title="Upload to Knowledge Base"
        >
          <Paperclip size={20} />
        </button>

        <textarea
          ref={textareaRef}
          value={query}
          onChange={e => setQuery(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Message Knowledge AI..."
          className="flex-1 bg-transparent text-text-primary placeholder:text-text-muted resize-none max-h-[200px] py-2 overflow-y-auto leading-relaxed border-0 focus:ring-0"
          rows={1}
        />

        <button 
          onClick={handleSend}
          disabled={!query.trim() || isStreaming}
          className="p-2 bg-text-primary text-background rounded-xl hover:opacity-90 disabled:opacity-50 disabled:bg-surface disabled:text-text-muted transition-all"
        >
          <ArrowUp size={20} />
        </button>
      </div>
      <div className="text-center mt-2 text-xs text-text-muted">
        AI can make mistakes. Verify important information.
      </div>
    </div>
  );
};
