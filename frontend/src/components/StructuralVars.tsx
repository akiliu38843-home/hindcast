import type { StateVar } from "../lib/types";

function fmt(v: number | null): string {
  if (v === null || v === undefined) return "N/A";
  if (typeof v !== "number") return String(v);
  if (Math.abs(v) < 0.01) return v.toFixed(4);
  if (Math.abs(v) < 1) return v.toFixed(3);
  return v.toFixed(2);
}

/** 结构变量列表。editable=true（"看当下结构"）可改值。 */
export function StructuralVars({
  title,
  variables,
  editable = false,
  values,
  onChange,
}: {
  title: string;
  variables: StateVar[];
  editable?: boolean;
  values?: Record<string, number>;
  onChange?: (id: string, v: number) => void;
}) {
  return (
    <details className="hc hc-card overflow-hidden">
      <summary className="px-5 py-3.5 text-sm font-medium hc-ink hover:bg-[#f6f8fc] flex items-center justify-between">
        <span>{title}</span>
        <span className="hc-muted text-xs">▾</span>
      </summary>
      <div className="px-5 pb-4 grid grid-cols-1 sm:grid-cols-3 gap-x-5 gap-y-1.5 text-sm border-t border-[var(--line)] pt-3">
        {variables.map((v) => (
          <div
            key={v.id}
            className="flex items-center justify-between py-1.5 border-b border-[var(--line)]"
          >
            <span className="hc-muted flex items-baseline gap-2 min-w-0">
              <span className="font-mono text-xs opacity-60">{v.id}</span>
              <span className="truncate text-xs">{v.name}</span>
            </span>
            {editable ? (
              <input
                type="number"
                step="0.01"
                value={values?.[v.id] ?? v.value ?? 0}
                onChange={(e) => onChange?.(v.id, parseFloat(e.target.value))}
                className="hc-num w-20 px-2 py-1 text-right font-mono text-sm rounded border border-[var(--line)] focus:border-[var(--accent)] focus:outline-none"
              />
            ) : (
              <span className="hc-num font-mono text-sm hc-ink">
                {fmt(v.value)}
              </span>
            )}
          </div>
        ))}
      </div>
    </details>
  );
}
