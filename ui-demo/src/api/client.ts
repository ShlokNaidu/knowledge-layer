import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api/v1/knowledge',
  headers: {
    'Content-Type': 'application/json',
  },
});

export const healthCheck = async () => {
  const response = await api.get('/health');
  return response.data;
};

export const getStats = async () => {
  const response = await api.get('/stats');
  return response.data;
};

export const ingestDocument = async (source_agent: string, raw_content: string, metadata: Record<string, any> = {}) => {
  const response = await api.post('/ingest', {
    payload: {
      source_agent,
      content: raw_content,
      metadata,
    }
  });
  return response.data;
};

export const retrieve = async (query: string, strategy: string = 'HYBRID', limit: number = 5, developerMode: boolean = false) => {
  // If in developer mode, we first hit the debug endpoint to get all the pipeline insights
  let debugData = null;
  if (developerMode) {
    try {
      const debugRes = await api.post('/retrieve/debug', {
        query,
        strategy,
        limit
      });
      debugData = debugRes.data;
    } catch (e) {
      console.error("Debug retrieval failed", e);
    }
  }

  // Always hit the main endpoint for the final context
  const response = await api.post('/retrieve', {
    query,
    strategy,
    limit
  });

  return {
    final: response.data,
    debug: debugData
  };
};

export default api;
