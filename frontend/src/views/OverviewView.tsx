import React from "react";
import { Users, UserCheck, UserX, Activity, ArrowRight, MessageSquare, ExternalLink } from "lucide-react";
import { useApp } from "../context/AppContext";
import { MetricCard } from "../components/common/MetricCard";

interface OverviewViewProps {
  onOpenChat: (leadId: number, leadName: string, username: string | null) => void;
}

export const OverviewView: React.FC<OverviewViewProps> = ({ onOpenChat }) => {
  const { filteredLeads: leads, filteredStats: leadStats, settings, setActiveView } = useApp();

  const retention =
    leadStats.total > 0
      ? Math.round((leadStats.active / leadStats.total) * 100) + "%"
      : "100%";

  return (
    <div className="space-y-6">
      {/* 1. Metric Cards Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          title="Total Captured Leads"
          value={leadStats.total}
          subtitle="All-time bot /start triggers"
          icon={Users}
          badge="Lifetime"
        />
        <MetricCard
          title="Active Subscribers"
          value={leadStats.active}
          subtitle="Currently receiving follow-ups"
          icon={UserCheck}
          badge="Active"
          badgeType="success"
        />
        <MetricCard
          title="Opted Out (/stop)"
          value={leadStats.opted_out}
          subtitle="Cancelled sequence"
          icon={UserX}
          badge="Stopped"
          badgeType={leadStats.opted_out > 0 ? "warning" : "default"}
        />
        <MetricCard
          title="Lead Retention"
          value={retention}
          subtitle="Active / Total ratio"
          icon={Activity}
          badge="Healthy"
          badgeType="success"
        />
      </div>

      {/* 2. Platform Info & Quick Specs */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* White Label Bot Details */}
        <div className="lg:col-span-2 p-5 bg-zinc-900/60 border border-zinc-800 rounded flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-zinc-800">
              <span className="text-xs font-mono uppercase tracking-wider text-zinc-400">
                Active Platform Specifications
              </span>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-zinc-800 text-zinc-300 border border-zinc-700/60">
                Production Engine
              </span>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-4 text-xs font-mono">
              <div>
                <span className="text-zinc-500 block text-[11px]">Brand Name:</span>
                <span className="text-zinc-100 font-semibold">{settings.telegram_bot_name || "White Label Trading Bot"}</span>
              </div>
              <div>
                <span className="text-zinc-500 block text-[11px]">Direct Support Handle:</span>
                <span className="text-zinc-100">@{settings.support_telegram_username || "Loki2714"}</span>
              </div>
              <div>
                <span className="text-zinc-500 block text-[11px]">Admin Alert Forwarding:</span>
                <span className={settings.admin_telegram_chat_id ? "text-emerald-400 font-semibold" : "text-amber-400"}>
                  {settings.admin_telegram_chat_id ? `Active (ID: ${settings.admin_telegram_chat_id})` : "Not Configured"}
                </span>
              </div>
              <div>
                <span className="text-zinc-500 block text-[11px]">Automated Campaign Sequence:</span>
                <span className="text-zinc-300">2 Steps (Immediate Demo + 2m Pricing)</span>
              </div>
            </div>
          </div>

          <div className="pt-4 mt-4 border-t border-zinc-800/80 flex items-center justify-between">
            <span className="text-[11px] text-zinc-500 font-mono">
              White Label Trading Terminals: Web & Mobile + SuperAdmin Risk Back-Office
            </span>
            <button
              onClick={() => setActiveView("settings")}
              className="text-xs font-mono text-zinc-300 hover:text-zinc-100 flex items-center gap-1 cursor-pointer"
            >
              <span>Edit Settings</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        {/* Quick Demo Previews */}
        <div className="p-5 bg-zinc-900/60 border border-zinc-800 rounded flex flex-col justify-between">
          <div>
            <span className="text-xs font-mono uppercase tracking-wider text-zinc-400 block pb-3 border-b border-zinc-800">
              Live Product Demos
            </span>
            <div className="space-y-3 mt-4 text-xs font-mono">
              <a
                href="https://demo2-d.netlify.app"
                target="_blank"
                rel="noreferrer"
                className="flex items-center justify-between p-2.5 rounded bg-zinc-950/70 border border-zinc-800/80 hover:border-zinc-700 transition-colors"
              >
                <div>
                  <div className="font-semibold text-zinc-200">Terminal Demo 1</div>
                  <div className="text-[10px] text-zinc-500 truncate max-w-[180px]">demo2-d.netlify.app</div>
                </div>
                <ExternalLink className="w-3.5 h-3.5 text-zinc-400" />
              </a>
              <a
                href="https://demo1-d.netlify.app"
                target="_blank"
                rel="noreferrer"
                className="flex items-center justify-between p-2.5 rounded bg-zinc-950/70 border border-zinc-800/80 hover:border-zinc-700 transition-colors"
              >
                <div>
                  <div className="font-semibold text-zinc-200">Terminal Demo 2</div>
                  <div className="text-[10px] text-zinc-500 truncate max-w-[180px]">demo1-d.netlify.app</div>
                </div>
                <ExternalLink className="w-3.5 h-3.5 text-zinc-400" />
              </a>
            </div>
          </div>
          <p className="text-[10px] font-mono text-zinc-500 mt-3">
            Delivered automatically inside Telegram on Message 1 upon /start.
          </p>
        </div>
      </div>

      {/* 3. Recent Leads Table Preview */}
      <div className="p-5 bg-zinc-900/60 border border-zinc-800 rounded">
        <div className="flex items-center justify-between pb-3 border-b border-zinc-800">
          <div className="flex items-center gap-2">
            <span className="text-xs font-mono uppercase tracking-wider text-zinc-300 font-semibold">
              Recent Captured Leads
            </span>
            <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-zinc-800 text-zinc-400">
              {leads.length} leads in database
            </span>
          </div>
          <button
            onClick={() => setActiveView("leads")}
            className="text-xs font-mono text-zinc-400 hover:text-zinc-200 flex items-center gap-1 cursor-pointer"
          >
            <span>View All Leads</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>

        {leads.length === 0 ? (
          <div className="py-12 text-center text-zinc-500 font-mono text-xs">
            No leads captured yet. Send <b className="text-zinc-300">/start</b> to your bot on Telegram to capture your first lead!
          </div>
        ) : (
          <div className="mt-3 overflow-x-auto font-mono text-xs">
            <table className="w-full text-left">
              <thead className="text-[10px] uppercase text-zinc-500 border-b border-zinc-800/80">
                <tr>
                  <th className="py-2.5 px-3">ID</th>
                  <th className="py-2.5 px-3">Name</th>
                  <th className="py-2.5 px-3">Username</th>
                  <th className="py-2.5 px-3">Status</th>
                  <th className="py-2.5 px-3">Last Active</th>
                  <th className="py-2.5 px-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-800/50 text-zinc-300 text-xs">
                {leads.slice(0, 6).map((lead) => (
                  <tr key={lead.telegram_id} className="hover:bg-zinc-800/30 transition-colors">
                    <td className="py-2.5 px-3 text-zinc-400 font-mono">{lead.telegram_id}</td>
                    <td className="py-2.5 px-3 font-semibold text-zinc-100">{lead.full_name || lead.first_name}</td>
                    <td className="py-2.5 px-3">
                      {lead.username ? (
                        <a
                          href={`https://t.me/${lead.username}`}
                          target="_blank"
                          rel="noreferrer"
                          className="text-zinc-300 hover:underline hover:text-zinc-100"
                        >
                          @{lead.username}
                        </a>
                      ) : (
                        <span className="text-zinc-600">—</span>
                      )}
                    </td>
                    <td className="py-2.5 px-3">
                      {lead.is_opted_out ? (
                        <span className="px-2 py-0.5 rounded text-[10px] bg-rose-950/50 text-rose-400 border border-rose-800/50">
                          Opted Out
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded text-[10px] bg-emerald-950/50 text-emerald-400 border border-emerald-800/50">
                          Active
                        </span>
                      )}
                    </td>
                    <td className="py-2.5 px-3 text-zinc-500 text-[11px]">
                      {lead.last_active_at ? lead.last_active_at.replace("T", " ").substring(0, 16) : "—"}
                    </td>
                    <td className="py-2.5 px-3 text-right">
                      <button
                        onClick={() => onOpenChat(lead.telegram_id, lead.full_name || lead.first_name, lead.username)}
                        className="px-2.5 py-1 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-200 text-xs font-mono inline-flex items-center gap-1 cursor-pointer"
                      >
                        <MessageSquare className="w-3 h-3 text-zinc-400" />
                        <span>Chat</span>
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
