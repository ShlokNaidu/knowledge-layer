import React, { useRef, useState } from 'react';
import { useAppContext } from '../../hooks/AppContext';
import { FileText, UploadCloud, Loader2 } from 'lucide-react';
import axios from 'axios';
import toast from 'react-hot-toast';

export const DocumentList = () => {
  const { documents, activeDocument, setActiveDocument, fetchDocuments } = useAppContext();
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

      const res = await axios.post('http://localhost:8000/api/v1/knowledge/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      
      const { task_id } = res.data;
      if (task_id) {
        const { pollIngestionProgress } = await import('../../utils/polling');
        pollIngestionProgress(task_id, file.name, toastId, () => {
          fetchDocuments();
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
    <div className="space-y-2">
      <input type="file" ref={fileInputRef} className="hidden" onChange={handleUpload} />
      <button 
        onClick={() => fileInputRef.current?.click()}
        disabled={isUploading}
        className="w-full mb-3 flex items-center justify-center gap-2 bg-surface hover:bg-border-subtle border border-border-default text-text-primary py-2 rounded-lg text-sm transition-colors"
      >
        {isUploading ? <Loader2 size={16} className="animate-spin" /> : <UploadCloud size={16} />} 
        Upload Document
      </button>

      {documents.map(doc => (
        <button
          key={doc.id}
          onClick={() => setActiveDocument(activeDocument?.id === doc.id ? null : doc)}
          className={`w-full text-left px-3 py-2 text-sm rounded-md truncate transition-colors flex items-center gap-2 ${
            activeDocument?.id === doc.id ? "bg-surface text-text-primary" : "text-text-secondary hover:bg-surface/50 hover:text-text-primary"
          }`}
        >
          <FileText size={14} className="shrink-0 text-trace-embedding-text" />
          {doc.metadata?.filename || doc.id.substring(0, 8)}
        </button>
      ))}
      {documents.length === 0 && <p className="text-text-muted text-xs p-2">No documents.</p>}
    </div>
  );
};
