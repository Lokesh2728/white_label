import React, { useState, useEffect } from "react";
import { Menu, Plus, Trash2, Edit2, Check, ExternalLink } from "lucide-react";
import { MenuButton } from "../types";
import { apiRequest } from "../services/api";
import { useApp } from "../context/AppContext";
import { Modal } from "../components/common/Modal";

export const ButtonsView: React.FC = () => {
  const { showToast } = useApp();
  const [buttons, setButtons] = useState<MenuButton[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [editingBtn, setEditingBtn] = useState<MenuButton | null>(null);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [isSaving, setIsSaving] = useState(false);

  const fetchButtons = async () => {
    setIsLoading(true);
    try {
      const res = await apiRequest<{ ok: boolean; buttons: MenuButton[] }>("/api/menu-buttons");
      if (res && res.ok && Array.isArray(res.buttons)) {
        setButtons(res.buttons);
      }
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchButtons();
  }, []);

  const handleOpenAdd = () => {
    setEditingBtn({
      id: `btn_${Date.now()}`,
      text: "",
      action_type: "url",
      value: "",
      url: "",
      row_order: 1,
      col_order: 1,
      enabled: true,
      is_single_use: false,
    });
    setIsModalOpen(true);
  };

  const handleOpenEdit = (btn: MenuButton) => {
    setEditingBtn({ ...btn });
    setIsModalOpen(true);
  };

  const handleSave = async () => {
    if (!editingBtn || !editingBtn.text.trim()) {
      alert("Button text is required.");
      return;
    }
    setIsSaving(true);
    try {
      const res = await apiRequest("/api/menu-buttons", "POST", editingBtn);
      if (res && res.ok) {
        showToast("Keyboard button saved", "success");
        setIsModalOpen(false);
        setEditingBtn(null);
        fetchButtons();
      } else {
        alert("Failed to save: " + (res.error || "Unknown error"));
      }
    } finally {
      setIsSaving(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm(`Delete button "${id}"?`)) return;
    const res = await apiRequest(`/api/menu-buttons/${id}`, "DELETE");
    if (res && res.ok) {
      showToast("Button removed", "info");
      fetchButtons();
    } else {
      alert("Failed to delete button: " + (res.error || "Unknown error"));
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Action Bar */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 p-4 bg-zinc-900/60 border border-zinc-800 rounded">
        <div>
          <h2 className="text-xs font-mono uppercase tracking-wider text-zinc-200 font-semibold flex items-center gap-2">
            <Menu className="w-4 h-4 text-zinc-400" />
            <span>Persistent Bottom Reply Keyboard</span>
          </h2>
          <p className="text-[11px] font-mono text-zinc-500 mt-0.5">
            Configures the Telegram bottom menu keyboard displayed to leads under their chat bar.
          </p>
        </div>
        <button
          onClick={handleOpenAdd}
          className="px-3 py-1.5 bg-zinc-100 hover:bg-zinc-200 text-zinc-950 font-mono font-semibold text-xs rounded flex items-center gap-1.5 cursor-pointer transition-colors"
        >
          <Plus className="w-3.5 h-3.5" />
          <span>Add Button</span>
        </button>
      </div>

      {/* Buttons Table / Cards */}
      <div className="border border-zinc-800 rounded overflow-hidden bg-zinc-900/40 font-mono text-xs">
        <div className="overflow-x-auto">
          <table className="w-full text-left">
            <thead className="bg-zinc-900/90 border-b border-zinc-800 text-zinc-400 uppercase tracking-wider text-[10px]">
              <tr>
                <th className="px-4 py-3">Button ID</th>
                <th className="px-4 py-3">Label Text</th>
                <th className="px-4 py-3">Action Type</th>
                <th className="px-4 py-3">Destination / URL</th>
                <th className="px-4 py-3">Single-Use</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-800/60 text-zinc-300">
              {isLoading ? (
                <tr>
                  <td colSpan={7} className="px-4 py-12 text-center text-zinc-500">
                    Loading keyboard buttons...
                  </td>
                </tr>
              ) : buttons.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-12 text-center text-zinc-500">
                    No dynamic menu buttons configured.
                  </td>
                </tr>
              ) : (
                buttons.map((btn) => (
                  <tr key={btn.id} className="hover:bg-zinc-900/60 transition-colors">
                    <td className="px-4 py-3 text-zinc-500 font-mono text-[11px]">{btn.id}</td>
                    <td className="px-4 py-3 font-semibold text-zinc-100 font-sans">{btn.text}</td>
                    <td className="px-4 py-3 text-[11px] uppercase text-zinc-400">{btn.action_type}</td>
                    <td className="px-4 py-3 text-zinc-400 max-w-xs truncate text-[11px]">
                      {btn.url || btn.value || "—"}
                    </td>
                    <td className="px-4 py-3">
                      {btn.is_single_use ? (
                        <span className="px-2 py-0.5 rounded text-[10px] bg-amber-950/60 text-amber-400 border border-amber-800/60">
                          Single-Use
                        </span>
                      ) : (
                        <span className="text-zinc-500 text-[10px]">Reusable</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      {btn.enabled ? (
                        <span className="px-2 py-0.5 rounded text-[10px] bg-emerald-950/60 text-emerald-400 border border-emerald-800/60">
                          Enabled
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded text-[10px] bg-zinc-800 text-zinc-500 border border-zinc-700/60">
                          Disabled
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          onClick={() => handleOpenEdit(btn)}
                          className="p-1.5 bg-zinc-800 hover:bg-zinc-700 text-zinc-300 rounded border border-zinc-700/60 transition-colors"
                        >
                          <Edit2 className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={() => handleDelete(btn.id)}
                          className="p-1.5 bg-zinc-800 hover:bg-rose-900/60 text-zinc-400 hover:text-rose-300 rounded border border-zinc-700/60 transition-colors"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Edit / Add Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title={editingBtn?.id ? `Edit Button • ${editingBtn.id}` : "Add Menu Button"}
      >
        {editingBtn && (
          <div className="space-y-4 font-mono text-xs">
            <div>
              <label className="text-[10px] text-zinc-500 block mb-1">Button ID (Unique Identifier)</label>
              <input
                type="text"
                value={editingBtn.id}
                onChange={(e) => setEditingBtn({ ...editingBtn, id: e.target.value })}
                className="w-full bg-zinc-950 border border-zinc-800 rounded px-3 py-1.5 text-zinc-200 focus:outline-none focus:border-zinc-600"
              />
            </div>
            <div>
              <label className="text-[10px] text-zinc-500 block mb-1">Display Label</label>
              <input
                type="text"
                value={editingBtn.text}
                onChange={(e) => setEditingBtn({ ...editingBtn, text: e.target.value })}
                placeholder="e.g. 💰 Pricing Plans"
                className="w-full bg-zinc-950 border border-zinc-800 rounded px-3 py-1.5 text-zinc-200 focus:outline-none focus:border-zinc-600 font-sans"
              />
            </div>
            <div>
              <label className="text-[10px] text-zinc-500 block mb-1">Destination URL / Deep Link</label>
              <input
                type="text"
                value={editingBtn.url || ""}
                onChange={(e) => setEditingBtn({ ...editingBtn, url: e.target.value })}
                placeholder="https://t.me/username?text=..."
                className="w-full bg-zinc-950 border border-zinc-800 rounded px-3 py-1.5 text-zinc-200 focus:outline-none focus:border-zinc-600"
              />
            </div>
            <div className="flex items-center gap-6 pt-2">
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={editingBtn.enabled}
                  onChange={(e) => setEditingBtn({ ...editingBtn, enabled: e.target.checked })}
                  className="rounded bg-zinc-950 border-zinc-800 text-zinc-200 focus:ring-0"
                />
                <span className="text-zinc-300">Enabled</span>
              </label>
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={editingBtn.is_single_use || false}
                  onChange={(e) => setEditingBtn({ ...editingBtn, is_single_use: e.target.checked })}
                  className="rounded bg-zinc-950 border-zinc-800 text-zinc-200 focus:ring-0"
                />
                <span className="text-zinc-300">Single-Use (Disables after 1 click)</span>
              </label>
            </div>
            <div className="flex items-center justify-end gap-2 pt-3 border-t border-zinc-800">
              <button
                onClick={() => setIsModalOpen(false)}
                className="px-3 py-1.5 bg-zinc-800 hover:bg-zinc-700 text-zinc-300 rounded text-xs"
              >
                Cancel
              </button>
              <button
                onClick={handleSave}
                disabled={isSaving}
                className="px-4 py-1.5 bg-zinc-100 hover:bg-zinc-200 text-zinc-950 font-semibold rounded text-xs"
              >
                {isSaving ? "Saving..." : "Save Button"}
              </button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};
