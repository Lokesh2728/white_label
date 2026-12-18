import React, { createContext, useContext, useState, useEffect, useMemo, ReactNode } from "react";
import { NavView, DateRangePreset, Toast, Lead, LeadStats, BotAccount, GlobalSettings } from "../types";
import { apiRequest } from "../services/api";

function getDateDaysAgo(days: number): string {
  const d = new Date();
  d.setDate(d.getDate() - days);
  return d.toISOString().substring(0, 10);
}

function getTodayString(): string {
  return new Date().toISOString().substring(0, 10);
}

interface AppContextType {
  activeView: NavView;
  setActiveView: (view: NavView) => void;
  selectedBotId: string | null;
  setSelectedBotId: (id: string | null) => void;

  // Date Range Filtering
  startDate: string;
  endDate: string;
  datePreset: DateRangePreset;
  setDatePreset: (preset: DateRangePreset) => void;
  setCustomDateRange: (start: string, end: string) => void;
  clearDateFilter: () => void;

  toasts: Toast[];
  showToast: (message: string, type?: "success" | "error" | "info") => void;
  removeToast: (id: string) => void;

  // Authentication
  isAuthenticated: boolean;
  setIsAuthenticated: (val: boolean) => void;
  logout: () => void;

  // Shared Data
  leads: Lead[];
  leadStats: LeadStats;
  filteredLeads: Lead[];
  filteredStats: LeadStats;
  bots: BotAccount[];
  settings: GlobalSettings;
  isLoading: boolean;
  refreshAll: () => Promise<void>;
}

const AppContext = createContext<AppContextType | undefined>(undefined);

export const AppProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [activeView, setActiveView] = useState<NavView>("overview");
  const [selectedBotId, setSelectedBotId] = useState<string | null>(null);

  // Date Range State (defaults to all)
  const [startDate, setStartDate] = useState<string>("");
  const [endDate, setEndDate] = useState<string>("");
  const [datePreset, setDatePresetState] = useState<DateRangePreset>("all");

  const [toasts, setToasts] = useState<Toast[]>([]);

  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(
    Boolean(localStorage.getItem("admin_token"))
  );

  const [leads, setLeads] = useState<Lead[]>([]);
  const [leadStats, setLeadStats] = useState<LeadStats>({ total: 0, active: 0, opted_out: 0 });
  const [bots, setBots] = useState<BotAccount[]>([]);
  const [settings, setSettings] = useState<GlobalSettings>({
    support_telegram_username: "Loki2714",
    telegram_bot_name: "White Label Trading Bot",
    admin_telegram_chat_id: "",
  });
  const [isLoading, setIsLoading] = useState<boolean>(false);

  const setDatePreset = (preset: DateRangePreset) => {
    setDatePresetState(preset);
    if (preset === "7d") {
      setStartDate(getDateDaysAgo(7));
      setEndDate(getTodayString());
    } else if (preset === "15d") {
      setStartDate(getDateDaysAgo(15));
      setEndDate(getTodayString());
    } else if (preset === "30d") {
      setStartDate(getDateDaysAgo(30));
      setEndDate(getTodayString());
    } else if (preset === "all") {
      setStartDate("");
      setEndDate("");
    }
  };

  const setCustomDateRange = (start: string, end: string) => {
    setStartDate(start);
    setEndDate(end);
    setDatePresetState("custom");
  };

  const clearDateFilter = () => {
    setStartDate("");
    setEndDate("");
    setDatePresetState("all");
  };

  // Filtered leads based on the chosen start & end date range
  const filteredLeads = useMemo(() => {
    return leads.filter((lead) => {
      if (!lead.created_at) return true;
      const leadDate = lead.created_at.substring(0, 10);
      if (startDate && leadDate < startDate) return false;
      if (endDate && leadDate > endDate) return false;
      return true;
    });
  }, [leads, startDate, endDate]);

  const filteredStats: LeadStats = useMemo(() => {
    return {
      total: filteredLeads.length,
      active: filteredLeads.filter((l) => !l.is_opted_out).length,
      opted_out: filteredLeads.filter((l) => l.is_opted_out).length,
    };
  }, [filteredLeads]);

  const showToast = (message: string, type: "success" | "error" | "info" = "info") => {
    const id = Math.random().toString(36).substring(2, 9);
    setToasts((prev) => [...prev, { id, type, message }]);
    setTimeout(() => removeToast(id), 4000);
  };

  const removeToast = (id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  };

  const logout = () => {
    localStorage.removeItem("admin_token");
    setIsAuthenticated(false);
  };

  const refreshAll = async () => {
    setIsLoading(true);
    try {
      const [leadsRes, settingsRes] = await Promise.all([
        apiRequest<{ ok: boolean; stats: LeadStats; leads: Lead[] }>("/api/leads"),
        apiRequest<{ ok: boolean; settings: GlobalSettings }>("/api/settings"),
      ]);

      if (leadsRes && leadsRes.ok) {
        setLeads(leadsRes.leads || []);
        if (leadsRes.stats) setLeadStats(leadsRes.stats);
      } else if (leadsRes?.status === 401) {
        setIsAuthenticated(false);
      }

      if (settingsRes && settingsRes.ok && settingsRes.settings) {
        setSettings(settingsRes.settings);
      }
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    const handleUnauthorized = () => {
      setIsAuthenticated(false);
    };
    window.addEventListener("auth_unauthorized", handleUnauthorized);
    return () => window.removeEventListener("auth_unauthorized", handleUnauthorized);
  }, []);

  useEffect(() => {
    if (isAuthenticated) {
      refreshAll();
    }
  }, [isAuthenticated]);

  return (
    <AppContext.Provider
      value={{
        activeView,
        setActiveView,
        selectedBotId,
        setSelectedBotId,
        startDate,
        endDate,
        datePreset,
        setDatePreset,
        setCustomDateRange,
        clearDateFilter,
        toasts,
        showToast,
        removeToast,
        isAuthenticated,
        setIsAuthenticated,
        logout,
        leads,
        leadStats,
        filteredLeads,
        filteredStats,
        bots,
        settings,
        isLoading,
        refreshAll,
      }}
    >
      {children}
    </AppContext.Provider>
  );
};

export const useApp = () => {
  const context = useContext(AppContext);
  if (!context) throw new Error("useApp must be used within AppProvider");
  return context;
};
