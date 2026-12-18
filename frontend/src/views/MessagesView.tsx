import React, { useState, useEffect } from "react";
import { MessageSquareText, Save, RotateCcw, Clock, Check, Paperclip } from "lucide-react";
import { CampaignMessage } from "../types";
import { apiRequest, API_BASE_URL } from "../services/api";
import { useApp } from "../context/AppContext";

export const MessagesView: React.FC = () => {
  const { showToast } = useApp();
  const [messages, setMessages] = useState<CampaignMessage[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [editingMessage, setEditingMessage] = useState<CampaignMessage | null>(null);
  const [isSaving, setIsSaving] = useState(false);

  const fetchMessages = async () => {
    setIsLoading(true);
    try {
      const res = await apiRequest<CampaignMessage[]>("/api/campaign/messages");
      if (Array.isArray(res)) {
        setMessages(res);
      }
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchMessages();
  }, []);

  const handleSave = async (msg: CampaignMessage) => {
    setIsSaving(true);
    try {
      const res = await apiRequest(`/api/campaign/messages/${msg.id}`, "POST", {
        title: msg.title,
        message_text: msg.message_text,
        delay_minutes: msg.delay_minutes,
      });
      if (res && res.ok) {
        showToast(`Step #${msg.step_number} updated`, "success");
        setEditingMessage(null);
        fetchMessages();
      } else {
        alert("Failed to save: " + (res.error || "Unknown error"));
      }
    } finally {
      setIsSaving(false);
    }
  };

  const handleReset = async () => {
    if (!confirm("Are you sure you want to reset all sequence messages back to the default White Label trading flow?")) return;
    const res = await apiRequest("/api/messages/reset", "POST");
    if (res && res.ok) {
      showToast("Reset to default White Label sequence", "info");
      fetchMessages();
    } else {
      alert("Failed to reset: " + (res.error || "Unknown error"));
    }
  };

  return (
    <div className="space-y-6">
      {/* Header Info Bar */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 p-4 bg-zinc-900/60 border border-zinc-800 rounded">
        <div>
          <h2 className="text-xs font-mono uppercase tracking-wider text-zinc-200 font-semibold flex items-center gap-2">
            <MessageSquareText className="w-4 h-4 text-zinc-400" />
            <span>Onboarding & Campaign Sequences</span>
          </h2>
          <p className="text-[11px] font-mono text-zinc-500 mt-0.5">
            Step 1 delivers immediately on <b>/start</b>. Step 2 delivers <b>after 2 minutes</b>. Edit copy, timing, or reset.
          </p>
        </div>
        <button
          onClick={handleReset}
          className="px-3 py-1.5 bg-zinc-900 hover:bg-zinc-800 text-zinc-400 hover:text-zinc-200 border border-zinc-800 text-xs font-mono rounded flex items-center gap-1.5 transition-colors cursor-pointer"
        >
          <RotateCcw className="w-3.5 h-3.5" />
          <span>Reset Default Spec</span>
        </button>
      </div>

      {/* Messages List */}
      <div className="space-y-4">
        {isLoading ? (
          <div className="py-20 text-center text-zinc-500 font-mono text-xs">
            Loading campaign messages...
          </div>
        ) : messages.length === 0 ? (
          <div className="py-20 text-center text-zinc-500 font-mono text-xs">
            No messages configured.
          </div>
        ) : (
          messages.map((msg) => {
            const isEditing = editingMessage?.id === msg.id;
            const current = isEditing ? editingMessage : msg;

            return (
              <div
                key={msg.id}
                className="p-5 bg-zinc-900/60 border border-zinc-800 rounded hover:border-zinc-700/80 transition-colors space-y-3"
              >
                {/* Step Top Bar */}
                <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-zinc-800">
                  <div className="flex items-center gap-2.5">
                    <span className="w-6 h-6 rounded bg-zinc-800 text-zinc-200 border border-zinc-700/60 flex items-center justify-center font-mono font-bold text-xs">
                      #{msg.step_number}
                    </span>
                    <span className="font-mono text-xs font-semibold text-zinc-100">
                      {msg.title || `Campaign Step #${msg.step_number}`}
                    </span>
                  </div>

                  <div className="flex items-center gap-2 font-mono text-xs">
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-zinc-950 border border-zinc-800 text-zinc-400 text-[10px]">
                      <Clock className="w-3 h-3 text-zinc-500" />
                      {msg.delay_minutes === 0 ? "Immediate on /start" : `Delivers after ${msg.delay_minutes} min`}
                    </span>
                    {!isEditing ? (
                      <button
                        onClick={() => setEditingMessage({ ...msg })}
                        className="px-2.5 py-1 bg-zinc-800 hover:bg-zinc-700 text-zinc-200 text-xs rounded transition-colors cursor-pointer"
                      >
                        Edit Step
                      </button>
                    ) : (
                      <div className="flex items-center gap-1.5">
                        <button
                          onClick={() => setEditingMessage(null)}
                          className="px-2.5 py-1 bg-zinc-800 hover:bg-zinc-700 text-zinc-300 text-xs rounded"
                        >
                          Cancel
                        </button>
                        <button
                          onClick={() => handleSave(current)}
                          disabled={isSaving}
                          className="px-3 py-1 bg-zinc-100 hover:bg-zinc-200 text-zinc-950 font-semibold text-xs rounded flex items-center gap-1"
                        >
                          <Save className="w-3 h-3" />
                          <span>{isSaving ? "Saving..." : "Save"}</span>
                        </button>
                      </div>
                    )}
                  </div>
                </div>

                {/* Edit Form or Read-only Display */}
                {isEditing ? (
                  <div className="space-y-3 pt-1 font-mono text-xs">
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <div>
                        <label className="text-[10px] text-zinc-500 block mb-1">Step Title</label>
                        <input
                          type="text"
                          value={current.title}
                          onChange={(e) =>
                            setEditingMessage({ ...current, title: e.target.value })
                          }
                          className="w-full bg-zinc-950 border border-zinc-800 rounded px-3 py-1.5 text-zinc-200 focus:outline-none focus:border-zinc-600"
                        />
                      </div>
                      <div>
                        <label className="text-[10px] text-zinc-500 block mb-1">Delay (Minutes)</label>
                        <input
                          type="number"
                          min={0}
                          value={current.delay_minutes}
                          onChange={(e) =>
                            setEditingMessage({
                              ...current,
                              delay_minutes: parseInt(e.target.value) || 0,
                            })
                          }
                          className="w-full bg-zinc-950 border border-zinc-800 rounded px-3 py-1.5 text-zinc-200 focus:outline-none focus:border-zinc-600"
                        />
                      </div>
                    </div>
                    <div>
                      <label className="text-[10px] text-zinc-500 block mb-1">
                        Message Content (HTML Allowed: &lt;b&gt;, &lt;i&gt;, &lt;code&gt;, &lt;a&gt;)
                      </label>
                      <textarea
                        rows={7}
                        value={current.message_text}
                        onChange={(e) =>
                          setEditingMessage({ ...current, message_text: e.target.value })
                        }
                        className="w-full bg-zinc-950 border border-zinc-800 rounded p-3 text-zinc-200 font-mono text-xs focus:outline-none focus:border-zinc-600 leading-relaxed"
                      />
                    </div>
                    <div>
                      <label className="text-[10px] text-zinc-500 block mb-1">
                        Media Attachment (Pick files or paste URLs)
                      </label>
                      <div className="flex items-center gap-2">
                        <input
                          type="text"
                          value={current.media_urls || ""}
                          onChange={(e) =>
                            setEditingMessage({ ...current, media_urls: e.target.value })
                          }
                          placeholder="Optional image/video URL or select from computer..."
                          className="flex-1 bg-zinc-950 border border-zinc-800 rounded px-3 py-1.5 text-zinc-200 focus:outline-none focus:border-zinc-600 font-mono text-xs"
                        />
                        <label className="px-3 py-1.5 bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 rounded text-zinc-300 hover:text-zinc-100 flex items-center gap-1.5 cursor-pointer text-xs font-mono">
                          <Paperclip className="w-3.5 h-3.5" />
                          <span>Browse</span>
                          <input
                            type="file"
                            multiple
                            accept="image/*,video/*"
                            className="hidden"
                            onChange={async (e) => {
                              const files = e.target.files;
                              if (!files || files.length === 0) return;
                              const fd = new FormData();
                              for (let i = 0; i < files.length; i++) fd.append("files", files[i]);
                              try {
                                const token = localStorage.getItem("admin_token") || "";
                                const res = await fetch(`${API_BASE_URL}/api/upload`, {
                                  method: "POST",
                                  headers: token ? { Authorization: `Bearer ${token}` } : {},
                                  body: fd,
                                });
                                const data = await res.json();
                                if (data && data.ok) {
                                  const newUrls = data.urls || [data.url];
                                  const existing = current.media_urls
                                    ? current.media_urls.split(/[\n,]+/).map((s: string) => s.trim()).filter(Boolean)
                                    : [];
                                  const combined = Array.from(new Set([...existing, ...newUrls])).join(", ");
                                  setEditingMessage({ ...current, media_urls: combined, media_type: "photo" });
                                }
                              } catch (err: any) {
                                alert("Upload error: " + err.message);
                              }
                            }}
                          />
                        </label>
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="p-3 bg-zinc-950/80 rounded border border-zinc-800/80 text-zinc-300 font-mono text-xs whitespace-pre-wrap leading-relaxed max-h-56 overflow-y-auto">
                    {msg.message_text}
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};
