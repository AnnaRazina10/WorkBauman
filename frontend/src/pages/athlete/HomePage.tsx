// UI-01 «Главная» спортсмена: текущий этап, мероприятия на сегодня, показатели и готовность этапа.
import React, { useEffect, useState } from "react";
import { athleteApi } from "../../api";
import type { Case, DiaryEntry, TodayItem } from "../../api/types";
import { Alert, Bar, Loading, PageHead, Stat, StateBadge, dmy, hm, num, todayIso } from "../../components/ui";

export default function HomePage() {
  const [c, setCase] = useState<Case | null>(null);
  const [items, setItems] = useState<TodayItem[]>([]);
  const [last, setLast] = useState<DiaryEntry | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  const load = () =>
    Promise.all([athleteApi.myCase(), athleteApi.today(), athleteApi.diary()])
      .then(([cs, t, d]) => { setCase(cs); setItems(t); setLast(d[0] || null); })
      .catch((e) => setError(e.message));
  useEffect(() => { load(); }, []);

  const done = async (it: TodayItem) => {
    setError(null);
    try {
      await athleteApi.complete(it.activity_id, it.plan_date);
      setMsg(`Выполнение «${it.name}» отмечено. Проверка критериев этапа выполнена.`);
      load();
    } catch (e) { setError((e as Error).message); }
  };

  if (error && !c) return <Alert>{error}</Alert>;
  if (!c) return <Loading />;
  const stage = c.program?.stages.find((s) => s.status === "current");
  const p = c.analysis?.adherence ?? null;
  return (
    <>
      <PageHead title="Главная" sub={stage ? `Текущий этап ${stage.order_no} из ${c.program!.stages.length}: ${stage.title}` : "Программа восстановления еще не начата"} />
      <div className="stats">
        <Stat label="Выполнение этапа" value={p === null ? "—" : num(p) + " %"} tone={p !== null && p < 60 ? "bad" : "ok"} hint="выполнено от запланированного" />
        <Stat label="Боль" value={last ? `${last.pain_level}/10` : "—"} hint={last ? "запись от " + dmy(last.entry_date) : "нет записей"} />
        <Stat label="Отечность" value={last ? `${last.swelling_level}/10` : "—"} />
        <Stat label="Самочувствие" value={last ? `${last.well_being}/10` : "—"} />
      </div>
      {msg && <Alert kind="ok">{msg}</Alert>}
      {error && <Alert>{error}</Alert>}
      <div className="grid2">
        <section className="card">
          <h3>Мероприятия на сегодня, {dmy(todayIso())}</h3>
          {!items.length && <div className="muted-text">На сегодня мероприятий нет.</div>}
          <ul className="tasks">
            {items.map((it) => (
              <li key={it.activity_id} className={it.done ? "done" : ""}>
                <div>
                  <div className="task-name">{it.name}</div>
                  <div className="muted-text">{it.volume}{it.comment ? " · " + it.comment : ""}</div>
                </div>
                {it.done ? <span className="badge ok">выполнено {it.completed_at ? hm(it.completed_at) : ""}</span>
                  : <button className="btn primary small" onClick={() => done(it)}>Выполнено</button>}
              </li>
            ))}
          </ul>
        </section>
        <section className="card">
          <h3>Готовность этапа</h3>
          {stage?.criteria.map((cr) => (
            <div className="crit" key={cr.id}>
              <span>{cr.metric_title} {cr.operator} {num(cr.target_value)}{cr.is_required ? "" : " (необяз.)"}</span>
              <span className="crit-fact">факт: {num(cr.actual_value)}</span>
              <StateBadge state={cr.state} title={cr.state_title} />
            </div>
          ))}
          <Bar value={p} />
          <div className="note">Система проверяет критерии после каждой записи дневника и отметки выполнения. Решение о переходе на следующий этап принимает врач.</div>
        </section>
      </div>
    </>
  );
}
