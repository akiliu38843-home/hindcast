import { useState } from "react";
import type { RateForecast, SchoolVerdict } from "../lib/types";
import { SCHOOL_META } from "../lib/ui";
import { useT } from "../lib/i18n";
import { HonestBanner } from "./HonestBanner";
import { ConsultModal } from "./ConsultModal";

export function RateResult({ forecast }: { forecast: RateForecast }) {
  const { t, lang } = useT();
  const [consult, setConsult] = useState<SchoolVerdict | null>(null);
  const st = forecast.stance?.decision;
  const stLabel =
    (lang === "en" ? st?.label_en : st?.label) ?? st?.label ?? "";
  const frame = forecast.honest_frame_i18n?.[lang] ?? forecast.honest_frame;
  const act = (a: string) =>
    ["hike", "cut", "hold"].includes(a) ? t(`act.${a}`) : a;

  return (
    <section className="mt-12 space-y-6">
      <HonestBanner frame={frame} />

      <div className="hc-card p-7 sm:p-8">
        <div className="hc-eyebrow mb-1">
          {t("rate.title")}{" "}
          <span className="lowercase font-normal opacity-70">
            ({t("fr.research")})
          </span>
        </div>
        <div className="grid grid-cols-2 gap-8 mt-5">
          <div>
            <div className="text-xs hc-muted mb-1">{t("rate.aggregate")}</div>
            <div className="text-3xl font-bold leading-none hc-ink">
              {act(forecast.aggregate_action)}
              {forecast.aggregate_bps ? (
                <span className="hc-num"> {forecast.aggregate_bps}bp</span>
              ) : null}
            </div>
            <div className="text-xs hc-muted mt-2">
              {t("votes")}{" "}
              <span className="font-mono hc-ink hc-num">
                {JSON.stringify(forecast.vote_counts ?? {})}
              </span>
            </div>
          </div>
          <div>
            <div className="text-xs hc-muted mb-1">{t("rate.anchor")}</div>
            <div className="text-sm hc-ink mt-1 hc-num">
              {t("rate.cur")} {forecast.current_fed_funds}% · {t("rate.taylor")}{" "}
              {forecast.taylor_implied}%
            </div>
          </div>
        </div>

        <div
          className={`mt-5 text-sm ${
            st?.no_clear_direction ? "hc-muted" : "hc-ink font-medium"
          }`}
        >
          {stLabel}
        </div>

        <div className="mt-6 pt-4 border-t border-[var(--line)] flex items-center gap-4 text-xs">
          <span className="hc-muted">{t("schools4")}</span>
          {forecast.is_unanimous && (
            <span className="text-emerald-600 font-medium">
              {t("unanimous")}
            </span>
          )}
          {forecast.is_split && (
            <span className="text-amber-600 font-medium">{t("split22")}</span>
          )}
        </div>
      </div>

      <div>
        <div className="hc-eyebrow mb-3">{t("fr.cards")}</div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {forecast.verdicts.map((v) => (
            <div key={v.school} className="hc-card p-4">
              <div className="flex items-center gap-2 mb-2">
                <span
                  className="inline-block w-2.5 h-2.5 rounded-full"
                  style={{
                    background: SCHOOL_META[v.school]?.color ?? "#94a3b8",
                  }}
                />
                <div className="min-w-0">
                  <h3 className="font-semibold hc-ink text-sm">
                    {t(`school.${v.school}`)}
                  </h3>
                  <p className="text-[11px] hc-muted italic truncate">
                    {t(`persona.${v.school}`)}
                  </p>
                </div>
              </div>
              {v.failed ? (
                <div className="text-rose-500 text-sm">{t("failed")}</div>
              ) : (
                <>
                  <div className="text-lg font-bold hc-ink">
                    {act(v.action)}
                    {v.bps ? <span className="hc-num"> {v.bps}bp</span> : null}
                  </div>
                  {v.attribution_note && (
                    <p className="text-xs hc-muted italic mt-1 mb-2">
                      {v.attribution_note}
                    </p>
                  )}
                  <details className="hc text-xs">
                    <summary className="hc-muted hover:hc-ink">
                      {t("expand.reasoning")}{" "}
                      {v.confidence ? v.confidence.toFixed(2) : "0"}
                    </summary>
                    <p className="mt-2 leading-relaxed hc-ink">{v.reasoning}</p>
                  </details>
                  <button
                    onClick={() =>
                      setConsult({
                        school: v.school,
                        verdict: {} as SchoolVerdict["verdict"],
                        top_signals: v.top_signals ?? [],
                        attribution_note: v.attribution_note,
                        reasoning: v.reasoning,
                      })
                    }
                    className="hc-btn-ghost mt-3 w-full text-xs py-2"
                  >
                    {t("ask.cta")}
                  </button>
                </>
              )}
            </div>
          ))}
        </div>
      </div>

      {consult && (
        <ConsultModal
          verdict={consult}
          frame={frame}
          onClose={() => setConsult(null)}
        />
      )}
    </section>
  );
}
