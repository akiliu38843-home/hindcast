// 仅消费现有 FastAPI（web.py）。不重做后端；不绕过 18-ADR 诚实框。

import type {
  ConsultResp,
  DirForecast,
  GapResp,
  ThenVsNowResp,
  EventModulationResp,
  Forecast,
  RateForecast,
  SchoolId,
  SnapshotMeta,
  StructuralState,
} from "./types";

async function jget<T>(url: string): Promise<T> {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`GET ${url} → HTTP ${r.status}`);
  return r.json() as Promise<T>;
}

async function jpost<T>(url: string, body?: unknown): Promise<T> {
  const r = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!r.ok) throw new Error(`POST ${url} → HTTP ${r.status}`);
  return r.json() as Promise<T>;
}

export const api = {
  snapshots: () => jget<SnapshotMeta[]>("/api/snapshots"),
  state: (date: string) => jget<StructuralState>(`/api/state/${date}`),
  today: () => jget<StructuralState>("/api/today"),

  predictHistory: (date: string) => jpost<Forecast>(`/api/predict/${date}`),

  predictCustom: (as_of: string, label: string, values: Record<string, number>) =>
    jpost<Forecast>("/api/predict-custom", { as_of, label, values }),

  predictWithEvent: (
    as_of: string,
    label: string,
    values: Record<string, number>,
    event_text: string,
  ) =>
    jpost<EventModulationResp>("/api/predict-with-event", {
      as_of,
      label,
      values,
      event_text,
    }),

  // 多标的（历史时点）——target 为 query 参数，需 URL 编码（USD/JPY 含斜杠）。
  predictFx: (date: string, target: string) =>
    jpost<DirForecast>(
      `/api/predict-fx/${date}?target=${encodeURIComponent(target)}`,
    ),
  predictCommodity: (date: string, target: string) =>
    jpost<DirForecast>(
      `/api/predict-commodity/${date}?target=${encodeURIComponent(target)}`,
    ),
  predictYield: (date: string, target: string) =>
    jpost<DirForecast>(
      `/api/predict-yield/${date}?target=${encodeURIComponent(target)}`,
    ),
  predictBridge: (date: string, target: string) =>
    jpost<DirForecast>(
      `/api/predict-bridge/${date}?target=${encodeURIComponent(target)}`,
    ),
  predictRate: (date: string) =>
    jpost<RateForecast>(`/api/predict-rate/${date}`),

  // 18-ADR ③：独立咨询端点（与预测/账本物理隔离）。
  consult: (school: SchoolId, question: string, context: string) =>
    jpost<ConsultResp>("/api/consult", { school, question, context }),

  // C：gap 研究数据（只读展示，非信号、不回流决策）。
  gap: () => jget<GapResp>("/api/gap"),

  // "事后诸葛亮"：当时 vs 修订 + 圆场（只读缓存，零运行时 LLM）。
  thenVsNow: () => jget<ThenVsNowResp>("/api/then-vs-now"),
};

