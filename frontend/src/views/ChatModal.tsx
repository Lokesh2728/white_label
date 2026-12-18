import React, { useState, useEffect, useRef } from "react";
import { Send, RefreshCw, ExternalLink, Bot, User, Clock, Paperclip, X, Image as ImageIcon } from "lucide-react";
import { Modal } from "../components/common/Modal";
import { ChatMessageItem } from "../types";
import { apiRequest, API_BASE_URL } from "../services/api";

interface ChatModalProps {
  isOpen: boolean;
  onClose: () => void;
  leadId: number | null;
  leadName: string;
  username: string | null;
}

export const ChatModal: React.FC<ChatModalProps> = ({
  isOpen,
  onClose,
  leadId,
  leadName,
  username,
}) => {
  const [messages, setMessages] = useState<ChatMessageItem[]>([]);
  const [inputText, setInputText] = useState("");
  const [attachedMedia, setAttachedMedia] = useState<string[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [isSending, setIsSending] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const fetchChat = async (silent = false) => {
    if (!leadId) return;
    if (!silent) setIsLoading(true);
    try {
      const res = await apiRequest<{ ok: boolean; messages: ChatMessageItem[] }>(
        `/api/leads/${leadId}/chat`
      );
      if (res && res.ok && Array.isArray(res.messages)) {
        setMessages(res.messages);
      }
    } finally {
      if (!silent) setIsLoading(false);
    }
  };

  useEffect(() => {
    if (isOpen && leadId) {
      setAttachedMedia([]);
      fetchChat();
      const interval = setInterval(() => {
        fetchChat(true);
      }, 3500);
      return () => clearInterval(interval);
    }
  }, [isOpen, leadId]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files || files.length === 0) return;

    setIsUploading(true);
    const formData = new FormData();
    for (let i = 0; i < files.length; i++) {
      formData.append("files", files[i]);
    }

    try {
      const token = localStorage.getItem("admin_token") || "";
      const res = await fetch(`${API_BASE_URL}/api/upload`, {
        method: "POST",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: formData,
      });
      const data = await res.json();
      if (data && data.ok) {
        const newUrls: string[] = data.urls || [data.url];
        setAttachedMedia((prev) => [...prev, ...newUrls]);
      } else {
        alert("Upload failed: " + (data?.error || "Unknown error"));
      }
    } catch (err: any) {
      alert("Upload error: " + err.message);
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const removeMedia = (index: number) => {
    setAttachedMedia((prev) => prev.filter((_, i) => i !== index));
  };

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!leadId || (!inputText.trim() && attachedMedia.length === 0) || isSending) return;

    setIsSending(true);
    const textToSend = inputText.trim();
    try {
      const res = await apiRequest(`/api/leads/${leadId}/chat`, "POST", {
        text: textToSend,
        media_urls: attachedMedia,
      });
      if (res && res.ok) {
        setInputText("");
        setAttachedMedia([]);
        await fetchChat(true);
      } else {
        alert("Failed to deliver reply: " + (res.error || "Unknown error"));
      }
    } finally {
      setIsSending(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={`Live Chat • ${leadName} (ID: ${leadId})`}
      maxWidth="max-w-2xl"
    >
      <div className="flex flex-col h-[520px] -m-5">
        {/* Header Bar */}
        <div className="px-5 py-2.5 bg-zinc-950/60 border-b border-zinc-800 flex items-center justify-between font-mono text-xs">
          <div className="flex items-center gap-2 text-zinc-400">
            <span>ID: <code className="text-zinc-200">{leadId}</code></span>
            {username && (
              <>
                <span>•</span>
                <a
                  href={`https://t.me/${username}`}
                  target="_blank"
                  rel="noreferrer"
                  className="text-zinc-300 hover:text-zinc-100 hover:underline flex items-center gap-1"
                >
                  @{username}
                  <ExternalLink className="w-3 h-3 text-zinc-500" />
                </a>
              </>
            )}
          </div>
          <button
            onClick={() => fetchChat(false)}
            className="p-1 rounded hover:bg-zinc-800 text-zinc-400 hover:text-zinc-200 transition-colors"
            title="Refresh messages"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? "animate-spin" : ""}`} />
          </button>
        </div>

        {/* Message Thread */}
        <div className="flex-1 overflow-y-auto p-4 space-y-3 bg-zinc-950/90 font-mono text-xs">
          {isLoading && messages.length === 0 ? (
            <div className="py-20 text-center text-zinc-500 font-mono text-xs">
              Loading conversation history...
            </div>
          ) : messages.length === 0 ? (
            <div className="py-20 text-center text-zinc-500 space-y-2">
              <p>No messages recorded yet for this lead.</p>
              <p className="text-[11px] text-zinc-600">
                When this lead replies to the bot on Telegram, their messages will appear here instantly!
              </p>
            </div>
          ) : (
            messages.map((m) => {
              if (m.sender === "user") {
                return (
                  <div key={m.id} className="flex flex-col items-start">
                    <div className="max-w-[85%] p-3 rounded bg-zinc-900 border border-zinc-800 text-zinc-100 shadow-sm">
                      <div className="text-[10px] text-zinc-400 mb-1 flex items-center gap-1">
                        <User className="w-3 h-3 text-zinc-400" />
                        <span>{leadName}</span>
                      </div>
                      <div className="font-sans text-xs whitespace-pre-wrap leading-relaxed">{m.text}</div>
                      <div className="text-right text-[10px] text-zinc-500 mt-1.5">{m.time}</div>
                    </div>
                  </div>
                );
              } else if (m.sender === "admin") {
                return (
                  <div key={m.id} className="flex flex-col items-end">
                    <div className="max-w-[85%] p-3 rounded bg-zinc-100 text-zinc-950 font-medium shadow-sm">
                      <div className="text-[10px] text-zinc-600 mb-1 flex items-center gap-1">
                        <Bot className="w-3 h-3 text-zinc-700" />
                        <span>You (Admin)</span>
                      </div>
                      <div className="font-sans text-xs whitespace-pre-wrap leading-relaxed">{m.text}</div>
                      <div className="text-right text-[10px] text-zinc-500 mt-1.5">{m.time}</div>
                    </div>
                  </div>
                );
              } else {
                return (
                  <div key={m.id} className="text-center my-1.5">
                    <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded text-[10px] font-mono bg-zinc-900 border border-zinc-800/80 text-zinc-500">
                      <Clock className="w-3 h-3 text-zinc-600" />
                      <span>{m.text}</span>
                      <span className="text-zinc-600">({m.time})</span>
                    </span>
                  </div>
                );
              }
            })
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Attachment Preview Tray */}
        {attachedMedia.length > 0 && (
          <div className="px-3 py-2 bg-zinc-950/80 border-t border-zinc-800 flex flex-wrap gap-2 items-center">
            {attachedMedia.map((url, idx) => {
              const fname = url.split("/").pop()?.replace(/^[a-f0-9]{8}_/, "") || "file";
              return (
                <div
                  key={idx}
                  className="flex items-center gap-1.5 px-2 py-1 rounded bg-zinc-900 border border-zinc-800 text-zinc-200 text-[10px] font-mono"
                >
                  <img src={url} alt="" className="w-5 h-5 object-cover rounded bg-zinc-950" />
                  <span className="max-w-[120px] truncate" title={fname}>{fname}</span>
                  <button
                    type="button"
                    onClick={() => removeMedia(idx)}
                    className="p-0.5 hover:text-red-400 text-zinc-400 cursor-pointer"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </div>
              );
            })}
          </div>
        )}

        {/* Reply Input Bar */}
        <form onSubmit={handleSend} className="p-3 bg-zinc-950 border-t border-zinc-800 flex items-center gap-2">
          <input
            type="file"
            ref={fileInputRef}
            multiple
            accept="image/*,video/*"
            onChange={handleFileUpload}
            className="hidden"
          />
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={isUploading}
            className="p-2 rounded bg-zinc-900 hover:bg-zinc-800 text-zinc-400 hover:text-zinc-200 border border-zinc-800 transition-colors cursor-pointer"
            title="Attach local media (multiple allowed)"
          >
            <Paperclip className={`w-3.5 h-3.5 ${isUploading ? "animate-spin text-zinc-100" : ""}`} />
          </button>
          <input
            type="text"
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            placeholder={isUploading ? "Uploading attachment..." : "Type a reply or attach photos/videos..."}
            className="flex-1 bg-zinc-900 border border-zinc-800 text-zinc-100 text-xs rounded px-3 py-2 focus:outline-none focus:border-zinc-600 font-sans"
            autoFocus
          />
          <button
            type="submit"
            disabled={(!inputText.trim() && attachedMedia.length === 0) || isSending || isUploading}
            className="px-4 py-2 bg-zinc-100 text-zinc-950 hover:bg-zinc-200 font-mono text-xs font-semibold rounded flex items-center gap-1.5 transition-colors disabled:opacity-50 cursor-pointer"
          >
            <Send className="w-3.5 h-3.5" />
            <span>{isSending ? "Sending..." : "Send"}</span>
          </button>
        </form>
      </div>
    </Modal>
  );
};
