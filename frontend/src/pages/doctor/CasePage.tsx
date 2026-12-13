// UI-08 «Случай восстановления»: ход восстановления спортсмена, результаты проверки критериев,
// предупреждения и подтверждение перехода на следующий этап.
import React, { useEffect, useState } from "react";
import { doctorApi, noticeApi } from "../../api";
import { ApiError } from "../../api/client";
import type { Case, Progress } from "../../api/types";
import ProgressView from "../../components/ProgressView";
import { Alert, FieldError, Loading, PageHead, StateBadge, dmy, hm, num, shiftIso, todayIso } from "../../components/ui";
import { go } from "../../hooks/useRoute";

export default function CasePage({ id }: { id: number }) {
  const [c, setCase] = useState<Case | null>(null);
  const [pr, setPr] = useState<Progress | null>(null);
  const [period, setPeriod] = useState({ from: shiftIso(todayIso(), -13), to: todayIso() });
  const [panel, setPanel] = useState(false);
  const [comment, setComment] = useState("");
  const [goal, setGoal] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const load = () => {
    doctorApi.getCase(id).then(setCase).catch((e) => setError(e.message));
    doctorApi.progress(id, period.from, period.to).then(setPr).catch((e) => setError(e.message));
  };
  useEffect(load, [id]);

  const analyze = async () => { await doctorApi.analyze(id); setMsg("Проверка критериев выполнена."); load(); };
  const confirm = async () => {
    try {
      const r = await doctorApi.transition(id, comment.trim());
      setPanel(false); setComment("");
      setMsg(r.case_status === "completed" ? "Программа восстановления завершена." : "Переход на следующий этап подтвержден.");
      load();
    } catch (e) { setError((e as ApiError).message); }
  };
  const createProgram = async () => {
    try { await doctorApi.createProgram(id, goal); go(`/cases/${id}/program`); } catch (e) { setError((e as ApiError).message); }
  };

  if (!c) return error ? <Alert>{error}</Alert> : <Loading />;
  const stages = c.program?.stages || [];
  const cur = stages.find((s) => s.status === "current");
  const next = cur ? stages.find((s) => s.order_no > cur.order_no) : undefined;
  const notices = (c.notifications || []).filter((n) => !n.is_read);
  return (
    <>
      <PageHead title={c.athlete.full_name} sub={`${c.injury_name} · травма ${dmy(c.injury_date)} · восстановление с ${dmy(c.start_date)}`}>
        {c.program && <button className="btn small" onClick={() => go(`/cases/${id}/program`)}>Программа и этапы</button>}
        {cur && <button className="btn small" onClick={analyze}>Проверить сейчас</button>}
        {cur && <button className="btn primary small" onClick={() => setPanel(true)}>Подтвердить переход</button>}
      </PageHead>
      {msg && <Alert kind="ok">{msg}</Alert>}
      {error && <Alert>{error}</Alert>}
      {!c.program && (
        <section className="card form-grid">
          <h3>Создание программы восстановления</h3>
          <div className="span2"><label>Цель программы</label><textarea rows={2} value={goal} onChange={(e) => setGoal(e.target.value)} /></div>
          <div className="actions"><button className="btn primary" onClick={createProgram}>Создать программу</button></div>
        </section>
      )}
      {panel && cur && (
        <section className="card panel">
          <h3>Подтверждение перехода: «{cur.title}» → {next ? `«${next.title}»` : "завершение программы"}</h3>
          {!c.analysis?.all_required_met && <Alert kind="warn">Не все обязательные критерии текущего этапа выполнены. Переход выполняется под ответственность врача.</Alert>}
          <label>Комментарий врача</label>
          <textarea rows={2} value={comment} onChange={(e) => setComment(e.target.value)} />
          <FieldError text={null} />
          <div className="actions"><button className="btn primary" onClick={confirm}>Подтвердить</button><button className="btn ghost" onClick={() => setPanel(false)}>Отмена</button></div>
        </section>
      )}
      {cur && (
        <div className="grid2">
          <section className="card">
            <h3>Проверка критериев этапа {cur.order_no} «{cur.title}»</h3>
            <div className="muted-text">
              {c.analysis ? `Последняя проверка ${dmy(c.analysis.created_at)} ${hm(c.analysis.created_at)} (${c.analysis.trigger.toLowerCase()}). Выполнение этапа: ${c.analysis.adherence === null ? "не рассчитывается" : num(c.analysis.adherence) + " %"}.` : "Проверка еще не выполнялась."}
            </div>
            <table>
              <thead><tr><th>Показатель и условие</th><th>Факт</th><th>Состояние</th></tr></thead>
              <tbody>
                {cur.criteria.map((cr) => (
                  <tr key={cr.id}><td>{cr.metric_title} {cr.operator} {num(cr.target_value)}{cr.is_required ? "" : " (необяз.)"}</td>
                    <td>{num(cr.actual_value)}</td><td><StateBadge state={cr.state} title={cr.state_title} /></td></tr>
                ))}
              </tbody>
            </table>
            {c.analysis?.all_required_met
              ? <Alert kind="ok">Все обязательные критерии выполнены. Решение о переходе принимает врач.</Alert>
              : <div className="note">Переход на следующий этап выполняется только после подтверждения врача.</div>}
          </section>
          <section className="card">
            <h3>Непрочитанные предупреждения и сообщения</h3>
            {!notices.length && <div className="muted-text">Нет.</div>}
            {notices.map((n) => (
              <div key={n.id} className={"notice small " + n.kind}>
                <div className="notice-head"><span className={"badge " + (n.kind === "warning" ? "bad" : "ok")}>{n.kind === "warning" ? "Предупреждение" : "Этап выполнен"}</span>
                  <span className="muted-text">{dmy(n.source_date)}</span></div>
                <div>{n.message}</div>
                <button className="btn ghost small" onClick={async () => { await noticeApi.read(n.id); load(); }}>Отметить прочитанным</button>
              </div>
            ))}
          </section>
        </div>
      )}
      <div className="period-bar">
        <span>Период:</span>
        <input type="date" value={period.from} onChange={(e) => setPeriod({ ...period, from: e.target.value })} />
        <span>–</span>
        <input type="date" value={period.to} onChange={(e) => setPeriod({ ...period, to: e.target.value })} />
        <button className="btn small" onClick={load}>Показать</button>
      </div>
      {pr && <ProgressView data={pr} compact />}
    </>
  );
}
