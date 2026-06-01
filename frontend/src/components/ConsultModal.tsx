import { useState } from "react";
import { api } from "../lib/api";
import { arrow } from "../lib/ui";
import { useT } from "../lib/i18n";
import type { HonestFrame, SchoolVerdict } from "../lib/types";
import { HonestBanner } from "./HonestBanner";

/**
 * 18-ADR ③ 咨询弹层。章程由后端 consult.py 系统提示词兜底；这里只呈现 +
 * 强制顶部诚实横幅。注：学派/咨询回答仍是 LLM 中文输出（双语下一步）。
 */
export function ConsultModal({
  verdict,
  frame,
  onClose,
}: {
  verdict: SchoolVerdict;
  frame?: HonestFrame;
  onClose: () => void;
}) {
  const { t } = useT();
  const [q, setQ] = useState("");
  const [busy, setBusy] = useState(false);
  const [log, setLog] = useState<{ q: string; a: string }[]>([]);

  const context = [
    verdict.verdict &&
      `T+5 ${arrow(verdict.verdict["T+5"]?.dir)} / T+20 ${arrow(
        verdict.verdict["T+20"]?.dir,
      )}`,
    verdict.attribution_note,
    verdict.top_signals?.length && verdict.top_signals.join("、"),
    verdict.reasoning,
  ]
    .filter(Boolean)
    .join("\n");

  async function ask() {
    const question = q.trim();
    if (!question || busy) return;
    setBusy(true);
    setQ("");
    try {
      const r = await api.consult(verdict.school, question, context);
      setLog((l) => [...l, { q: question, a: r.answer }]);
    } catch (e) {
      setLog((l) => [
        ...l,
        { q: question, a: `${t("ask.failed")} ${(e as Error).message}` },
      ]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-end sm:items-center justify-center bg-[var(--ink)]/35 sm:p-4"
      onClick={(e) => e.target === e.currentTarget && onClose()}
    >
      <div className="bg-white w-full sm:max-w-2xl sm:rounded-2xl rounded-t-2xl max-h-[88vh] flex flex-col border border-[var(--line)]">
        <div className="flex items-center justify-between px-5 py-4 border-b border-[var(--line)]">
          <div>
            <div className="font-semibold hc-ink text-sm">
              💬 {t("ask.title")} · {t(`school.${verdict.school}`)}
            </div>
            <div className="text-[11px] hc-muted italic">
              {t(`persona.${verdict.school}`)}
            </div>
            <div className="text-xs hc-muted">{t("ask.sub")}</div>
          </div>
          <button
            onClick={onClose}
            className="hc-muted hover:hc-ink text-xl leading-none"
          >
            ×
          </button>
        </div>

        <HonestBanner frame={frame} compact />

        <div className="flex-1 overflow-y-auto px-5 py-4 space-y-4 text-sm">
          {log.length === 0 && (
            <p className="hc-muted text-center py-6 leading-relaxed">
              {t("ask.empty")}
            </p>
          )}
          {log.map((m, i) => (
            <div key={i} className="space-y-2">
              <div className="flex justify-end">
                <div className="bg-[var(--ink)] text-white rounded-2xl rounded-br-sm px-3 py-2 max-w-[80%]">
                  {m.q}
                </div>
              </div>
              <div className="flex justify-start">
                <div className="bg-[#f3f5f9] hc-ink rounded-2xl rounded-bl-sm px-3 py-2 max-w-[85%] whitespace-pre-wrap leading-relaxed">
                  {m.a}
                </div>
              </div>
            </div>
          ))}
          {busy && <div className="hc-muted text-xs">{t("reasoning")}</div>}
        </div>

        <div className="px-5 py-3 border-t border-[var(--line)] flex gap-2">
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && ask()}
            disabled={busy}
            placeholder={t("ask.placeholder")}
            className="flex-1 px-3 py-2 text-sm rounded-lg border border-[var(--line)] focus:border-[var(--accent)] focus:outline-none"
          />
          <button
            onClick={ask}
            disabled={busy || !q.trim()}
            className="hc-btn px-4 py-2 text-sm"
          >
            {t("ask.send")}
          </button>
        </div>
      </div>
    </div>
  );
}
