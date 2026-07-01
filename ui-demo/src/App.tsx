import React from 'react';
import { Header } from './components/settings/Header';
import { UploadPanel } from './components/upload/UploadPanel';
import { SystemStats } from './components/stats/SystemStats';
import { ChatPanel } from './components/chat/ChatPanel';
import { ChunkPanel } from './components/chunks/ChunkPanel';
import { PipelineViz } from './components/pipeline/PipelineViz';
import { ArchitectureInfo } from './components/architecture/ArchitectureInfo';
import { AppProvider, useAppContext } from './hooks/AppContext';
import { Toaster } from 'react-hot-toast';
import clsx from 'clsx';

const DashboardLayout = () => {
  const { devMode } = useAppContext();

  return (
    <div className="h-screen bg-background text-text flex flex-col font-sans overflow-hidden">
      <Header />
      
      <main className="flex-1 p-6 overflow-hidden flex flex-col">
        <div className={clsx("grid gap-6 flex-1 min-h-0", devMode ? "grid-cols-12" : "grid-cols-12 max-w-6xl mx-auto w-full")}>
          
          {/* Left Panel */}
          <div className={clsx("flex flex-col h-full min-h-0", devMode ? "col-span-3" : "col-span-4")}>
            <UploadPanel />
            <div className="flex-1 overflow-y-auto pr-2 flex flex-col">
              <SystemStats />
              <ArchitectureInfo />
            </div>
          </div>

          {/* Center Panel */}
          <div className={clsx("h-full min-h-0 flex flex-col", devMode ? "col-span-5" : "col-span-8")}>
            <ChatPanel />
          </div>

          {/* Right Panel (Only in Dev Mode) */}
          {devMode && (
            <div className="col-span-4 h-full min-h-0 flex flex-col">
              <ChunkPanel />
            </div>
          )}

        </div>
        
        {/* Bottom Panel */}
        <PipelineViz />
      </main>

      <Toaster 
        position="bottom-right"
        toastOptions={{
          style: {
            background: 'var(--color-surface)',
            color: 'var(--color-text)',
            border: '1px solid var(--color-border)',
            fontSize: '14px'
          }
        }}
      />
    </div>
  );
};

function App() {
  return (
    <AppProvider>
      <DashboardLayout />
    </AppProvider>
  );
}

export default App;
