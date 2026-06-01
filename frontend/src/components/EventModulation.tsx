import type { EventModulationResp, Horizon } from "../lib/types";
import { vcStyle } from "../lib/ui";
import { useT } from "../lib/i18n";

const HS: Horizon[] = ["T+5", "T+20"];

function deltaColor(v: number): string {
  return v > 0 ? "#dc2626" : v < 0 ? "#16a34a" : "#94a3b8";
}

export function EventModulation({ data }: { data: EventModulationResp }) {
  const { t } = useT();
  const m = data.modulation;
  return (
    <section className="mt-8 space-y-6">
      <div className="hc-card border-amber-200 bg-amber-50/60 p-6">
        <div className="hc-eyebrow text-amber-700 mb-2">{t("evt.title")}</div>
        <p className="text-sm hc-ink mb-4">{data.event_text}</p>
        <div className="grid grid-cols-2 gap-6">
          {HS.map((h) => {
            const d = m.aggregate_delta[h] ?? 0;
            return (
              <div key={h}>
                <div className="text-xs hc-muted mb-1">
                  {h} {t("evt.aggdelta")}
                </div>
                <div
                  className="text-4xl font-bold leading-none hc-num"
                  style={{ color: deltaColor(d) }}
                >
                  {d > 0 ? "+" : ""}
                  {d.toFixed(2)}%
                </div>
              </div>
            );
          })}
        </div>
        {m.structural_change_votes >= 3 && (
          <div className="mt-4 text-xs text-amber-800">
            {t("evt.structural")}
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        {m.deltas.map((d) => (
          <div key={d.school} className="hc-card p-4">
            <div className="flex items-center gap-2 mb-2">
              <h4 className="font-semibold hc-ink text-sm">
                {t(`school.${d.school}`)}
              </h4>
              {d.event_volatility_class && (
                <span
                  className="ml-auto text-xs px-2 py-0.5 rounded-full font-medium"
                  style={vcStyle(d.event_volatility_class)}
                >
                  {t(`vc.${d.event_volatility_class}`)}
                </span>
              )}
            </div>
            {d.failed ? (
              <div className="text-rose-500 text-xs">{t("failed")}</div>
            ) : (
              <div className="grid grid-cols-2 gap-3">
                {HS.map((h) => (
                  <div key={h}>
                    <div className="text-xs hc-muted">{h}</div>
                    <div
                      className="text-lg font-bold leading-none mt-1 hc-num"
                      style={{ color: deltaColor(d.delta[h]?.adjust_pct ?? 0) }}
                    >
                      {(d.delta[h]?.adjust_pct ?? 0) > 0 ? "+" : ""}
                      {(d.delta[h]?.adjust_pct ?? 0).toFixed(2)}%
                    </div>
                    <div className="text-xs hc-muted italic mt-1">
                      {d.delta[h]?.reason}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}
