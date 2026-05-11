"use client";

interface ModeSwitchProps {
  enabled: boolean;
  onChange: (enabled: boolean) => void;
}

export default function ModeSwitch({ enabled, onChange }: ModeSwitchProps) {
  return (
    <button
      onClick={() => onChange(!enabled)}
      className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
        enabled
          ? "bg-[var(--color-primary)] text-[var(--color-on-primary)]"
          : "bg-[var(--color-surface-card)] text-[var(--color-body)] hover:bg-[var(--color-surface-cream-strong)]"
      }`}
    >
      <span>🔮</span>
      <span>原创模式</span>
      <span className={`text-xs ${enabled ? "opacity-80" : "text-[var(--color-muted)]"}`}>
        {enabled ? "ON" : "OFF"}
      </span>
    </button>
  );
}