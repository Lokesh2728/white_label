import React, { useState } from "react";
import { AppProvider, useApp } from "./context/AppContext";
import { Sidebar } from "./components/layout/Sidebar";
import { Header } from "./components/layout/Header";
import { ToastContainer } from "./components/layout/ToastContainer";

import { OverviewView } from "./views/OverviewView";
import { LeadsView } from "./views/LeadsView";
import { MessagesView } from "./views/MessagesView";
import { BroadcastView } from "./views/BroadcastView";
import { ButtonsView } from "./views/ButtonsView";
import { SettingsView } from "./views/SettingsView";
import { ChatModal } from "./views/ChatModal";
import { LoginView } from "./views/LoginView";

const AppContent: React.FC = () => {
  const { activeView, isAuthenticated, setIsAuthenticated } = useApp();

  // Global Chat Modal state so any view can open chat
  const [chatLead, setChatLead] = useState<{
    id: number | null;
    name: string;
    username: string | null;
  }>({ id: null, name: "", username: null });

  const handleOpenChat = (leadId: number, leadName: string, username: string | null) => {
    setChatLead({ id: leadId, name: leadName, username });
  };

  const handleCloseChat = () => {
    setChatLead({ id: null, name: "", username: null });
  };

  if (!isAuthenticated) {
    return <LoginView onLoginSuccess={() => setIsAuthenticated(true)} />;
  }

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-zinc-950 text-zinc-100 font-sans">
      {/* 1. Left Fixed Sidebar */}
      <Sidebar />

      {/* 2. Main Content Column */}
      <div className="flex-1 flex flex-col h-full overflow-hidden">
        <Header />
        <main className="flex-1 overflow-y-auto p-6">
          {activeView === "overview" && <OverviewView onOpenChat={handleOpenChat} />}
          {activeView === "leads" && <LeadsView onOpenChat={handleOpenChat} />}
          {activeView === "messages" && <MessagesView />}
          {activeView === "broadcast" && <BroadcastView />}
          {activeView === "buttons" && <ButtonsView />}
          {activeView === "settings" && <SettingsView />}
        </main>
      </div>

      {/* 3. Global Live 2-Way Chat Modal */}
      <ChatModal
        isOpen={Boolean(chatLead.id)}
        onClose={handleCloseChat}
        leadId={chatLead.id}
        leadName={chatLead.name}
        username={chatLead.username}
      />

      {/* 4. Global Toasts */}
      <ToastContainer />
    </div>
  );
};

export const App: React.FC = () => (
  <AppProvider>
    <AppContent />
  </AppProvider>
);

export default App;
