import type { Dir, SchoolId } from "./types";

export const SCHOOL_META: Record<SchoolId, { label: string; color: string }> = {
  austrian: { label: "🦘 奥地利学派", color: "#d97706" },
  monetarist: { label: "📊 货币主义", color: "#2563eb" },
  keynesian: { label: "🏛️ 凯恩斯主义", color: "#059669" },
  rational_expectations: { label: "🧮 理性预期", color: "#7c3aed" },
};

export function schoolName(s: string): string {
  return (SCHOOL_META as Record<string, { label: string }>)[s]?.label ?? s;
}

export function arrow(d?: Dir | string): string {
  return (
    ({ up: "↑", down: "↓", flat: "→", NO_SIGNAL: "?" } as Record<string, string>)[
      d ?? ""
    ] ?? "—"
  );
}

export function dirColor(d?: Dir | string): string {
  if (d === "up") return "#dc2626";
  if (d === "down") return "#16a34a";
  return "#94a3b8";
}

/** 多标的目录（v1：历史时点模式）。kind 决定走哪个端点 + 怎么渲染。 */
export type TargetKind = "xau" | "dir" | "rate";
export const TARGETS: { id: string; label: string; kind: TargetKind }[] = [
  { id: "xau", label: "🥇 黄金 XAU/USD", kind: "xau" },
  { id: "fx-jpy", label: "💴 美元兑日元 USD/JPY", kind: "dir" },
  { id: "fx-cnh", label: "💴 美元兑人民币 USD/CNH", kind: "dir" },
  { id: "oil", label: "🛢️ 原油 WTI", kind: "dir" },
  { id: "copper", label: "🟠 铜 COPPER", kind: "dir" },
  { id: "us2y", label: "📈 美债 2Y", kind: "dir" },
  { id: "us10y", label: "📈 美债 10Y", kind: "dir" },
  { id: "dxy", label: "💵 美元指数 DXY", kind: "dir" },
  { id: "fed", label: "🏦 Fed 利率决议", kind: "rate" },
];

export function vcLabel(c?: string): string {
  return (
    ({
      exogenous_shock: "🎯 逻辑驱动",
      endogenous_technical: "⚡ 技术性",
      stochastic_noise: "🌫️ 噪声",
      structural_break: "🔥 结构断裂",
    } as Record<string, string>)[c ?? ""] ?? (c ?? "")
  );
}

/** 波动类配色（恢复旧版语义色：绿/橙/灰/红）。 */
export function vcStyle(c?: string): { background: string; color: string } {
  return (
    ({
      exogenous_shock: { background: "#dcfce7", color: "#166534" },
      endogenous_technical: { background: "#ffedd5", color: "#9a3412" },
      stochastic_noise: { background: "#f1f5f9", color: "#64748b" },
      structural_break: { background: "#fee2e2", color: "#991b1b" },
    } as Record<string, { background: string; color: string }>)[c ?? ""] ?? {
      background: "#f5f5f4",
      color: "#78716c",
    }
  );
}
