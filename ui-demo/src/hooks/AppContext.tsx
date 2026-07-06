import React, { createContext, useContext, useState, useEffect } from 'react';
import axios from 'axios';
import { Message, ChatSession, DocumentInfo } from '../types';

interface AppContextType {
  devMode: boolean;
  setDevMode: (v: boolean) => void;
  
  sessions: ChatSession[];
  activeSessionId: string | null;
  setActiveSessionId: (id: string | null) => void;
  fetchSessions: () => Promise<void>;
  
  messages: Message[];
  setMessages: React.Dispatch<React.SetStateAction<Message[]>>;
  isStreaming: boolean;
  setIsStreaming: (v: boolean) => void;
  sendMessage: (query: string) => Promise<void>;

  documents: DocumentInfo[];
  fetchDocuments: () => Promise<void>;
  
  activeDocument: DocumentInfo | null;
  setActiveDocument: (doc: DocumentInfo | null) => void;
  deleteSession: (id: string) => Promise<void>;
}

const AppContext = createContext<AppContextType | null>(null);

const API_BASE = 'http://localhost:8000';

export const AppProvider: React.FC<{children: React.ReactNode}> = ({ children }) => {
  const [devMode, setDevMode] = useState(false);
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  
  const [documents, setDocuments] = useState<DocumentInfo[]>([]);
  const [activeDocument, setActiveDocument] = useState<DocumentInfo | null>(null);

  const fetchSessions = async () => {
    try {
      const res = await axios.get(`${API_BASE}/api/v1/conversations`);
      setSessions(res.data);
    } catch (err) {
      console.error("Failed to fetch sessions", err);
    }
  };

  const fetchDocuments = async () => {
    try {
      const res = await axios.get(`${API_BASE}/api/v1/documents`);
      setDocuments(res.data);
    } catch (err) {
      console.error("Failed to fetch docs", err);
    }
  };

  useEffect(() => {
    fetchSessions();
    fetchDocuments();
  }, []);

  const deleteSession = async (id: string) => {
    try {
      await axios.delete(`${API_BASE}/api/v1/conversations/${id}`);
      if (activeSessionId === id) {
        setActiveSessionId(null);
      }
      await fetchSessions();
    } catch (err) {
      console.error("Failed to delete session", err);
    }
  };

  useEffect(() => {
    if (activeSessionId) {
      axios.get(`${API_BASE}/api/v1/conversations/${activeSessionId}/messages`)
        .then(res => setMessages(res.data))
        .catch(err => console.error(err));
    } else {
      setMessages([]);
    }
  }, [activeSessionId]);

  const sendMessage = async (query: string) => {
    setIsStreaming(true);
    
    // Optimistic user message
    const userMsg: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: query,
      created_at: new Date().toISOString()
    };
    setMessages(prev => [...prev, userMsg]);
    
    const assistantMsgId = (Date.now() + 1).toString();
    setMessages(prev => [...prev, {
      id: assistantMsgId,
      role: 'assistant',
      content: '',
      created_at: new Date().toISOString()
    }]);

    try {
      const url = activeSessionId 
        ? `${API_BASE}/api/v1/conversations/${activeSessionId}/messages`
        : `${API_BASE}/api/v1/chat`;
        
      const response = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query, user_id: '00000000-0000-0000-0000-000000000000' })
      });

      if (!response.body) throw new Error("No body");
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      
      let finalContent = "";
      
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        const chunk = decoder.decode(value, { stream: true });
        const lines = chunk.split('\n');
        
        for (const line of lines) {
          if (!line.trim()) continue;
          try {
            const data = JSON.parse(line);
            if (data.type === 'token') {
              finalContent += data.content;
              setMessages(prev => prev.map(m => 
                m.id === assistantMsgId ? { ...m, content: finalContent } : m
              ));
            } else if (data.type === 'metadata') {
              setMessages(prev => prev.map(m => 
                m.id === assistantMsgId ? { ...m, metadata: data, citations: data.citations } : m
              ));
              if (!activeSessionId && data.chat_id) {
                setActiveSessionId(data.chat_id);
                fetchSessions();
              }
            }
          } catch (e) {
            console.error("Parse error", e);
          }
        }
      }
    } catch (err) {
      console.error(err);
    } finally {
      setIsStreaming(false);
    }
  };

  return (
    <AppContext.Provider value={{
      devMode, setDevMode,
      sessions, activeSessionId, setActiveSessionId, fetchSessions,
      messages, setMessages, isStreaming, setIsStreaming, sendMessage,
      documents, fetchDocuments, activeDocument, setActiveDocument,
      deleteSession
    }}>
      {children}
    </AppContext.Provider>
  );
};

export const useAppContext = () => {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("Missing AppProvider");
  return ctx;
};
