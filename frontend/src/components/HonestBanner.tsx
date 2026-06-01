import type { HonestFrame } from "../lib/types";
import { useT } from "../lib/i18n";

/**
 * 18-ADR 诚实声明。内容由调用方按语言传入（honest_frame_i18n[lang]）；
 * 这里只做呈现。Light 金融风：发丝描边 + 左侧 navy 细规 + 克制留白。
 */
export function HonestBanner({
  frame,
  compact = false,
}: {
  frame?: HonestFrame;
  compact?: boolean;
}) {
  const { t } = useT();
  if (!frame) return null;

  if (compact) {
    return (
      <div className="border-b border-[var(--line)] bg-[#f6f8fc] px-5 py-2.5 text-xs">
        <span className="font-semibold hc-ink">{frame.not_advice}</span>
        <span className="hc-muted"> — {frame.what_we_deliver}</span>
      </div>
    );
  }

  return (
    <div className="hc-card overflow-hidden">
      <div className="border-l-[3px] border-[var(--accent)] px-6 py-5">
        <div className="flex items-center gap-2 mb-2">
          <span className="hc-accent text-sm">⚖︎</span>
          <span className="hc-eyebrow">
            {t("honest.tag")} · {frame.not_advice}
          </span>
        </div>
        <p className="text-[15px] leading-relaxed hc-ink font-medium">
          {frame.negative_value_warning}
        </p>
        <details className="hc mt-3 group">
          <summary className="text-xs hc-muted hover:hc-ink inline-flex items-center gap-1">
            <span>{t("honest.more")}</span>
            <span className="transition-transform group-open:rotate-180 text-[10px]">
              ▾
            </span>
          </summary>
          <div className="mt-2.5 space-y-1.5 text-sm hc-muted leading-relaxed">
            <p>{frame.what_we_deliver}</p>
            <p>{frame.neutral_default}</p>
            <p className="text-[11px] opacity-70">{frame.ref}</p>
          </div>
        </details>
      </div>
    </div>
  );
}
