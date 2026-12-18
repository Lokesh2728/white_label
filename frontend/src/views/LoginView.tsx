import React, { useState } from "react";
import { Lock, User, ArrowRight, AlertCircle } from "lucide-react";
import { apiRequest } from "../services/api";

interface LoginViewProps {
  onLoginSuccess: (token: string) => void;
}

export const LoginView: React.FC<LoginViewProps> = ({ onLoginSuccess }) => {
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!username || !password) {
      setError("Please enter your administrator username and password.");
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const res = await apiRequest<{ ok: boolean; token?: string; error?: string }>(
        "/api/auth/login",
        "POST",
        { username, password }
      );

      if (res && res.ok && res.token) {
        localStorage.setItem("admin_token", res.token);
        onLoginSuccess(res.token);
      } else {
        if (res?.status === 500 || res?.status === 503 || (res?.error && (res.error.includes("500") || res.error.includes("503")))) {
          setError("Cannot connect to Flask backend on port 9001. Please make sure 'python run.py' is running!");
        } else {
          setError(res?.error || "Invalid username or password.");
        }
      }
    } catch (err: any) {
      setError(err.message || "Unable to connect to authentication backend.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen w-screen flex items-center justify-center bg-zinc-950 text-zinc-100 p-4 font-sans select-none">
      <div className="max-w-md w-full bg-zinc-900/60 border border-zinc-800 rounded-lg p-8 shadow-2xl space-y-6">
        {/* Brand Header */}
        <div className="flex flex-col items-center text-center space-y-2">
          <div className="w-10 h-10 rounded bg-zinc-100 flex items-center justify-center text-zinc-950 font-mono font-bold text-sm shadow-sm mb-1">
            WL
          </div>
          <h1 className="text-sm font-mono uppercase tracking-wider text-zinc-100 font-semibold">
            White Label Trading Bot
          </h1>
          <p className="text-xs font-mono text-zinc-500">
            Monochrome Dashboard & Lead Engine
          </p>
        </div>

        {/* Error Alert */}
        {error && (
          <div className="p-3 rounded bg-rose-950/60 border border-rose-800/80 text-rose-300 text-xs font-mono flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0 text-rose-400" />
            <span>{error}</span>
          </div>
        )}

        {/* Login Form */}
        <form onSubmit={handleSubmit} className="space-y-4 font-mono text-xs">
          <div>
            <label className="text-[10px] text-zinc-400 uppercase tracking-wider block mb-1.5">
              Username
            </label>
            <div className="relative">
              <User className="w-4 h-4 text-zinc-500 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="admin"
                className="w-full bg-zinc-950 border border-zinc-800 rounded pl-9 pr-3 py-2 text-zinc-100 focus:outline-none focus:border-zinc-600 font-mono text-xs"
                autoFocus
              />
            </div>
          </div>

          <div>
            <label className="text-[10px] text-zinc-400 uppercase tracking-wider block mb-1.5">
              Password
            </label>
            <div className="relative">
              <Lock className="w-4 h-4 text-zinc-500 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••••••"
                className="w-full bg-zinc-950 border border-zinc-800 rounded pl-9 pr-3 py-2 text-zinc-100 focus:outline-none focus:border-zinc-600 font-mono text-xs"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={isLoading}
            className="w-full py-2.5 bg-zinc-100 hover:bg-zinc-200 text-zinc-950 font-semibold rounded text-xs flex items-center justify-center gap-2 transition-colors cursor-pointer mt-2 disabled:opacity-50"
          >
            <span>{isLoading ? "Signing in..." : "Sign In • Enter Dashboard"}</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </form>

        {/* Credentials Tip */}
        <div className="p-3 rounded bg-zinc-950/60 border border-zinc-800/80 text-[11px] font-mono text-zinc-500 text-center">
          Default Superadmin: <code className="text-zinc-300">admin</code> / <code className="text-zinc-300">Admin@12345</code>
        </div>
      </div>
    </div>
  );
};
