import React from "react";
import { LucideIcon } from "lucide-react";

interface MetricCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon?: LucideIcon;
  badge?: string;
  badgeType?: "default" | "success" | "warning";
}

export const MetricCard: React.FC<MetricCardProps> = ({
  title,
  value,
  subtitle,
  icon: Icon,
  badge,
  badgeType = "default",
}) => {
  const badgeClasses =
    badgeType === "success"
      ? "bg-emerald-950/60 text-emerald-400 border-emerald-800/60"
      : badgeType === "warning"
      ? "bg-amber-950/60 text-amber-400 border-amber-800/60"
      : "bg-zinc-800 text-zinc-400 border-zinc-700/60";

  return (
    <div className="p-4 bg-zinc-900/60 border border-zinc-800 rounded flex flex-col justify-between hover:border-zinc-700/80 transition-colors">
      <div className="flex items-center justify-between text-zinc-400 mb-2">
        <span className="text-[11px] font-mono uppercase tracking-wider text-zinc-500">{title}</span>
        {Icon && <Icon className="w-4 h-4 text-zinc-500" />}
      </div>
      <div className="flex items-baseline justify-between gap-2 my-1">
        <span className="text-2xl font-mono font-bold text-zinc-100">{value}</span>
        {badge && (
          <span className={`text-[10px] font-mono px-2 py-0.5 rounded border ${badgeClasses}`}>
            {badge}
          </span>
        )}
      </div>
      {subtitle && <p className="text-[11px] text-zinc-500 font-mono mt-1">{subtitle}</p>}
    </div>
  );
};
