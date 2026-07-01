import React, { createContext, useContext, useState, ReactNode } from 'react';
import { HealthStatus, Stats, DebugRetrievalResponse, SearchResult } from '../types';

interface AppContextProps {
  devMode: boolean;
  setDevMode: (val: boolean) => void;
  strategy: string;
  setStrategy: (val: string) => void;
  health: HealthStatus | null;
  setHealth: (val: HealthStatus | null) => void;
  stats: Stats | null;
  setStats: (val: Stats | null) => void;
  debugData: DebugRetrievalResponse | null;
  setDebugData: (val: DebugRetrievalResponse | null) => void;
  finalContext: string | null;
  setFinalContext: (val: string | null) => void;
  isLoading: boolean;
  setIsLoading: (val: boolean) => void;
  messages: {role: string, content: string}[];
  setMessages: (val: {role: string, content: string}[]) => void;
}

const AppContext = createContext<AppContextProps | undefined>(undefined);

export const AppProvider = ({ children }: { children: ReactNode }) => {
  const [devMode, setDevMode] = useState(false);
  const [strategy, setStrategy] = useState('HYBRID');
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [stats, setStats] = useState<Stats | null>(null);
  const [debugData, setDebugData] = useState<DebugRetrievalResponse | null>(null);
  const [finalContext, setFinalContext] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [messages, setMessages] = useState<{role: string, content: string}[]>([]);

  return (
    <AppContext.Provider value={{
      devMode, setDevMode,
      strategy, setStrategy,
      health, setHealth,
      stats, setStats,
      debugData, setDebugData,
      finalContext, setFinalContext,
      isLoading, setIsLoading,
      messages, setMessages
    }}>
      {children}
    </AppContext.Provider>
  );
};

export const useAppContext = () => {
  const context = useContext(AppContext);
  if (!context) throw new Error("useAppContext must be used within an AppProvider");
  return context;
};
