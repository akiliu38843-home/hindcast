import { useEffect, useMemo, useState } from "react";
import { api } from "./lib/api";
import type {
  DirForecast,
  EventModulationResp,
  Forecast,
  RateForecast,
  SnapshotMeta,
  StructuralState,
} from "./lib/types";
import { TARGETS } from "./lib/ui";
import { useT } from "./lib/i18n";
import { Timeline } from "./components/Timeline";
import { StructuralVars } from "./components/StructuralVars";
import { ForecastResult } from "./components/ForecastResult";
import { RateResult } from "./components/RateResult";
import { EventModulation } from "./components/EventModulation";

type Tab = "history" | "now";

export default function App() {
  const { t, lang, setLang } = useT();
  const [tab, setTab] = useState<Tab>("history");

  const [snapshots, setSnapshots] = useState<SnapshotMeta[]>([]);
  const [selected, setSelected] = useState<SnapshotMeta | null>(null);
  const [state, setState] = useState<StructuralState | null>(null);

  const [today, setToday] = useState<StructuralState | null>(null);
  const [values, setValues] = useState<Record<string, number>>({});
  const [eventText, setEventText] = useState("");

  const [targetId, setTargetId] = useState("xau");
  const [rationalizations, setRationalizations] = useState<
    Record<string, Record<string, string>>
  >({});
  const [dataEffect, setDataEffect] = useState<
    Record<string, Record<string, { p1: Record<string, string>; p2: Record<string, string> }>>
  >({});
  const [forecast, setForecast] = useState<Forecast | DirForecast | null>(null);
  const [rate, setRate] = useState<RateForecast | null>(null);
  const [evt, setEvt] = useState<EventModulationResp | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    api
      .snapshots()
      .then((s) => setSnapshots(s.filter((x) => x.as_of !== "2026-05-14")))
      .catch((e) => setErr(String(e)));
    // 预算好的"圆场"文本 + p1/p2 各派判断（用来在战绩条下做"数据效应"可视化）
    api.thenVsNow()
      .then((d) => {
        const r: Record<string, Record<string, string>> = {};
        const eff: Record<string, Record<string, { p1: Record<string, string>; p2: Record<string, string> }>> = {};
        for (const [date, a] of Object.entries(d.anchors)) {
          r[date] = a.rationalizations as Record<string, string>;
          eff[date] = {};
          const collect = (verdicts: typeof a.pass1_vintage.verdicts) => {
            const out: Record<string, Record<string, string>> = {};
            for (const v of verdicts) if (!v.failed)
              out[v.school] = { "T+5": v.verdict["T+5"]?.dir, "T+20": v.verdict["T+20"]?.dir };
            return out;
          };
          const p1 = collect(a.pass1_vintage.verdicts);
          const p2 = collect(a.pass2_revised.verdicts);
          for (const s of Object.keys(p2)) {
            eff[date][s] = { p1: p1[s] ?? {}, p2: p2[s] };
          }
        }
        setRationalizations(r);
        setDataEffect(eff);
      })
      .catch(() => { /* 缺这个不影响主流程 */ });
  }, []);

  useEffect(() => {
    document.title = t("doctitle");
    document.documentElement.lang = lang === "en" ? "en" : "zh-CN";
  }, [lang, t]);

  const eventForecast: Forecast | null = useMemo(() => {
    if (!evt) return null;
    return {
      as_of: evt.as_of,
      label: "event",
      asset: "XAU/USD",
      n_valid_schools: evt.baseline.verdicts.length,
      is_unanimous: false,
      is_split: false,
      horizons: evt.baseline.horizons,
      verdicts: evt.baseline.verdicts,
      honest_frame: evt.honest_frame,
      honest_frame_i18n: evt.honest_frame_i18n,
      stance: evt.stance,
      is_advice: false,
    };
  }, [evt]);

  function reset() {
    setForecast(null);
    setRate(null);
    setEvt(null);
    setErr(null);
  }

  async function pickSnapshot(s: SnapshotMeta) {
    setSelected(s);
    reset();
    try {
      setState(await api.state(s.as_of));
    } catch (e) {
      setErr(String(e));
    }
  }

  async function loadToday() {
    try {
      const tdy = await api.today();
      setToday(tdy);
      const v: Record<string, number> = {};
      tdy.variables.forEach((x) => (v[x.id] = (x.value as number) ?? 0));
      setValues(v);
    } catch (e) {
      setErr(String(e));
    }
  }

  function switchTab(tb: Tab) {
    setTab(tb);
    reset();
    if (tb === "now" && !today) loadToday();
  }

  async function run(kind: "history" | "custom" | "event") {
    reset();
    setBusy(kind);
    try {
      if (kind === "history" && selected) {
        const d = selected.as_of;
        const tg = TARGETS.find((x) => x.id === targetId)!;
        if (tg.kind === "rate") {
          setRate(await api.predictRate(d));
        } else if (tg.id === "xau") {
          setForecast(await api.predictHistory(d));
        } else {
          const dispatch: Record<string, () => Promise<DirForecast>> = {
            "fx-jpy": () => api.predictFx(d, "USD/JPY"),
            "fx-cnh": () => api.predictFx(d, "USD/CNH"),
            oil: () => api.predictCommodity(d, "CRUDE_OIL"),
            copper: () => api.predictCommodity(d, "COPPER"),
            us2y: () => api.predictYield(d, "US_2Y"),
            us10y: () => api.predictYield(d, "US_10Y"),
            dxy: () => api.predictBridge(d, "DXY"),
          };
          setForecast(await dispatch[tg.id]());
        }
      } else if (kind === "custom") {
        setForecast(await api.predictCustom("2026-05-14", "now", values));
      } else if (kind === "event") {
        setEvt(
          await api.predictWithEvent("2026-05-14", "now", values, eventText),
        );
      }
    } catch (e) {
      setErr(String(e));
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="max-w-5xl mx-auto px-4 py-9">
      <header className="mb-10 flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex items-baseline gap-2.5">
            <h1 className="text-[27px] font-bold tracking-tight hc-ink">
              Hindcast
            </h1>
            <span className="text-[var(--line)]">·</span>
            <span className="text-xl hc-muted font-medium">鉴往</span>
          </div>
          <div className="mt-1.5 text-xs hc-muted">{t("tagline")}</div>
        </div>
        <div className="flex flex-col items-end gap-2">
          <div className="inline-flex rounded-full border border-[var(--line)] bg-white p-0.5 text-xs">
            {(["en", "zh"] as const).map((l) => (
              <button
                key={l}
                onClick={() => setLang(l)}
                className={`px-3 py-1 rounded-full transition-colors ${
                  lang === l
                    ? "bg-[var(--ink)] text-white"
                    : "hc-muted hover:hc-ink"
                }`}
              >
                {l === "en" ? "EN" : "中"}
              </button>
            ))}
          </div>
          <div className="text-[11px] hc-muted max-w-[15rem] text-right">
            {t("delivers")}
          </div>
        </div>
      </header>

      <nav className="mb-8 inline-flex p-1 rounded-full bg-[#eef1f6] border border-[var(--line)]">
        {(
          [
            ["history", t("tab.history")],
            ["now", t("tab.now")],
          ] as [Tab, string][]
        ).map(([tb, label]) => (
          <button
            key={tb}
            onClick={() => switchTab(tb)}
            className={`px-5 py-2 rounded-full text-sm font-medium transition-all ${
              tab === tb
                ? "bg-white hc-ink shadow-sm"
                : "hc-muted hover:hc-ink"
            }`}
          >
            {label}
          </button>
        ))}
      </nav>

      {err && (
        <div className="mb-6 border border-rose-200 bg-rose-50 text-rose-700 text-sm rounded-xl px-4 py-3">
          {t("error")}: {err}
        </div>
      )}

      {tab === "history" && (
        <section className="space-y-8">
          <Timeline
            snapshots={snapshots}
            selected={selected}
            onSelect={pickSnapshot}
          />
          {selected && state && (
            <StructuralVars
              title={`📊 ${t("vars.then")}`}
              variables={state.variables}
            />
          )}
          {selected && (
            <div>
              <div className="hc-eyebrow mb-2">{t("target.pick")}</div>
              <select
                value={targetId}
                onChange={(e) => {
                  setTargetId(e.target.value);
                  reset();
                }}
                className="hc-select w-full sm:w-auto px-4 py-3 rounded-xl bg-white border border-[var(--line)] text-sm hc-ink focus:border-[var(--accent)] focus:outline-none"
              >
                {TARGETS.map((tg) => (
                  <option key={tg.id} value={tg.id}>
                    {t(`t.${tg.id}`)}
                  </option>
                ))}
              </select>
              <p className="text-xs hc-muted mt-2 max-w-2xl leading-relaxed">
                {t("target.note")}
              </p>
            </div>
          )}
          {selected && (
            <button
              onClick={() => run("history")}
              disabled={busy !== null}
              className="hc-btn w-full sm:w-auto px-8 py-4 text-base"
            >
              {busy === "history" ? t("reasoning") : `▶ ${t("run.history")}`}
              <span className="text-xs opacity-60 ml-3 hc-num">
                ~30s · $0.02
              </span>
            </button>
          )}
        </section>
      )}

      {tab === "now" && (
        <section className="space-y-8">
          {today && (
            <StructuralVars
              title={`🔧 ${t("vars.now")}`}
              variables={today.variables}
              editable
              values={values}
              onChange={(id, v) =>
                setValues((prev) => ({ ...prev, [id]: v }))
              }
            />
          )}
          <div>
            <div className="hc-eyebrow mb-3">{t("event.input")}</div>
            <textarea
              value={eventText}
              onChange={(e) => setEventText(e.target.value)}
              rows={3}
              placeholder={t("event.placeholder")}
              className="w-full px-4 py-3 text-sm rounded-xl bg-white border border-[var(--line)] focus:border-[var(--accent)] focus:outline-none resize-none"
            />
          </div>
          <div className="flex flex-col sm:flex-row gap-3">
            <button
              onClick={() => run("custom")}
              disabled={busy !== null || !today}
              className="hc-btn flex-1 px-6 py-4"
            >
              {busy === "custom" ? t("reasoning") : `▶ ${t("run.custom")}`}
              <span className="text-xs opacity-60 ml-3 hc-num">$0.02</span>
            </button>
            <button
              onClick={() => run("event")}
              disabled={busy !== null || !eventText.trim() || !today}
              className="hc-btn-ghost flex-1 px-6 py-4 font-medium"
            >
              {busy === "event" ? t("reasoning") : `⚡ ${t("run.event")}`}
              <span className="text-xs opacity-60 ml-3 hc-num">$0.04</span>
            </button>
          </div>
        </section>
      )}

      {forecast && (
        <ForecastResult
          forecast={forecast}
          showGroundTruth={tab === "history"}
          rationalizations={
            tab === "history" && selected
              ? rationalizations[selected.as_of]
              : undefined
          }
          dataEffect={
            tab === "history" && selected
              ? dataEffect[selected.as_of]
              : undefined
          }
        />
      )}
      {rate && <RateResult forecast={rate} />}
      {eventForecast && (
        <>
          <ForecastResult forecast={eventForecast} showGroundTruth={false} />
          {evt && <EventModulation data={evt} />}
        </>
      )}

      <footer className="mt-16 pt-6 border-t border-[var(--line)] flex flex-wrap justify-between items-center gap-2 text-xs hc-muted">
        <span>{t("footer")}</span>
        <a href="/docs" className="hover:hc-ink">
          API docs →
        </a>
      </footer>
    </div>
  );
}
