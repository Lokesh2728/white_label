import React from "react";
import { CheckCircle2, AlertCircle, Info, X } from "lucide-react";
import { useApp } from "../../context/AppContext";

export const ToastContainer: React.FC = () => {
  const { toasts, removeToast } = useApp();

  if (toasts.length === 0) return null;

  return (
    <div className="fixed bottom-4 right-4 z-50 flex flex-col gap-2 max-w-sm w-full select-none">
      {toasts.map((toast) => {
        const Icon =
          toast.type === "success"
            ? CheckCircle2
            : toast.type === "error"
            ? AlertCircle
            : Info;

        const borderCol =
          toast.type === "success"
            ? "border-emerald-800/80 text-emerald-400"
            : toast.type === "error"
            ? "border-rose-800/80 text-rose-400"
            : "border-zinc-700/80 text-zinc-300";

        return (
          <div
            key={toast.id}
            className={`p-3 bg-zinc-900/95 border ${borderCol} rounded shadow-2xl flex items-center justify-between gap-3 text-xs font-mono animate-in fade-in slide-in-from-bottom-2 duration-200`}
          >
            <div className="flex items-center gap-2">
              <Icon className="w-4 h-4 shrink-0" />
              <span className="text-zinc-200 font-sans text-xs">{toast.message}</span>
            </div>
            <button
              onClick={() => removeToast(toast.id)}
              className="text-zinc-500 hover:text-zinc-300 p-0.5"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
        );
      })}
    </div>
  );
};
