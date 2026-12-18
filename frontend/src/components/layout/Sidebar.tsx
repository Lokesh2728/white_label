import React from "react";
import { LayoutDashboard, Users, MessageSquareText, Megaphone, Menu, Settings, Circle, ExternalLink } from "lucide-react";
import { useApp } from "../../context/AppContext";
import { NavView } from "../../types";

interface NavItem {
  id: NavView;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  badgeCount?: number;
}

export const Sidebar: React.FC = () => {
  const { activeView, setActiveView, leads, settings } = useApp();

  const NAV_ITEMS: NavItem[] = [
    { id: "overview", label: "Overview", icon: LayoutDashboard },
    { id: "leads", label: "Captured Leads", icon: Users, badgeCount: leads.length },
    { id: "messages", label: "Sequences & Timing", icon: MessageSquareText },
    { id: "broadcast", label: "Broadcast & DMs", icon: Megaphone },
    { id: "buttons", label: "Interactive Keyboard", icon: Menu },
    { id: "settings", label: "Bot & System Settings", icon: Settings },
  ];

  return (
    <aside className="w-64 border-r border-zinc-800 bg-zinc-950 flex flex-col justify-between select-none shrink-0 h-full">
      <div>
        {/* Brand Header */}
        <div className="h-14 border-b border-zinc-800 flex items-center justify-between px-4">
          <div className="flex items-center gap-2.5">
            <div className="w-7 h-7 rounded bg-zinc-100 flex items-center justify-center text-zinc-950 font-mono font-bold text-xs shadow-sm">
              WL
            </div>
            <div className="flex flex-col">
              <span className="text-xs font-semibold tracking-wider text-zinc-100 font-mono uppercase">
                Trading Bot
              </span>
              <span className="text-[10px] font-mono text-zinc-500">v2.0 • Monochrome</span>
            </div>
          </div>
        </div>

        {/* Navigation Links */}
        <nav className="p-2 space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const isActive = activeView === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveView(item.id)}
                className={`w-full flex items-center justify-between px-3 py-2 text-xs font-medium rounded transition-colors text-left ${
                  isActive
                    ? "bg-zinc-800 text-zinc-50 font-semibold border border-zinc-700/60 shadow-sm"
                    : "text-zinc-400 hover:text-zinc-200 hover:bg-zinc-900/60"
                }`}
              >
                <div className="flex items-center gap-3">
                  <Icon className={`w-4 h-4 ${isActive ? "text-zinc-100" : "text-zinc-400"}`} />
                  <span>{item.label}</span>
                </div>
                {item.badgeCount !== undefined && item.badgeCount > 0 && (
                  <span className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-zinc-800 text-zinc-400 border border-zinc-700/40">
                    {item.badgeCount}
                  </span>
                )}
              </button>
            );
          })}
        </nav>
      </div>

      {/* Footer System Status Widget */}
      <div className="p-3 border-t border-zinc-800 bg-zinc-900/30 flex flex-col gap-2">
        <div className="flex items-center justify-between text-[11px]">
          <span className="text-zinc-500 font-mono">Engine Status</span>
          <span className="flex items-center gap-1.5 font-mono text-[10px] text-zinc-300">
            <Circle className="w-2 h-2 fill-emerald-500 text-emerald-500 animate-pulse" />
            Live & Active
          </span>
        </div>
        <div className="flex items-center justify-between text-[10px] font-mono text-zinc-500 pt-1 border-t border-zinc-800/60">
          <span>Support:</span>
          <span className="text-zinc-300">@{settings.support_telegram_username || "Loki2714"}</span>
        </div>
        <a
          href="http://localhost:9001/dashboard"
          target="_blank"
          rel="noreferrer"
          className="w-full flex items-center justify-center gap-1.5 py-1 px-2 mt-1 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-zinc-400 hover:text-zinc-200 text-[10px] font-mono transition-colors"
          title="Open original live dashboard in new tab"
        >
          <ExternalLink className="w-3 h-3" />
          <span>Live Classic Dashboard</span>
        </a>
      </div>
    </aside>
  );
};
