import React, { useState } from "react";
import { RefreshCw, Bot, LogOut, Calendar, X } from "lucide-react";
import { useApp } from "../../context/AppContext";
import { DateRangePreset } from "../../types";
import { API_BASE_URL } from "../../services/api";

export const Header: React.FC = () => {
  const {
    startDate,
    endDate,
    datePreset,
    setDatePreset,
    setCustomDateRange,
    clearDateFilter,
    refreshAll,
    showToast,
    settings,
    logout,
  } = useApp();

  const [refreshing, setRefreshing] = useState(false);

  const handleRefresh = async () => {
    setRefreshing(true);
    await refreshAll();
    setRefreshing(false);
    showToast("Data synchronized with backend", "info");
  };

  const handleLogout = async () => {
    try {
      await fetch(`${API_BASE_URL}/api/auth/logout`, { method: "POST" });
    } catch {
      // ignore
    }
    logout();
  };

  return (
    <header className="border-b border-zinc-800 bg-zinc-950/80 backdrop-blur sticky top-0 z-30 shrink-0">
      <div className="h-14 px-6 flex items-center justify-between gap-4">
        {/* Left: Active Bot Indicator */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 px-2.5 py-1 rounded bg-zinc-900 border border-zinc-800 text-zinc-200 text-xs font-mono">
            <Bot className="w-3.5 h-3.5 text-zinc-400" />
            <span className="text-zinc-400 font-sans text-[11px]">Active:</span>
            <span className="font-semibold text-zinc-100">{settings.telegram_bot_name || "White Label Platform"}</span>
          </div>
        </div>

        {/* Right: Date Range Filter, Quick Presets, Sync, and Logout */}
        <div className="flex items-center gap-2.5">
          {/* Custom Date Range Picker (From -> To) */}
          <div className="hidden md:flex items-center gap-1.5 bg-zinc-900 border border-zinc-800 rounded px-2.5 py-1 text-xs font-mono">
            <Calendar className="w-3.5 h-3.5 text-zinc-400 shrink-0" />
            <span className="text-[10px] text-zinc-500 uppercase">From</span>
            <input
              type="date"
              value={startDate}
              onChange={(e) => setCustomDateRange(e.target.value, endDate)}
              className="bg-transparent text-zinc-200 text-[11px] font-mono focus:outline-none cursor-pointer [color-scheme:dark]"
            />
            <span className="text-zinc-600">→</span>
            <span className="text-[10px] text-zinc-500 uppercase">To</span>
            <input
              type="date"
              value={endDate}
              onChange={(e) => setCustomDateRange(startDate, e.target.value)}
              className="bg-transparent text-zinc-200 text-[11px] font-mono focus:outline-none cursor-pointer [color-scheme:dark]"
            />
            {(startDate || endDate) && (
              <button
                onClick={clearDateFilter}
                className="text-zinc-500 hover:text-zinc-300 ml-1 p-0.5 rounded hover:bg-zinc-800 transition-colors"
                title="Clear date filter"
              >
                <X className="w-3 h-3" />
              </button>
            )}
          </div>

          {/* Quick Presets: 7D, 15D, 30D, All */}
          <div className="flex items-center bg-zinc-900 border border-zinc-800 rounded p-0.5 text-xs font-mono">
            {(["7d", "15d", "30d", "all"] as DateRangePreset[]).map((preset) => (
              <button
                key={preset}
                onClick={() => setDatePreset(preset)}
                className={`px-2 py-0.5 rounded transition-colors uppercase text-[11px] ${
                  datePreset === preset
                    ? "bg-zinc-800 text-zinc-100 font-semibold shadow-sm"
                    : "text-zinc-500 hover:text-zinc-300"
                }`}
              >
                {preset === "all" ? "All" : preset}
              </button>
            ))}
          </div>

          {/* Sync Button */}
          <button
            onClick={handleRefresh}
            disabled={refreshing}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-zinc-300 text-xs font-medium rounded transition-colors cursor-pointer"
            title="Refresh lead stats and settings"
          >
            <RefreshCw className={`w-3.5 h-3.5 text-zinc-400 ${refreshing ? "animate-spin" : ""}`} />
            <span className="font-mono text-[11px]">Sync</span>
          </button>

          {/* Logout Button */}
          <button
            onClick={handleLogout}
            className="p-1.5 text-zinc-500 hover:text-zinc-300 hover:bg-zinc-900 rounded transition-colors border border-transparent hover:border-zinc-800"
            title="Sign out of Admin Dashboard"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </header>
  );
};
