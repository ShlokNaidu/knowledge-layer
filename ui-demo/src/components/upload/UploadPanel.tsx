import React, { useState } from 'react';
import { Upload, FileText, CheckCircle, AlertCircle } from 'lucide-react';
import { toast } from 'react-hot-toast';
import { ingestDocument } from '../../api/client';
import { extractTextFromPdf } from '../../utils/pdfExtractor';
import { useAppContext } from '../../hooks/AppContext';

export const UploadPanel = () => {
  const [isUploading, setIsUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState<any>(null);
  const [selectedAgent, setSelectedAgent] = useState<string>('RESEARCH');
  
  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setIsUploading(true);
    let textContent = '';

    try {
      if (file.name.endsWith('.pdf')) {
        toast.loading('Parsing PDF...', { id: 'upload' });
        textContent = await extractTextFromPdf(file);
      } else if (file.name.endsWith('.txt') || file.name.endsWith('.md') || file.name.endsWith('.json')) {
        textContent = await file.text();
      } else {
        toast.error('Unsupported file type.', { id: 'upload' });
        setIsUploading(false);
        return;
      }

      if (!textContent || !textContent.trim()) {
        toast.error('No text could be extracted. If this is a PDF, it might be a scanned image without a text layer.', { id: 'upload' });
        setIsUploading(false);
        return;
      }

      toast.loading('Ingesting to Knowledge Service...', { id: 'upload' });
      
      const result = await ingestDocument(selectedAgent, textContent, { filename: file.name });
      setUploadResult({ ...result, selectedAgent });
      
      toast.success('Document successfully ingested!', { id: 'upload' });
    } catch (err: any) {
      console.error(err);
      toast.error('Upload failed: ' + (err.message || 'Unknown error'), { id: 'upload' });
    } finally {
      setIsUploading(false);
      // Reset input
      e.target.value = '';
    }
  };

  return (
    <div className="bg-surface border border-border rounded-xl p-4 mb-4">
      <h2 className="text-sm font-semibold text-text-muted uppercase tracking-wider mb-4 flex items-center gap-2">
        <Upload size={16} /> Knowledge Ingestion
      </h2>

      <div className="mb-4">
        <label className="block text-xs text-text-muted mb-1">Select Source Agent</label>
        <select 
          value={selectedAgent}
          onChange={(e) => setSelectedAgent(e.target.value)}
          disabled={isUploading}
          className="w-full bg-background border border-border rounded-lg p-2 text-sm text-text focus:outline-none focus:border-primary"
        >
          <option value="RESEARCH">RESEARCH</option>
          <option value="CODE">CODE</option>
          <option value="DOCUMENT_ANALYSIS">DOCUMENT_ANALYSIS</option>
          <option value="DOCUMENT_GENERATOR">DOCUMENT_GENERATOR</option>
          <option value="VISUALIZATION">VISUALIZATION</option>
        </select>
      </div>
      
      <div className="relative border-2 border-dashed border-border hover:border-primary transition-colors rounded-lg p-6 flex flex-col items-center justify-center cursor-pointer">
        <input 
          type="file" 
          accept=".pdf,.txt,.json,.md" 
          onChange={handleFileUpload}
          disabled={isUploading}
          className="absolute inset-0 w-full h-full opacity-0 cursor-pointer disabled:cursor-not-allowed"
        />
        <FileText size={32} className="text-text-muted mb-2" />
        <p className="text-sm font-medium">Click or drag document to upload</p>
        <p className="text-xs text-text-muted mt-1">Supports PDF, TXT, MD, JSON</p>
      </div>

      {isUploading && (
        <div className="mt-4 text-sm text-primary flex items-center gap-2 animate-pulse">
          <div className="w-4 h-4 border-2 border-primary border-t-transparent rounded-full animate-spin" />
          Processing pipeline active...
        </div>
      )}

      {uploadResult && !isUploading && (
        <div className="mt-4 bg-background rounded-lg p-3 border border-border">
          <div className="flex items-center gap-2 text-primary font-medium text-sm mb-2">
            <CheckCircle size={16} /> Upload Complete
          </div>
          <div className="flex items-center gap-2 mb-3">
            <span className="px-2 py-1 bg-surface border border-border rounded text-[10px] font-bold text-text-muted">
              {uploadResult.selectedAgent}
            </span>
            <span className="text-text-muted text-xs">→</span>
            <span className="px-2 py-1 bg-surface border border-border rounded text-[10px] font-bold text-primary">
              {uploadResult.chunking_strategy || 'Unknown'}
            </span>
          </div>
          <div className="grid grid-cols-2 gap-2 text-xs">
            <div className="text-text-muted">Knowledge ID:</div>
            <div className="font-mono truncate" title={uploadResult.id}>{uploadResult.id}</div>
            
            <div className="text-text-muted">Adapter Name:</div>
            <div>{uploadResult.adapter_name || 'Not Available'}</div>
            
            <div className="text-text-muted">Chunking Strategy:</div>
            <div>{uploadResult.chunking_strategy || 'Not Available'}</div>
            
            <div className="text-text-muted">Chunks Created:</div>
            <div>{uploadResult.chunks_created || 'Not Available'}</div>
            
            <div className="text-text-muted">Embedding Count:</div>
            <div>{uploadResult.embedding_count || 'Not Available'}</div>
            
            <div className="text-text-muted">Embedding Model:</div>
            <div>{uploadResult.embedding_model || 'Not Available'}</div>
            
            <div className="text-text-muted">Dimensions:</div>
            <div>{uploadResult.dimensions || 'Not Available'}</div>
            
            <div className="text-text-muted">Latency:</div>
            <div>{uploadResult.latency ? `${uploadResult.latency}ms` : 'Not Available'}</div>
          </div>
        </div>
      )}
    </div>
  );
};
