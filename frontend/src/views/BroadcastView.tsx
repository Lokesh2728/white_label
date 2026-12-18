import React, { useState, useRef } from "react";
import { Megaphone, Send, Paperclip, X, Users, User } from "lucide-react";
import { useApp } from "../context/AppContext";
import { apiRequest, API_BASE_URL } from "../services/api";

interface MediaPickerProps {
  mediaList: string[];
  setMediaList: React.Dispatch<React.SetStateAction<string[]>>;
  urlInput: string;
  setUrlInput: React.Dispatch<React.SetStateAction<string>>;
  isUploading: boolean;
  onUploadFiles: (files: FileList | null) => Promise<void>;
}

const MediaPickerBox: React.FC<MediaPickerProps> = ({
  mediaList,
  setMediaList,
  urlInput,
  setUrlInput,
  isUploading,
  onUploadFiles,
}) => {
  const fileRef = useRef<HTMLInputElement>(null);

  return (
    <div className="space-y-2">
      <label className="text-[11px] font-mono text-zinc-400 block">
        Media Attachment (Pick multiple files or paste URLs)
      </label>
      <div className="flex items-center gap-2">
        <input
          type="text"
          value={urlInput}
          onChange={(e) => setUrlInput(e.target.value)}
          placeholder="Optional image/video URLs (comma-separated)..."
          className="flex-1 bg-zinc-950 border border-zinc-800 rounded px-3 py-2 text-zinc-200 font-mono text-xs focus:outline-none focus:border-zinc-600"
        />
        <input
          ref={fileRef}
          type="file"
          multiple
          accept="image/*,video/*"
          className="hidden"
          onChange={(e) => {
            onUploadFiles(e.target.files);
            if (fileRef.current) fileRef.current.value = "";
          }}
        />
        <button
          type="button"
          onClick={() => fileRef.current?.click()}
          disabled={isUploading}
          className="px-3 py-2 bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-zinc-200 rounded font-mono text-xs flex items-center gap-1.5 transition-colors cursor-pointer disabled:opacity-50 shrink-0"
        >
          <Paperclip className={`w-3.5 h-3.5 ${isUploading ? "animate-spin" : ""}`} />
          <span>{isUploading ? "Uploading..." : "Pick Media"}</span>
        </button>
      </div>

      {mediaList.length > 0 && (
        <div className="flex flex-wrap gap-2 pt-1">
          {mediaList.map((url, idx) => {
            const fname = url.split("/").pop()?.replace(/^[a-f0-9]{8}_/, "") || "media";
            const isVideo = /\.(mp4|mov)$/i.test(url);
            return (
              <div
                key={idx}
                className="flex items-center gap-1.5 px-2 py-1 rounded bg-zinc-950 border border-zinc-800 text-zinc-200 text-[11px] font-mono"
              >
                {!isVideo && (
                  <img src={url} alt="" className="w-5 h-5 object-cover rounded bg-zinc-900" />
                )}
                <span className="max-w-[140px] truncate" title={url}>
                  {fname}
                </span>
                <button
                  type="button"
                  onClick={() => setMediaList((prev) => prev.filter((_, i) => i !== idx))}
                  className="p-0.5 text-zinc-400 hover:text-rose-400 cursor-pointer"
                >
                  <X className="w-3 h-3" />
                </button>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};

function mergeMedia(uploaded: string[], rawUrlText: string): string[] {
  const fromText = rawUrlText
    ? rawUrlText
        .split(/[\n,]+/)
        .map((s) => s.trim())
        .filter(Boolean)
    : [];
  return Array.from(new Set([...uploaded, ...fromText]));
}

export const BroadcastView: React.FC = () => {
  const { leads, leadStats, showToast } = useApp();

  // Broadcast state
  const [bcText, setBcText] = useState("");
  const [bcUrlInput, setBcUrlInput] = useState("");
  const [bcMedia, setBcMedia] = useState<string[]>([]);
  const [bcUploading, setBcUploading] = useState(false);
  const [bcSending, setBcSending] = useState(false);

  // Direct Message state
  const [dmChatId, setDmChatId] = useState("");
  const [dmText, setDmText] = useState("");
  const [dmUrlInput, setDmUrlInput] = useState("");
  const [dmMedia, setDmMedia] = useState<string[]>([]);
  const [dmUploading, setDmUploading] = useState(false);
  const [dmSending, setDmSending] = useState(false);

  const uploadFiles = async (
    files: FileList | null,
    setUploading: React.Dispatch<React.SetStateAction<boolean>>,
    setMedia: React.Dispatch<React.SetStateAction<string[]>>
  ) => {
    if (!files || files.length === 0) return;
    setUploading(true);
    const fd = new FormData();
    for (let i = 0; i < files.length; i++) {
      fd.append("files", files[i]);
    }
    try {
      const token = localStorage.getItem("admin_token") || "";
      const res = await fetch(`${API_BASE_URL}/api/upload`, {
        method: "POST",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: fd,
      });
      const data = await res.json();
      if (data && data.ok) {
        const urls: string[] = data.urls || [data.url];
        setMedia((prev) => Array.from(new Set([...prev, ...urls])));
        showToast(`Uploaded ${urls.length} media file(s)`, "success");
      } else {
        showToast(data?.error || "Failed to upload media", "error");
      }
    } catch (err: any) {
      showToast(err.message || "Upload error", "error");
    } finally {
      setUploading(false);
    }
  };

  const handleSendBroadcast = async (e: React.FormEvent) => {
    e.preventDefault();
    const combinedMedia = mergeMedia(bcMedia, bcUrlInput);
    if (!bcText.trim() && combinedMedia.length === 0) {
      showToast("Enter a broadcast message or attach media.", "error");
      return;
    }
    if (
      !window.confirm(
        `Broadcast this message${
          combinedMedia.length > 0 ? ` with ${combinedMedia.length} media item(s)` : ""
        } to ${leadStats.active} active lead(s)?`
      )
    ) {
      return;
    }

    setBcSending(true);
    try {
      const res = await apiRequest<{ ok: boolean; sent: number; failed: number }>(
        "/api/broadcast",
        "POST",
        {
          message: bcText.trim(),
          media_urls: combinedMedia,
        }
      );
      if (res && res.ok) {
        showToast(`Broadcast delivered to ${res.sent} lead(s) (${res.failed} skipped/failed)`, "success");
        setBcText("");
        setBcUrlInput("");
        setBcMedia([]);
      } else {
        showToast(res.error || "Broadcast failed", "error");
      }
    } finally {
      setBcSending(false);
    }
  };

  const handleSendDM = async (e: React.FormEvent) => {
    e.preventDefault();
    const combinedMedia = mergeMedia(dmMedia, dmUrlInput);
    if (!dmChatId.trim() || (!dmText.trim() && combinedMedia.length === 0)) {
      showToast("Target Telegram ID and message or media are required.", "error");
      return;
    }

    setDmSending(true);
    try {
      const res = await apiRequest("/api/send-message", "POST", {
        chat_id: dmChatId.trim(),
        text: dmText.trim(),
        media_urls: combinedMedia,
      });
      if (res && res.ok) {
        showToast("Direct message delivered!", "success");
        setDmText("");
        setDmUrlInput("");
        setDmMedia([]);
      } else {
        showToast(res.error || "Failed to send direct message", "error");
      }
    } finally {
      setDmSending(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-base font-semibold text-zinc-100 flex items-center gap-2">
            <Megaphone className="w-4 h-4 text-zinc-400" />
            <span>Broadcast & Direct Messages</span>
          </h2>
          <p className="text-[11px] font-mono text-zinc-500 mt-0.5">
            Send mass announcements to all active leads or target a single lead with text & multi-image albums.
          </p>
        </div>
        <div className="flex items-center gap-2 px-3 py-1.5 rounded bg-zinc-900 border border-zinc-800 text-xs font-mono text-zinc-300">
          <Users className="w-3.5 h-3.5 text-emerald-400" />
          <span>Active Recipients:</span>
          <span className="font-bold text-zinc-100">{leadStats.active}</span>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Broadcast to All Active Leads */}
        <form
          onSubmit={handleSendBroadcast}
          className="bg-zinc-900 border border-zinc-800 rounded-md p-5 flex flex-col gap-4"
        >
          <div className="flex items-center justify-between border-b border-zinc-800 pb-3">
            <div className="flex items-center gap-2">
              <Megaphone className="w-4 h-4 text-zinc-200" />
              <h3 className="text-sm font-semibold text-zinc-100">Broadcast to All Active Leads</h3>
            </div>
            <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-zinc-950 border border-zinc-800 text-zinc-400">
              {leadStats.active} active
            </span>
          </div>

          <div>
            <label className="text-[11px] font-mono text-zinc-400 block mb-1">
              Broadcast Message (HTML formatted)
            </label>
            <textarea
              rows={6}
              value={bcText}
              onChange={(e) => setBcText(e.target.value)}
              placeholder="Write your announcement here... Supports <b>bold</b>, <i>italic</i>, <a href='...'>links</a>"
              className="w-full bg-zinc-950 border border-zinc-800 rounded p-3 text-zinc-200 font-mono text-xs focus:outline-none focus:border-zinc-600 leading-relaxed"
            />
          </div>

          <MediaPickerBox
            mediaList={bcMedia}
            setMediaList={setBcMedia}
            urlInput={bcUrlInput}
            setUrlInput={setBcUrlInput}
            isUploading={bcUploading}
            onUploadFiles={(files) => uploadFiles(files, setBcUploading, setBcMedia)}
          />

          <button
            type="submit"
            disabled={bcSending || bcUploading}
            className="mt-auto w-full py-2.5 bg-zinc-100 hover:bg-zinc-200 text-zinc-950 font-mono text-xs font-semibold rounded flex items-center justify-center gap-2 transition-colors cursor-pointer disabled:opacity-50"
          >
            <Megaphone className="w-3.5 h-3.5" />
            <span>{bcSending ? "Broadcasting..." : `Broadcast to ${leadStats.active} Active Leads`}</span>
          </button>
        </form>

        {/* Direct Message to Single Lead */}
        <form
          onSubmit={handleSendDM}
          className="bg-zinc-900 border border-zinc-800 rounded-md p-5 flex flex-col gap-4"
        >
          <div className="flex items-center justify-between border-b border-zinc-800 pb-3">
            <div className="flex items-center gap-2">
              <User className="w-4 h-4 text-zinc-200" />
              <h3 className="text-sm font-semibold text-zinc-100">Direct Message to a Lead</h3>
            </div>
            <span className="text-[10px] font-mono text-zinc-500">Single Target</span>
          </div>

          <div className="space-y-2">
            <label className="text-[11px] font-mono text-zinc-400 block">
              Select Lead or Enter Telegram Chat ID
            </label>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <select
                value={dmChatId}
                onChange={(e) => setDmChatId(e.target.value)}
                className="bg-zinc-950 border border-zinc-800 rounded px-2.5 py-2 text-zinc-200 font-mono text-xs focus:outline-none focus:border-zinc-600"
              >
                <option value="">-- Pick a captured lead --</option>
                {leads
                  .filter((l) => !l.is_opted_out)
                  .map((l) => (
                    <option key={l.telegram_id} value={String(l.chat_id || l.telegram_id)}>
                      {l.full_name || l.first_name} {l.username ? `(@${l.username})` : ""} • {l.telegram_id}
                    </option>
                  ))}
              </select>
              <input
                type="text"
                value={dmChatId}
                onChange={(e) => setDmChatId(e.target.value)}
                placeholder="Or enter Telegram ID..."
                className="bg-zinc-950 border border-zinc-800 rounded px-3 py-2 text-zinc-200 font-mono text-xs focus:outline-none focus:border-zinc-600"
              />
            </div>
          </div>

          <div>
            <label className="text-[11px] font-mono text-zinc-400 block mb-1">
              Message Text (HTML formatted)
            </label>
            <textarea
              rows={4}
              value={dmText}
              onChange={(e) => setDmText(e.target.value)}
              placeholder="Write your direct message here..."
              className="w-full bg-zinc-950 border border-zinc-800 rounded p-3 text-zinc-200 font-mono text-xs focus:outline-none focus:border-zinc-600 leading-relaxed"
            />
          </div>

          <MediaPickerBox
            mediaList={dmMedia}
            setMediaList={setDmMedia}
            urlInput={dmUrlInput}
            setUrlInput={setDmUrlInput}
            isUploading={dmUploading}
            onUploadFiles={(files) => uploadFiles(files, setDmUploading, setDmMedia)}
          />

          <button
            type="submit"
            disabled={dmSending || dmUploading}
            className="mt-auto w-full py-2.5 bg-zinc-800 hover:bg-zinc-700 border border-zinc-700 text-zinc-100 font-mono text-xs font-semibold rounded flex items-center justify-center gap-2 transition-colors cursor-pointer disabled:opacity-50"
          >
            <Send className="w-3.5 h-3.5" />
            <span>{dmSending ? "Sending..." : "Send Direct Message"}</span>
          </button>
        </form>
      </div>
    </div>
  );
};
