import type { SnapshotMeta } from "../lib/types";
import { useT } from "../lib/i18n";

export function Timeline({
  snapshots,
  selected,
  onSelect,
}: {
  snapshots: SnapshotMeta[];
  selected: SnapshotMeta | null;
  onSelect: (s: SnapshotMeta) => void;
}) {
  const { t } = useT();
  return (
    <div>
      <div className="hc-eyebrow mb-3">{t("tl.select")}</div>
      <div className="overflow-x-auto -mx-4 px-4">
        <div className="flex gap-2 min-w-max">
          {snapshots.map((snap) => {
            const active = selected?.as_of === snap.as_of;
            return (
              <button
                key={snap.as_of}
                onClick={() => onSelect(snap)}
                className={`flex-shrink-0 px-4 py-3 rounded-xl border text-left transition-all ${
                  active
                    ? "bg-[var(--ink)] text-white border-[var(--ink)]"
                    : "bg-white border-[var(--line)] hover:border-[#b9c2d0]"
                }`}
              >
                <div className="text-2xl font-bold leading-none hc-num">
                  {snap.as_of.slice(0, 4)}
                </div>
                <div
                  className={`text-xs mt-1 ${active ? "opacity-75" : "hc-muted"}`}
                >
                  {snap.label.slice(0, 22)}
                </div>
              </button>
            );
          })}
        </div>
      </div>
      {selected && (
        <p className="mt-3 text-sm hc-muted px-1">
          📌 {selected.event || selected.label}
        </p>
      )}
    </div>
  );
}
