// Ход восстановления за период (общий для спортсмена и врача): процент выполнения, график, история.
import React from "react";
import type { Progress } from "../api/types";
import { Bar, LineChart, STAGE_STATUS, Stat, dmy, hm, num } from "./ui";

export default function ProgressView({ data, compact = false }: { data: Progress; compact?: boolean }) {
  const dates = data.diary.map((d) => d.entry_date);
  return (
    <>
      <div className="stats">
        <Stat label="Выполнение за период" value={data.adherence === null ? "—" : num(data.adherence) + " %"}
          hint={data.adherence === null ? "нет запланированных мероприятий" : `выполнено ${data.done} из ${data.planned}`}
          tone={data.adherence !== null && data.adherence < 60 ? "bad" : "ok"} />
        <Stat label="Записей дневника" value={String(data.diary.length)} />
        <Stat label="Средняя боль" value={data.diary.length ? num(data.diary.reduce((s, d) => s + d.pain_level, 0) / data.diary.length) : "—"} />
        <Stat label="Переходов между этапами" value={String(data.transitions.length)} />
      </div>
      <Bar value={data.adherence} />
      <div className={compact ? "" : "grid2 wide-left"}>
        <section className="card">
          <h3>Динамика показателей</h3>
          <LineChart dates={dates} series={[
            { name: "Боль", values: data.diary.map((d) => d.pain_level) },
            { name: "Отечность", values: data.diary.map((d) => d.swelling_level) },
            { name: "Самочувствие", values: data.diary.map((d) => d.well_being) },
          ]} />
        </section>
        {!compact && (
          <section className="card">
            <h3>История этапов</h3>
            <ol className="stages">
              {data.stages.map((s) => (
                <li key={s.order_no} className={s.status}>
                  <div className="stage-title">{s.title}</div>
                  <div className="muted-text">{STAGE_STATUS[s.status]}{s.started_at ? ` · ${dmy(s.started_at)}` : ""}{s.completed_at ? ` – ${dmy(s.completed_at)}` : ""}</div>
                </li>
              ))}
            </ol>
            {data.transitions.map((t, i) => (
              <div key={i} className="note">{dmy(t.decided_at)}: переход «{t.from}» → «{t.to || "программа завершена"}». {t.comment || ""}</div>
            ))}
          </section>
        )}
      </div>
      <div className="grid2">
        <section className="card">
          <h3>История выполнения назначений</h3>
          <table>
            <thead><tr><th>Дата</th><th>Мероприятие</th><th>Объем</th><th>Отмечено</th></tr></thead>
            <tbody>
              {data.completions.slice(0, compact ? 8 : 15).map((c, i) => (
                <tr key={i}><td>{dmy(c.plan_date)}</td><td>{c.activity}</td><td>{c.volume}</td><td>{hm(c.completed_at)}</td></tr>
              ))}
            </tbody>
          </table>
        </section>
        <section className="card">
          <h3>История дневника</h3>
          <table>
            <thead><tr><th>Дата</th><th>Боль</th><th>Отеч.</th><th>Самоч.</th><th>Комментарий</th></tr></thead>
            <tbody>
              {[...data.diary].reverse().slice(0, compact ? 8 : 15).map((d) => (
                <tr key={d.id}><td>{dmy(d.entry_date)}</td><td>{d.pain_level}</td><td>{d.swelling_level}</td><td>{d.well_being}</td>
                  <td className="small-text">{d.comment || ""}</td></tr>
              ))}
            </tbody>
          </table>
        </section>
      </div>
    </>
  );
}
