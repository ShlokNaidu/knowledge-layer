import axios from 'axios';
import toast from 'react-hot-toast';

export const pollIngestionProgress = async (
  taskId: string, 
  filename: string, 
  toastId: string, 
  onComplete: () => void
) => {
  const poll = async () => {
    try {
      const res = await axios.get(`http://localhost:8000/api/v1/knowledge/progress/${taskId}`);
      const data = res.data;

      if (data.status === "Failed") {
        toast.error(`Ingestion failed: ${data.error}`, { id: toastId, duration: 5000 });
        return;
      }

      if (data.progress === 100 && data.result) {
        const stats = data.result;
        toast.success(
          (t) => (
            <div className="flex flex-col gap-1 text-sm">
              <span className="font-semibold text-text-primary">Ingestion Complete</span>
              <span className="text-text-secondary text-xs">{filename}</span>
              <div className="bg-background/50 rounded p-2 mt-1 space-y-1 text-xs font-mono">
                <div>Chunks: <span className="text-trace-keyword">{stats.chunks_created}</span></div>
                <div>Embeddings: <span className="text-trace-keyword">{stats.embedding_count}</span></div>
                <div>Size: <span className="text-trace-string">{stats.estimated_size_kb} KB</span></div>
                <div>Time: <span className="text-trace-number">{stats.latency}ms</span></div>
              </div>
            </div>
          ),
          { id: toastId, duration: 6000 }
        );
        onComplete();
        return;
      }

      // Update toast with current progress
      toast.loading(`Ingesting ${filename}... ${data.progress}% \n ${data.status}`, { id: toastId });
      
      // Poll again in 1 second
      setTimeout(poll, 1000);
    } catch (err) {
      console.error("Polling error:", err);
      toast.error(`Error checking progress for ${filename}`, { id: toastId });
    }
  };

  poll();
};
