import React, { useState, useEffect } from "react";
import { Settings, Save, ShieldCheck, Send, Cloud, Trash2 } from "lucide-react";
import { useApp } from "../context/AppContext";
import { apiRequest } from "../services/api";

export const SettingsView: React.FC = () => {
  const { settings, showToast, refreshAll } = useApp();

  const [supportUsername, setSupportUsername] = useState(settings.support_telegram_username || "Loki2714");
  const [botName, setBotName] = useState(settings.telegram_bot_name || "White Label Trading Bot");
  const [adminChatId, setAdminChatId] = useState(settings.admin_telegram_chat_id || "");
  const [isSavingGlobal, setIsSavingGlobal] = useState(false);

  // Bot Profile & Bio state
  const [botDescription, setBotDescription] = useState("");
  const [botShortDescription, setBotShortDescription] = useState("");
  const [isSyncingProfile, setIsSyncingProfile] = useState(false);

  // Password state
  const [curPassword, setCurPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [isUpdatingPwd, setIsUpdatingPwd] = useState(false);

  useEffect(() => {
    setSupportUsername(settings.support_telegram_username || "Loki2714");
    setBotName(settings.telegram_bot_name || "White Label Trading Bot");
    setAdminChatId(settings.admin_telegram_chat_id || "");
  }, [settings]);

  useEffect(() => {
    const fetchProfile = async () => {
      const res = await apiRequest<{ ok: boolean; description?: string; short_description?: string }>("/api/bot-profile");
      if (res && res.ok) {
        if (res.description) setBotDescription(res.description);
        if (res.short_description) setBotShortDescription(res.short_description);
      }
    };
    fetchProfile();
  }, []);

  const handleSaveGlobal = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSavingGlobal(true);
    try {
      const res = await apiRequest("/api/settings", "POST", {
        support_telegram_username: supportUsername.replace("@", "").trim(),
        telegram_bot_name: botName.trim(),
        admin_telegram_chat_id: adminChatId.trim(),
      });
      if (res && res.ok) {
        showToast("Global settings saved", "success");
        refreshAll();
      } else {
        alert("Failed to save settings: " + (res.error || "Unknown error"));
      }
    } finally {
      setIsSavingGlobal(false);
    }
  };

  const handleSyncBotProfile = async () => {
    setIsSyncingProfile(true);
    try {
      const res = await apiRequest("/api/bot-profile", "POST", {
        description: botDescription.trim(),
        short_description: botShortDescription.trim(),
        sync_telegram: true,
      });
      if (res && res.ok) {
        showToast("Synced description to Telegram Bot API", "success");
      } else {
        alert("Failed to sync with Telegram: " + (res.error || "Unknown error"));
      }
    } finally {
      setIsSyncingProfile(false);
    }
  };

  const handleClearBotProfile = async () => {
    if (!confirm("Remove the welcome description and bio from Telegram?")) return;
    const res = await apiRequest("/api/bot-profile", "DELETE");
    if (res && res.ok) {
      setBotDescription("");
      setBotShortDescription("");
      showToast("Cleared profile from Telegram", "info");
    } else {
      alert("Failed to clear: " + (res.error || "Unknown error"));
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!curPassword || !newPassword) return;
    if (newPassword !== confirmPassword) {
      alert("New passwords do not match.");
      return;
    }
    setIsUpdatingPwd(true);
    try {
      const res = await apiRequest("/api/auth/change-password", "POST", {
        current_password: curPassword,
        new_password: newPassword,
      });
      if (res && res.ok) {
        showToast("Password updated successfully", "success");
        setCurPassword("");
        setNewPassword("");
        setConfirmPassword("");
      } else {
        alert("Password update failed: " + (res.error || "Unknown error"));
      }
    } finally {
      setIsUpdatingPwd(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* 1. Global Platform & Notification Settings */}
      <div className="p-5 bg-zinc-900/60 border border-zinc-800 rounded space-y-4">
        <div className="pb-3 border-b border-zinc-800 flex items-center justify-between">
          <div>
            <h3 className="text-xs font-mono uppercase tracking-wider text-zinc-200 font-semibold flex items-center gap-2">
              <Settings className="w-4 h-4 text-zinc-400" />
              <span>Global Bot & Notification Forwarding</span>
            </h3>
            <p className="text-[11px] font-mono text-zinc-500 mt-0.5">
              Control the support target username and configure real-time alert forwarding when leads reply.
            </p>
          </div>
        </div>

        <form onSubmit={handleSaveGlobal} className="grid grid-cols-1 md:grid-cols-3 gap-4 font-mono text-xs">
          <div>
            <label className="text-[10px] text-zinc-500 block mb-1">Support Telegram Username</label>
            <div className="flex items-center">
              <span className="px-2.5 py-1.5 bg-zinc-900 border border-r-0 border-zinc-800 text-zinc-400 rounded-l">@</span>
              <input
                type="text"
                value={supportUsername}
                onChange={(e) => setSupportUsername(e.target.value)}
                placeholder="Loki2714"
                className="w-full bg-zinc-950 border border-zinc-800 rounded-r px-3 py-1.5 text-zinc-200 focus:outline-none focus:border-zinc-600"
              />
            </div>
            <p className="text-[10px] text-zinc-600 mt-1">Replaces &#123;support_username&#125; in all message links.</p>
          </div>

          <div>
            <label className="text-[10px] text-zinc-500 block mb-1">Bot Brand Display Name</label>
            <input
              type="text"
              value={botName}
              onChange={(e) => setBotName(e.target.value)}
              placeholder="White Label Trading Bot"
              className="w-full bg-zinc-950 border border-zinc-800 rounded px-3 py-1.5 text-zinc-200 focus:outline-none focus:border-zinc-600"
            />
            <p className="text-[10px] text-zinc-600 mt-1">Brand title displayed across platform.</p>
          </div>

          <div>
            <label className="text-[10px] text-zinc-500 block mb-1">Admin Telegram Chat ID</label>
            <input
              type="text"
              value={adminChatId}
              onChange={(e) => setAdminChatId(e.target.value)}
              placeholder="e.g. 123456789"
              className="w-full bg-zinc-950 border border-zinc-800 rounded px-3 py-1.5 text-zinc-200 focus:outline-none focus:border-zinc-600"
            />
            <p className="text-[10px] text-zinc-500 mt-1">
              💡 Send <code className="text-zinc-300">/id</code> to the bot on Telegram to get your ID. All user replies will be forwarded straight to you!
            </p>
          </div>

          <div className="md:col-span-3 flex justify-end pt-2 border-t border-zinc-800/80">
            <button
              type="submit"
              disabled={isSavingGlobal}
              className="px-4 py-1.5 bg-zinc-100 hover:bg-zinc-200 text-zinc-950 font-semibold rounded text-xs flex items-center gap-1.5 cursor-pointer"
            >
              <Save className="w-3.5 h-3.5" />
              <span>{isSavingGlobal ? "Saving..." : "Save Global Settings"}</span>
            </button>
          </div>
        </form>
      </div>

      {/* 2. Telegram Bot Welcome Screen & Profile Bio */}
      <div className="p-5 bg-zinc-900/60 border border-zinc-800 rounded space-y-4">
        <div className="pb-3 border-b border-zinc-800 flex items-center justify-between">
          <div>
            <h3 className="text-xs font-mono uppercase tracking-wider text-zinc-200 font-semibold flex items-center gap-2">
              <Cloud className="w-4 h-4 text-zinc-400" />
              <span>Telegram Bot Welcome Screen & Bio (API Sync)</span>
            </h3>
            <p className="text-[11px] font-mono text-zinc-500 mt-0.5">
              Shown directly inside Telegram before users tap the blue <b>START</b> button.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 font-mono text-xs">
          <div>
            <div className="flex justify-between items-center mb-1">
              <label className="text-[10px] text-zinc-500">Welcome Screen Intro (Max 512 chars)</label>
              <span className="text-[10px] text-zinc-500">{botDescription.length} / 512</span>
            </div>
            <textarea
              rows={5}
              maxLength={512}
              value={botDescription}
              onChange={(e) => setBotDescription(e.target.value)}
              placeholder="What can this bot do? Shown on clean start screen..."
              className="w-full bg-zinc-950 border border-zinc-800 rounded p-3 text-zinc-200 text-xs focus:outline-none focus:border-zinc-600 font-sans leading-relaxed"
            />
          </div>

          <div>
            <div className="flex justify-between items-center mb-1">
              <label className="text-[10px] text-zinc-500">Short Bio ("About", Max 120 chars)</label>
              <span className="text-[10px] text-zinc-500">{botShortDescription.length} / 120</span>
            </div>
            <input
              type="text"
              maxLength={120}
              value={botShortDescription}
              onChange={(e) => setBotShortDescription(e.target.value)}
              placeholder="Short bio for bot profile card..."
              className="w-full bg-zinc-950 border border-zinc-800 rounded px-3 py-2 text-zinc-200 text-xs focus:outline-none focus:border-zinc-600 font-sans mb-3"
            />

            <div className="flex items-center gap-2 mt-4">
              <button
                onClick={handleSyncBotProfile}
                disabled={isSyncingProfile}
                className="flex-1 px-4 py-2 bg-zinc-100 hover:bg-zinc-200 text-zinc-950 font-semibold text-xs rounded flex items-center justify-center gap-1.5 transition-colors cursor-pointer"
              >
                <Cloud className="w-3.5 h-3.5" />
                <span>{isSyncingProfile ? "Syncing..." : "Save & Sync to Telegram"}</span>
              </button>
              <button
                onClick={handleClearBotProfile}
                className="px-3 py-2 bg-zinc-900 hover:bg-rose-950/60 text-zinc-400 hover:text-rose-300 border border-zinc-800 rounded text-xs flex items-center gap-1 cursor-pointer"
                title="Clear welcome description from Telegram"
              >
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* 3. Administrator Password */}
      <div className="p-5 bg-zinc-900/60 border border-zinc-800 rounded space-y-4">
        <div className="pb-3 border-b border-zinc-800">
          <h3 className="text-xs font-mono uppercase tracking-wider text-zinc-200 font-semibold flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-zinc-400" />
            <span>Administrator Security</span>
          </h3>
          <p className="text-[11px] font-mono text-zinc-500 mt-0.5">
            Update your administrator dashboard login password.
          </p>
        </div>

        <form onSubmit={handleChangePassword} className="grid grid-cols-1 sm:grid-cols-3 gap-3 font-mono text-xs">
          <div>
            <label className="text-[10px] text-zinc-500 block mb-1">Current Password</label>
            <input
              type="password"
              value={curPassword}
              onChange={(e) => setCurPassword(e.target.value)}
              className="w-full bg-zinc-950 border border-zinc-800 rounded px-3 py-1.5 text-zinc-200 focus:outline-none focus:border-zinc-600"
            />
          </div>
          <div>
            <label className="text-[10px] text-zinc-500 block mb-1">New Password</label>
            <input
              type="password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="w-full bg-zinc-950 border border-zinc-800 rounded px-3 py-1.5 text-zinc-200 focus:outline-none focus:border-zinc-600"
            />
          </div>
          <div>
            <label className="text-[10px] text-zinc-500 block mb-1">Confirm New Password</label>
            <input
              type="password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              className="w-full bg-zinc-950 border border-zinc-800 rounded px-3 py-1.5 text-zinc-200 focus:outline-none focus:border-zinc-600"
            />
          </div>
          <div className="sm:col-span-3 flex justify-end">
            <button
              type="submit"
              disabled={isUpdatingPwd || !newPassword}
              className="px-4 py-1.5 bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-zinc-200 font-semibold rounded text-xs"
            >
              {isUpdatingPwd ? "Updating..." : "Update Password"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
