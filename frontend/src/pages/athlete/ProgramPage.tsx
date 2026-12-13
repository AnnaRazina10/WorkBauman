// UI-02 «Программа восстановления»: случай, этапы, назначенные мероприятия и критерии текущего этапа.
import React, { useEffect, useState } from "react";
import { athleteApi } from "../../api";
import type { Case } from "../../api/types";
import { Alert, Loading, PageHead, STAGE_STATUS, StateBadge, dmy, num, periodicity } from "../../components/ui";

export default function ProgramPage() {
  const [c, setCase] = useState<Case | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { athleteApi.myCase().then(setCase).catch((e) => setError(e.message)); }, []);
  if (error) return <Alert>{error}</Alert>;
  if (!c) return <Loading />;
  const stages = c.program?.stages || [];
  const cur = stages.find((s) => s.status === "current");
  return (
    <>
      <PageHead title="Программа восстановления" sub={c.program?.goal || "Программа еще не создана врачом"} />
      <div className="stats">
        <div className="stat"><div className="stat-label">Травма</div><div className="stat-text">{c.injury_name}</div><div className="stat-hint">{dmy(c.injury_date)}</div></div>
        <div className="stat"><div className="stat-label">Начало восстановления</div><div className="stat-text">{dmy(c.start_date)}</div></div>
        <div className="stat"><div className="stat-label">Текущий этап</div><div className="stat-text">{cur ? `${cur.order_no} из ${stages.length}` : "—"}</div><div className="stat-hint">{cur ? "с " + dmy(cur.started_at) : ""}</div></div>
        <div className="stat"><div className="stat-label">Врач</div><div className="stat-text">{c.doctor}</div></div>
      </div>
      <div className="grid2">
        <section className="card">
          <h3>Этапы</h3>
          <ol className="stages">
            {stages.map((s) => (
              <li key={s.id} className={s.status}>
                <div className="stage-title">{s.title}</div>
                <div className="muted-text">{STAGE_STATUS[s.status]} · план {s.planned_days} дн.
                  {s.started_at ? ` · с ${dmy(s.started_at)}` : ""}{s.completed_at ? ` по ${dmy(s.completed_at)}` : ""}</div>
              </li>
            ))}
          </ol>
        </section>
        <section className="card">
          <h3>Критерии текущего этапа</h3>
          {!cur?.criteria.length && <div className="muted-text">Критерии не заданы.</div>}
          <table>
            <thead><tr><th>Критерий</th><th>Факт</th><th>Состояние</th></tr></thead>
            <tbody>
              {cur?.criteria.map((cr) => (
                <tr key={cr.id}><td>{cr.metric_title} {cr.operator} {num(cr.target_value)}{cr.is_required ? "" : " (необяз.)"}</td>
                  <td>{num(cr.actual_value)}</td><td><StateBadge state={cr.state} title={cr.state_title} /></td></tr>
              ))}
            </tbody>
          </table>
        </section>
      </div>
      <section className="card">
        <h3>Назначенные мероприятия текущего этапа</h3>
        <table>
          <thead><tr><th>Мероприятие</th><th>Периодичность</th><th>Объем</th><th>Комментарий врача</th><th>Ближайшее</th></tr></thead>
          <tbody>
            {cur?.activities.filter((a) => !a.is_closed).map((a) => (
              <tr key={a.id}><td>{a.name}</td><td>{periodicity(a.periodicity_days)}</td><td>{a.volume}</td>
                <td>{a.comment || "—"}{a.valid_from && cur.started_at && a.valid_from > cur.started_at ? ` (действует с ${dmy(a.valid_from)})` : ""}</td>
                <td>{dmy(a.next_date)}</td></tr>
            ))}
          </tbody>
        </table>
      </section>
    </>
  );
}
