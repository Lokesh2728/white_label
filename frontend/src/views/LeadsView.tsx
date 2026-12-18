import React, { useState } from "react";
import { Search, MessageSquare, Trash2, Edit3, ExternalLink, Download } from "lucide-react";
import { useApp } from "../context/AppContext";
import { Modal } from "../components/common/Modal";
import { apiRequest, API_BASE_URL } from "../services/api";

interface LeadsViewProps {
  onOpenChat: (leadId: number, leadName: string, username: string | null) => void;
}

export const LeadsView: React.FC<LeadsViewProps> = ({ onOpenChat }) => {
  const { filteredLeads: leads, refreshAll, showToast } = useApp();
  const [searchTerm, setSearchTerm] = useState("");

  // Notes Modal state
  const [selectedLeadForNotes, setSelectedLeadForNotes] = useState<{ id: number; name: string; notes: string } | null>(null);
  const [notesInput, setNotesInput] = useState("");
  const [isSavingNotes, setIsSavingNotes] = useState(false);

  const filteredLeads = leads.filter((l) => {
    const term = searchTerm.toLowerCase();
    return (
      String(l.telegram_id).includes(term) ||
      (l.full_name && l.full_name.toLowerCase().includes(term)) ||
      (l.first_name && l.first_name.toLowerCase().includes(term)) ||
      (l.username && l.username.toLowerCase().includes(term)) ||
      (l.notes && l.notes.toLowerCase().includes(term))
    );
  });

  const handleDeleteLead = async (id: number) => {
    if (!confirm(`Are you sure you want to delete lead #${id}?`)) return;
    const res = await apiRequest(`/api/leads/${id}/delete`, "POST");
    if (res && res.ok) {
      showToast(`Lead #${id} deleted`, "info");
      refreshAll();
    } else {
      alert("Failed to delete lead: " + (res.error || "Unknown error"));
    }
  };

  const handleOpenNotes = (lead: any) => {
    setSelectedLeadForNotes({
      id: lead.telegram_id,
      name: lead.full_name || lead.first_name,
      notes: lead.notes || "",
    });
    setNotesInput(lead.notes || "");
  };

  const handleSaveNotes = async () => {
    if (!selectedLeadForNotes) return;
    setIsSavingNotes(true);
    try {
      const res = await apiRequest(`/api/leads/${selectedLeadForNotes.id}/notes`, "POST", { notes: notesInput });
      if (res && res.ok) {
        showToast("Lead notes updated", "success");
        setSelectedLeadForNotes(null);
        refreshAll();
      } else {
        alert("Failed to save notes: " + (res.error || "Unknown error"));
      }
    } finally {
      setIsSavingNotes(false);
    }
  };

  return (
    <div className="space-y-4">
      {/* Search and Action Bar */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-3 p-4 bg-zinc-900/60 border border-zinc-800 rounded">
        <div className="relative w-full sm:w-80">
          <Search className="w-4 h-4 text-zinc-500 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search leads by ID, name, username..."
            className="w-full bg-zinc-950 border border-zinc-800 text-zinc-100 text-xs rounded pl-9 pr-3 py-2 font-mono focus:outline-none focus:border-zinc-600"
          />
        </div>

        <div className="flex items-center gap-2 w-full sm:w-auto justify-end">
          <span className="text-xs font-mono text-zinc-500">
            Showing <b className="text-zinc-200">{filteredLeads.length}</b> of {leads.length} leads
          </span>
          <a
            href={`${API_BASE_URL}/api/leads/export?format=csv`}
            className="px-3 py-1.5 bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-zinc-300 text-xs font-mono rounded flex items-center gap-1.5 transition-colors"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Export CSV</span>
          </a>
        </div>
      </div>

      {/* Leads Table */}
      <div className="border border-zinc-800 rounded overflow-hidden bg-zinc-900/40 font-mono text-xs">
        <div className="overflow-x-auto">
          <table className="w-full text-left">
            <thead className="bg-zinc-900/90 border-b border-zinc-800 text-zinc-400 uppercase tracking-wider text-[10px]">
              <tr>
                <th className="px-4 py-3">Telegram ID</th>
                <th className="px-4 py-3">Client Name</th>
                <th className="px-4 py-3">Handle</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">CRM Notes</th>
                <th className="px-4 py-3">Joined Date</th>
                <th className="px-4 py-3">Last Active</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-800/60 text-zinc-300">
              {filteredLeads.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-12 text-center text-zinc-500 font-mono">
                    {searchTerm ? "No leads matched your search query." : "No leads captured yet. Send /start to the bot on Telegram."}
                  </td>
                </tr>
              ) : (
                filteredLeads.map((lead) => (
                  <tr key={lead.telegram_id} className="hover:bg-zinc-900/60 transition-colors">
                    <td className="px-4 py-3 text-zinc-400 font-mono">{lead.telegram_id}</td>
                    <td className="px-4 py-3 font-semibold text-zinc-100 font-sans">
                      {lead.full_name || lead.first_name}
                    </td>
                    <td className="px-4 py-3">
                      {lead.username ? (
                        <a
                          href={`https://t.me/${lead.username}`}
                          target="_blank"
                          rel="noreferrer"
                          className="text-zinc-300 hover:text-zinc-100 hover:underline flex items-center gap-1 font-mono"
                        >
                          @{lead.username}
                          <ExternalLink className="w-3 h-3 text-zinc-500" />
                        </a>
                      ) : (
                        <span className="text-zinc-600">—</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      {lead.is_opted_out ? (
                        <span className="px-2 py-0.5 rounded text-[10px] bg-rose-950/60 text-rose-400 border border-rose-800/60">
                          Opted Out
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded text-[10px] bg-emerald-950/60 text-emerald-400 border border-emerald-800/60">
                          Active
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-zinc-400 max-w-[180px] truncate">
                      {lead.notes || <span className="text-zinc-600 italic">No notes</span>}
                    </td>
                    <td className="px-4 py-3 text-zinc-500 text-[11px]">
                      {lead.created_at ? lead.created_at.replace("T", " ").substring(0, 16) : "—"}
                    </td>
                    <td className="px-4 py-3 text-zinc-500 text-[11px]">
                      {lead.last_active_at ? lead.last_active_at.replace("T", " ").substring(0, 16) : "—"}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          onClick={() => onOpenChat(lead.telegram_id, lead.full_name || lead.first_name, lead.username)}
                          className="px-2.5 py-1 bg-zinc-100 text-zinc-950 hover:bg-zinc-200 font-mono text-[11px] font-semibold rounded flex items-center gap-1 cursor-pointer transition-colors"
                          title="Open Live 2-Way Chat"
                        >
                          <MessageSquare className="w-3 h-3" />
                          <span>Chat</span>
                        </button>
                        <button
                          onClick={() => handleOpenNotes(lead)}
                          className="p-1.5 bg-zinc-800 hover:bg-zinc-700 text-zinc-300 rounded border border-zinc-700/60 transition-colors cursor-pointer"
                          title="Edit CRM Notes"
                        >
                          <Edit3 className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={() => handleDeleteLead(lead.telegram_id)}
                          className="p-1.5 bg-zinc-800 hover:bg-rose-900/60 text-zinc-400 hover:text-rose-300 rounded border border-zinc-700/60 transition-colors cursor-pointer"
                          title="Delete Lead Record"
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

      {/* Edit Notes Modal */}
      <Modal
        isOpen={Boolean(selectedLeadForNotes)}
        onClose={() => setSelectedLeadForNotes(null)}
        title={`Edit Notes • ${selectedLeadForNotes?.name}`}
      >
        <div className="space-y-4 font-mono text-xs">
          <div>
            <label className="text-[11px] text-zinc-400 block mb-1">Administrator / CRM Notes</label>
            <textarea
              rows={4}
              value={notesInput}
              onChange={(e) => setNotesInput(e.target.value)}
              placeholder="Requirements, deployment timeline, budget, preferred market..."
              className="w-full bg-zinc-950 border border-zinc-800 rounded p-3 text-zinc-200 font-sans text-xs focus:outline-none focus:border-zinc-600"
            />
          </div>
          <div className="flex items-center justify-end gap-2 pt-2 border-t border-zinc-800">
            <button
              onClick={() => setSelectedLeadForNotes(null)}
              className="px-3 py-1.5 bg-zinc-800 hover:bg-zinc-700 text-zinc-300 rounded text-xs"
            >
              Cancel
            </button>
            <button
              onClick={handleSaveNotes}
              disabled={isSavingNotes}
              className="px-4 py-1.5 bg-zinc-100 hover:bg-zinc-200 text-zinc-950 font-semibold rounded text-xs"
            >
              {isSavingNotes ? "Saving..." : "Save Notes"}
            </button>
          </div>
        </div>
      </Modal>
    </div>
  );
};
