// Общие элементы интерфейса: заголовок формы, шкала 0–10, состояние критерия, сообщения, график, полоса прогресса.
import React from "react";

export const METRICS: Record<string, string> = { pain: "Боль", swelling: "Отечность", well_being: "Самочувствие", adherence: "Выполнение, %" };
export const OPERATORS = ["<=", "<", ">=", ">", "="];
export const STAGE_STATUS: Record<string, string> = { planned: "запланирован", current: "текущий", completed: "завершен" };

export const num = (v: number | null | undefined, d = 1) =>
  v === null || v === undefined ? "—" : (Number.isInteger(v) ? String(v) : v.toFixed(d).replace(".", ","));
export const dmy = (iso: string | null) => {
  if (!iso) return "—";
  const d = new Date(iso.length === 10 ? iso + "T00:00:00" : iso);
  return d.toLocaleDateString("ru-RU");
};
export const hm = (iso: string) => new Date(iso).toLocaleTimeString("ru-RU", { hour: "2-digit", minute: "2-digit" });
export const todayIso = () => {
  const d = new Date();
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
};
export const shiftIso = (iso: string, days: number) => {
  const d = new Date(iso + "T12:00:00");
  d.setDate(d.getDate() + days);
  return d.toISOString().slice(0, 10);
};
export const periodicity = (k: number) => (k === 1 ? "ежедневно" : `раз в ${k} дн.`);

export function PageHead({ title, sub, children }: { title: string; sub?: string; children?: React.ReactNode }) {
  return (
    <div className="page-head">
      <div>
        <h1>{title}</h1>
        {sub && <div className="sub">{sub}</div>}
      </div>
      {children && <div className="head-actions">{children}</div>}
    </div>
  );
}

export function StateBadge({ state, title }: { state: string | null; title?: string | null }) {
  if (!state) return <span className="badge muted">не проверялся</span>;
  const cls: Record<string, string> = { met: "ok", not_met: "bad", no_data: "muted" };
  return <span className={"badge " + (cls[state] || "muted")}>{title}</span>;
}

export function Scale({ value, onChange, from = 0, to = 10, invert = false }: {
  value: number | null; onChange: (v: number) => void; from?: number; to?: number; invert?: boolean;
}) {
  const items: number[] = [];
  for (let i = from; i <= to; i++) items.push(i);
  return (
    <div className={"scale" + (invert ? " invert" : "")}>
      {items.map((i) => (
        <button type="button" key={i} className={value === i ? "on" : ""} onClick={() => onChange(i)}>{i}</button>
      ))}
    </div>
  );
}

export function FieldError({ text }: { text?: string | null }) {
  return text ? <div className="field-error">{text}</div> : null;
}

export function Alert({ kind = "error", children }: { kind?: "error" | "info" | "warn" | "ok"; children: React.ReactNode }) {
  return <div className={"alert " + kind}>{children}</div>;
}

export function Loading() {
  return <div className="loading">Загрузка…</div>;
}

export function Bar({ value }: { value: number | null }) {
  const v = value === null ? 0 : Math.max(0, Math.min(100, value));
  return <div className="bar"><div style={{ width: v + "%" }} /></div>;
}

export function Stat({ label, value, hint, tone }: { label: string; value: string; hint?: string; tone?: "ok" | "warn" | "bad" }) {
  return (
    <div className={"stat " + (tone || "")}>
      <div className="stat-label">{label}</div>
      <div className="stat-value">{value}</div>
      {hint && <div className="stat-hint">{hint}</div>}
    </div>
  );
}

const COLORS = ["#C0664B", "#3E7CB1", "#3E6B57"];

export function LineChart({ series, dates, min = 0, max = 10, height = 220 }: {
  series: { name: string; values: (number | null)[] }[]; dates: string[]; min?: number; max?: number; height?: number;
}) {
  const w = 620, h = height, l = 34, r = 12, t = 14, b = 28;
  if (!dates.length) return <div className="muted-text">Нет записей дневника за период</div>;
  const x = (i: number) => l + (dates.length === 1 ? (w - l - r) / 2 : (i * (w - l - r)) / (dates.length - 1));
  const y = (v: number) => t + ((max - v) / (max - min)) * (h - t - b);
  const ticks = [0, 2, 4, 6, 8, 10].filter((v) => v >= min && v <= max);
  return (
    <div>
      <svg viewBox={`0 0 ${w} ${h}`} className="chart">
        {ticks.map((v) => (
          <g key={v}>
            <line x1={l} x2={w - r} y1={y(v)} y2={y(v)} stroke="#ECE5DA" />
            <text x={l - 6} y={y(v) + 4} textAnchor="end" fontSize="11" fill="#7A746C">{v}</text>
          </g>
        ))}
        {series.map((s, si) => (
          <g key={s.name}>
            <polyline fill="none" stroke={COLORS[si]} strokeWidth="2.2"
              points={s.values.map((v, i) => (v === null ? "" : `${x(i)},${y(v)}`)).filter(Boolean).join(" ")} />
            {s.values.map((v, i) => (v === null ? null : <circle key={i} cx={x(i)} cy={y(v)} r="2.6" fill={COLORS[si]} />))}
          </g>
        ))}
        <text x={l} y={h - 8} fontSize="11" fill="#7A746C">{dmy(dates[0]).slice(0, 5)}</text>
        <text x={w - r} y={h - 8} fontSize="11" fill="#7A746C" textAnchor="end">{dmy(dates[dates.length - 1]).slice(0, 5)}</text>
      </svg>
      <div className="legend">
        {series.map((s, si) => <span key={s.name}><i style={{ background: COLORS[si] }} />{s.name}</span>)}
      </div>
    </div>
  );
}
