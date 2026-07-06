import React from 'react';
import { AppProvider, useAppContext } from './hooks/AppContext';
import { Sidebar } from './components/Sidebar/Sidebar';
import { ChatArea } from './components/Chat/ChatArea';
import { Toaster } from 'react-hot-toast';
import clsx from 'clsx';

const Layout = () => {
  const { activeDocument } = useAppContext();

  return (
    <div className="h-screen bg-background text-text-primary flex font-sans overflow-hidden">
      {/* Left Sidebar */}
      <Sidebar />

      {/* Main Chat Area */}
      <main className="flex-1 flex flex-col min-w-0 bg-background relative">
        <ChatArea />
      </main>

      <Toaster 
        position="bottom-right"
        toastOptions={{
          style: {
            background: 'var(--color-surface)',
            color: 'var(--color-text-primary)',
            border: '1px solid var(--color-border-default)',
            fontSize: '14px',
            borderRadius: '8px'
          }
        }}
      />
    </div>
  );
};

export default function App() {
  return (
    <AppProvider>
      <Layout />
    </AppProvider>
  );
}
