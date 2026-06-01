import { useState } from "react";
import type {
  DirForecast,
  Forecast,
  Horizon,
  SchoolVerdict,
} from "../lib/types";
import { arrow, dirColor, SCHOOL_META, vcStyle } from "../lib/ui";
import { useT } from "../lib/i18n";
import { HonestBanner } from "./HonestBanner";
import { ConsultModal } from "./ConsultModal";

const HS: Horizon[] = ["T+5", "T+20"];

export function ForecastResult({
  forecast,
  showGroundTruth,
  rationalizations,
  dataEffect,
}: {
  forecast: Forecast | DirForecast;
  showGroundTruth: boolean;
  rationalizations?: Record<string, string>;
  dataEffect?: Record<
    string,
    { p1: Record<string, string>; p2: Record<string, string> }
  >;
}) {
  const { t, lang } = useT();
  const [consult, setConsult] = useState<SchoolVerdict | null>(null);
  const [openRat, setOpenRat] = useState<Record<string, boolean>>({});
  const assetLabel =
    ("target" in forecast && forecast.target) || forecast.asset;
  const frame = forecast.honest_frame_i18n?.[lang] ?? forecast.honest_frame;
  const gt = (forecast.ground_truth ?? {}) as Record<
    string,
    { dir: string; actual_pct: number }
  >;
  const stLabel = (h: Horizon) => {
    const s = forecast.stance?.[h];
    return (lang === "en" ? s?.label_en : s?.label) ?? s?.label ?? "";
  };

  return (
    <section className="mt-12 space-y-6">
      <HonestBanner frame={frame} />

      <div className="hc-card p-7 sm:p-8">
        <div className="hc-eyebrow mb-1">
          {t("fr.title")} · {assetLabel}{" "}
          <span className="lowercase font-normal opacity-70">
            ({t("fr.research")})
          </span>
        </div>

        <div className="grid grid-cols-2 gap-8 mt-5">
          {HS.map((h) => (
            <div key={h}>
              <div className="text-xs hc-muted mb-1">{h}</div>
              <div
                className="text-5xl font-bold leading-none"
                style={{ color: dirColor(forecast.horizons[h]?.direction) }}
              >
                {arrow(forecast.horizons[h]?.direction)}
              </div>
              <div className="text-xs hc-muted mt-2">
                {t("votes")}{" "}
                <span className="font-mono hc-ink hc-num">
                  {JSON.stringify(forecast.horizons[h]?.vote_counts ?? {})}
                </span>
              </div>
            </div>
          ))}
        </div>

        <div className="mt-5 grid grid-cols-2 gap-8">
          {HS.map((h) => {
            const nc = forecast.stance?.[h]?.no_clear_direction;
            return (
              <div
                key={h}
                className={`text-sm flex items-baseline gap-2 ${
                  nc ? "hc-muted" : "hc-ink font-medium"
                }`}
              >
                <span className="text-xs hc-muted">{h}</span>
                <span>{stLabel(h)}</span>
              </div>
            );
          })}
        </div>

        <div className="mt-6 pt-4 border-t border-[var(--line)] flex items-center gap-4 text-xs">
          <span className="hc-muted">{t("schools4")}</span>
          {forecast.is_unanimous && (
            <span className="text-emerald-600 font-medium">
              {t("unanimous")}
            </span>
          )}
          {!forecast.is_unanimous && !forecast.is_split && (
            <span className="hc-muted">{t("minor.split")}</span>
          )}
          {forecast.is_split && (
            <span className="text-amber-600 font-medium">{t("split22")}</span>
          )}
        </div>
      </div>

      {showGroundTruth && gt["T+5"] && (
        <div className="hc-card border-amber-200 bg-amber-50/60 p-5">
          <div className="hc-eyebrow text-amber-700 mb-3">{t("gt.title")}</div>
          <div className="grid grid-cols-2 gap-4 text-sm">
            {HS.map((h) => {
              const leg = gt[h];
              const isHit = leg && forecast.horizons[h]?.direction === leg.dir;
              return (
                <div key={h} className="flex items-center gap-3">
                  <span
                    className="text-2xl font-bold"
                    style={{ color: dirColor(leg?.dir) }}
                  >
                    {arrow(leg?.dir)}
                  </span>
                  <div>
                    <div className="text-xs hc-muted">
                      {h} {t("actual")}
                    </div>
                    <div className="font-mono text-sm hc-ink hc-num">
                      {leg ? `${leg.actual_pct}%` : ""}
                    </div>
                  </div>
                  <span
                    className={`ml-auto text-sm font-semibold ${
                      isHit ? "text-emerald-600" : "text-rose-500"
                    }`}
                  >
                    {isHit ? t("hit") : t("miss")}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {showGroundTruth && gt["T+5"] && (
        <div className="hc-card p-5">
          <div className="hc-eyebrow mb-2">{t("roast.eyebrow")}</div>
          {(() => {
            let hit = 0;
            let tot = 0;
            const rows = forecast.verdicts
              .filter((v) => !v.failed)
              .map((v) => ({
                school: v.school,
                cells: HS.map((h) => {
                  const ok =
                    !!gt[h] && v.verdict[h]?.dir === gt[h].dir;
                  if (gt[h]) {
                    tot += 1;
                    if (ok) hit += 1;
                  }
                  return { h, ok };
                }),
              }));
            return (
              <>
                <div className="space-y-1 text-sm">
                  {rows.map((r) => {
                    const missed = r.cells.some((c) => !c.ok);
                    const rat = rationalizations?.[r.school];
                    const open = !!openRat[r.school];
                    return (
                      <div key={r.school}>
                        <div className="flex items-center gap-2">
                          <span
                            className="inline-block w-2 h-2 rounded-full"
                            style={{
                              background:
                                SCHOOL_META[r.school]?.color ?? "#94a3b8",
                            }}
                          />
                          <span className="hc-ink w-32 truncate">
                            {t(`school.${r.school}`)}
                          </span>
                          {r.cells.map((c) => (
                            <span
                              key={c.h}
                              className={
                                c.ok ? "text-emerald-600" : "text-rose-500"
                              }
                            >
                              {c.h} {c.ok ? "✓" : "✕"}
                            </span>
                          ))}
                        </div>
                        {missed && rat && (
                          <button
                            onClick={() =>
                              setOpenRat({ ...openRat, [r.school]: !open })
                            }
                            className="mt-2 ml-6 inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-sm font-medium bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 transition-colors"
                          >
                            <span className="text-base">🎤</span>
                            {t("tvn.rationalize")}
                            <span className="ml-1 opacity-60">{open ? "▾" : "▸"}</span>
                          </button>
                        )}
                        {open && rat && (
                          <div className="mt-2 ml-6 mb-2 rounded-lg border border-[var(--line)] bg-[#f6f8fc] overflow-hidden">
                            {(() => {
                              const eff = dataEffect?.[r.school];
                              if (!eff) return null;
                              const flipped =
                                eff.p1["T+5"] !== eff.p2["T+5"] ||
                                eff.p1["T+20"] !== eff.p2["T+20"];
                              return (
                                <div className="px-3 py-2.5 bg-amber-50/70 border-b border-amber-200/60">
                                  <div className="hc-eyebrow text-amber-800 mb-1.5 text-[10px]">
                                    ⚡ {t("tvn.dataEffect")}
                                  </div>
                                  <div className="flex items-center gap-2 flex-wrap text-xs">
                                    <span className="hc-muted">
                                      {t("tvn.vintageCol")}:
                                    </span>
                                    <span
                                      className="font-bold"
                                      style={{ color: dirColor(eff.p1["T+5"]) }}
                                    >
                                      T+5 {arrow(eff.p1["T+5"])}
                                    </span>
                                    <span
                                      className="font-bold"
                                      style={{ color: dirColor(eff.p1["T+20"]) }}
                                    >
                                      T+20 {arrow(eff.p1["T+20"])}
                                    </span>
                                    <span className="hc-muted mx-1">→</span>
                                    <span className="hc-muted">
                                      {t("tvn.revisedCol")}:
                                    </span>
                                    <span
                                      className="font-bold"
                                      style={{ color: dirColor(eff.p2["T+5"]) }}
                                    >
                                      T+5 {arrow(eff.p2["T+5"])}
                                    </span>
                                    <span
                                      className="font-bold"
                                      style={{ color: dirColor(eff.p2["T+20"]) }}
                                    >
                                      T+20 {arrow(eff.p2["T+20"])}
                                    </span>
                                    {flipped ? (
                                      <span className="ml-auto px-2 py-0.5 rounded text-[10px] font-medium bg-amber-100 text-amber-800">
                                        {t("tvn.flipped")}
                                      </span>
                                    ) : (
                                      <span className="ml-auto px-2 py-0.5 rounded text-[10px] hc-muted">
                                        {t("tvn.unchanged")}
                                      </span>
                                    )}
                                  </div>
                                </div>
                              );
                            })()}
                            <div className="px-3 py-3 text-sm hc-ink leading-relaxed whitespace-pre-wrap">
                              {rat}
                            </div>
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
                <div className="mt-2 text-sm hc-ink">
                  {t("roast.tally", {
                    n: rows.length,
                    hit,
                    tot,
                  })}
                </div>
                <p className="mt-2 text-xs hc-muted leading-relaxed">
                  {t("roast.honest")}
                </p>
              </>
            );
          })()}
        </div>
      )}

      <div>
        <div className="hc-eyebrow mb-3">{t("fr.cards")}</div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {forecast.verdicts.map((v) => (
            <div key={v.school} className="hc-card p-4">
              <div className="flex items-center gap-2 mb-3">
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
                {v.volatility_class && (
                  <span
                    className="ml-auto text-xs px-2 py-0.5 rounded-full font-medium"
                    style={vcStyle(v.volatility_class)}
                  >
                    {t(`vc.${v.volatility_class}`)}
                  </span>
                )}
              </div>

              {v.failed ? (
                <div className="text-rose-500 text-sm">{t("failed")}</div>
              ) : (
                <>
                  <div className="grid grid-cols-2 gap-3 mb-3">
                    {HS.map((h) => (
                      <div key={h}>
                        <div className="text-xs hc-muted">{h}</div>
                        <div
                          className="text-xl font-bold leading-none mt-1"
                          style={{ color: dirColor(v.verdict[h]?.dir) }}
                        >
                          {arrow(v.verdict[h]?.dir)}
                        </div>
                        <div className="text-xs hc-muted font-mono hc-num mt-1">
                          {v.verdict[h]?.range_pct
                            ? `[${v.verdict[h]?.range_pct?.join(", ")}]%`
                            : v.verdict[h]?.range_bps
                              ? `[${v.verdict[h]?.range_bps?.join(", ")}]bp`
                              : ""}
                        </div>
                      </div>
                    ))}
                  </div>
                  {v.attribution_note && (
                    <p className="text-xs hc-muted italic mb-2">
                      {v.attribution_note}
                    </p>
                  )}
                  <details className="hc text-xs">
                    <summary className="hc-muted hover:hc-ink">
                      {t("expand.reasoning")}{" "}
                      {v.confidence ? v.confidence.toFixed(2) : "0"}
                    </summary>
                    <div className="mt-2 space-y-1.5 hc-ink">
                      {!!v.top_signals?.length && (
                        <div>
                          <span className="hc-muted">{t("signals")}:</span>{" "}
                          <span className="font-mono">
                            {v.top_signals.join(" · ")}
                          </span>
                        </div>
                      )}
                      {!!v.historical_precedents?.length && (
                        <div>
                          <span className="hc-muted">{t("precedents")}:</span>{" "}
                          {v.historical_precedents.join(" · ")}
                        </div>
                      )}
                      <p className="leading-relaxed">{v.reasoning}</p>
                    </div>
                  </details>
                  <button
                    onClick={() => setConsult(v)}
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
