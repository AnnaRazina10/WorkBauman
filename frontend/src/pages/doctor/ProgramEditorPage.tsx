// UI-09 «Программа и этапы»: формирование и корректировка программы восстановления.
// Изменения текущего этапа действуют со следующего дня; сохраненная история не удаляется.
import React, { useEffect, useState } from "react";
import { doctorApi, programApi } from "../../api";
import { ApiError } from "../../api/client";
import type { Activity, Case, Stage } from "../../api/types";
import { Alert, FieldError, Loading, METRICS, OPERATORS, PageHead, STAGE_STATUS, dmy, num, periodicity } from "../../components/ui";
import { go } from "../../hooks/useRoute";

type Errors = Record<string, string>;
const errOf = (e: unknown, setErr: (x: Errors) => void, setGlobal: (s: string) => void) => {
  const ae = e as ApiError;
  if (ae.field) setErr({ [ae.field]: ae.message }); else setGlobal(ae.message);
};

function ActivityForm({ init, onSave, onCancel }: { init?: Activity; onSave: (d: Record<string, unknown>) => Promise<void>; onCancel: () => void }) {
  const [d, setD] = useState({ name: init?.name || "", periodicity_days: String(init?.periodicity_days || 1), volume: init?.volume || "", comment: init?.comment || "" });
  const [err, setErr] = useState<Errors>({});
  const [g, setG] = useState("");
  const save = async () => {
    setErr({}); setG("");
    try { await onSave({ ...d, periodicity_days: d.periodicity_days === "" ? null : Number(d.periodicity_days) }); }
    catch (e) { errOf(e, setErr, setG); }
  };
  return (
    <div className="inline-form form-grid">
      <div><label>Мероприятие</label><input value={d.name} onChange={(e) => setD({ ...d, name: e.target.value })} /><FieldError text={err.name} /></div>
      <div><label>Периодичность, дней</label><input type="number" min={1} max={30} value={d.periodicity_days} onChange={(e) => setD({ ...d, periodicity_days: e.target.value })} /><FieldError text={err.periodicity_days} /></div>
      <div><label>Объем</label><input value={d.volume} onChange={(e) => setD({ ...d, volume: e.target.value })} /><FieldError text={err.volume} /></div>
      <div><label>Комментарий</label><input value={d.comment} onChange={(e) => setD({ ...d, comment: e.target.value })} /></div>
      {g && <Alert>{g}</Alert>}
      <div className="actions"><button className="btn primary small" onClick={save}>Сохранить</button><button className="btn ghost small" onClick={onCancel}>Отмена</button></div>
    </div>
  );
}

function CriterionForm({ stageId, onDone }: { stageId: number; onDone: () => void }) {
  const [d, setD] = useState({ metric: "pain", operator: "<=", target_value: "", is_required: true });
  const [err, setErr] = useState<Errors>({});
  const [g, setG] = useState("");
  const save = async () => {
    setErr({}); setG("");
    try {
      await programApi.addCriterion(stageId, { ...d, target_value: d.target_value === "" ? null : Number(d.target_value) });
      setD({ ...d, target_value: "" }); onDone();
    } catch (e) { errOf(e, setErr, setG); }
  };
  return (
    <div className="inline-form row-form">
      <select value={d.metric} onChange={(e) => setD({ ...d, metric: e.target.value })}>
        {Object.entries(METRICS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
      </select>
      <select value={d.operator} onChange={(e) => setD({ ...d, operator: e.target.value })}>{OPERATORS.map((o) => <option key={o}>{o}</option>)}</select>
      <input type="number" placeholder="Значение" value={d.target_value} onChange={(e) => setD({ ...d, target_value: e.target.value })} />
      <label className="check"><input type="checkbox" checked={d.is_required} onChange={(e) => setD({ ...d, is_required: e.target.checked })} />обязательный</label>
      <button className="btn small" onClick={save}>Добавить критерий</button>
      <FieldError text={err.target_value || err.metric || err.operator || g} />
    </div>
  );
}

function StageCard({ s, onChanged, setMsg }: { s: Stage; onChanged: () => void; setMsg: (m: string) => void }) {
  const [edit, setEdit] = useState<number | "new" | null>(null);
  const [showClosed, setShowClosed] = useState(false);
  const editable = s.status !== "completed";
  const acts = s.activities.filter((a) => showClosed || !a.is_closed);
  return (
    <section className={"card stage-card " + s.status}>
      <div className="stage-head">
        <h3>Этап {s.order_no}. {s.title}</h3>
        <span className={"badge " + (s.status === "current" ? "ok" : "muted")}>{STAGE_STATUS[s.status]}</span>
        <span className="muted-text">план {s.planned_days} дн.{s.started_at ? ` · начат ${dmy(s.started_at)}` : ""}{s.completed_at ? ` · завершен ${dmy(s.completed_at)}` : ""}</span>
        {s.status === "planned" && <button className="btn ghost small" onClick={async () => { await programApi.deleteStage(s.id); onChanged(); }}>Удалить этап</button>}
      </div>
      {s.description && <p className="muted-text">{s.description}</p>}
      <h4>Мероприятия</h4>
      <table>
        <thead><tr><th>Мероприятие</th><th>Периодичность</th><th>Объем</th><th>Действует</th><th /></tr></thead>
        <tbody>
          {acts.map((a) => edit === a.id ? (
            <tr key={a.id}><td colSpan={5}><ActivityForm init={a} onCancel={() => setEdit(null)} onSave={async (d) => {
              await programApi.updateActivity(a.id, d); setEdit(null);
              setMsg(s.status === "current" ? "Изменение мероприятия вступит в силу со следующего дня. История выполнения сохранена." : "Мероприятие изменено.");
              onChanged();
            }} /></td></tr>
          ) : (
            <tr key={a.id} className={a.is_closed ? "closed" : ""}>
              <td>{a.name}{a.comment ? <div className="small-text">{a.comment}</div> : null}</td>
              <td>{periodicity(a.periodicity_days)}</td><td>{a.volume}</td>
              <td className="small-text">{a.valid_from ? `с ${dmy(a.valid_from)}` : "весь этап"}{a.valid_to ? ` по ${dmy(a.valid_to)}` : ""}</td>
              <td className="actions-cell">{editable && !a.is_closed && <>
                <button className="btn ghost small" onClick={() => setEdit(a.id)}>Изменить</button>
                <button className="btn ghost small" onClick={async () => { await programApi.closeActivity(a.id); setMsg("Мероприятие отменено. Выполненные ранее записи сохранены."); onChanged(); }}>Отменить</button>
              </>}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="row-actions">
        {editable && edit !== "new" && <button className="btn small" onClick={() => setEdit("new")}>Добавить мероприятие</button>}
        {s.activities.some((a) => a.is_closed) && <label className="check"><input type="checkbox" checked={showClosed} onChange={(e) => setShowClosed(e.target.checked)} />показать отмененные и прежние версии</label>}
      </div>
      {edit === "new" && <ActivityForm onCancel={() => setEdit(null)} onSave={async (d) => { await programApi.addActivity(s.id, d); setEdit(null); onChanged(); }} />}
      <h4>Критерии перехода на следующий этап</h4>
      <table>
        <thead><tr><th>Показатель</th><th>Условие</th><th>Вид</th><th /></tr></thead>
        <tbody>
          {s.criteria.map((c) => (
            <tr key={c.id}><td>{c.metric_title}</td><td>{c.operator} {num(c.target_value)}</td><td>{c.is_required ? "обязательный" : "необязательный"}</td>
              <td className="actions-cell">{editable && <button className="btn ghost small" onClick={async () => { await programApi.deleteCriterion(c.id); onChanged(); }}>Удалить</button>}</td></tr>
          ))}
        </tbody>
      </table>
      {editable && <CriterionForm stageId={s.id} onDone={onChanged} />}
    </section>
  );
}

export default function ProgramEditorPage({ id }: { id: number }) {
  const [c, setCase] = useState<Case | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [stage, setStage] = useState({ title: "", description: "", planned_days: "14" });
  const [stageErr, setStageErr] = useState<Errors>({});
  const [rule, setRule] = useState({ kind: "threshold", metric: "pain", operator: ">=", threshold: "", window_size: "3", message: "" });
  const [ruleErr, setRuleErr] = useState<Errors>({});
  const load = () => doctorApi.getCase(id).then(setCase).catch((e) => setError(e.message));
  useEffect(() => { load(); }, [id]);
  if (!c) return error ? <Alert>{error}</Alert> : <Loading />;
  if (!c.program) { go(`/cases/${id}`); return null; }
  const p = c.program;
  const addStage = async () => {
    setStageErr({});
    try {
      await programApi.addStage(p.id, { ...stage, planned_days: stage.planned_days === "" ? null : Number(stage.planned_days) });
      setStage({ title: "", description: "", planned_days: "14" }); load();
    } catch (e) { errOf(e, setStageErr, setError); }
  };
  const addRule = async () => {
    setRuleErr({});
    try {
      await programApi.addRule(p.id, {
        ...rule, threshold: rule.kind === "threshold" && rule.threshold !== "" ? Number(rule.threshold) : null,
        operator: rule.kind === "threshold" ? rule.operator : null, window_size: rule.kind === "trend" ? Number(rule.window_size) : null,
      });
      setRule({ ...rule, threshold: "", message: "" }); load();
    } catch (e) { errOf(e, setRuleErr, setError); }
  };
  return (
    <>
      <PageHead title="Программа и этапы" sub={`${c.athlete.full_name} · цель: ${p.goal}`}>
        <button className="btn small" onClick={() => go(`/cases/${id}`)}>К случаю восстановления</button>
      </PageHead>
      {msg && <Alert kind="ok">{msg}</Alert>}
      {error && <Alert>{error}</Alert>}
      {p.stages.map((s) => <StageCard key={s.id} s={s} onChanged={load} setMsg={setMsg} />)}
      <section className="card form-grid">
        <h3 className="span2">Добавление этапа</h3>
        <div><label>Название этапа</label><input value={stage.title} onChange={(e) => setStage({ ...stage, title: e.target.value })} /><FieldError text={stageErr.title} /></div>
        <div><label>Плановая длительность, дней</label><input type="number" min={1} value={stage.planned_days} onChange={(e) => setStage({ ...stage, planned_days: e.target.value })} /><FieldError text={stageErr.planned_days} /></div>
        <div className="span2"><label>Описание</label><textarea rows={2} value={stage.description} onChange={(e) => setStage({ ...stage, description: e.target.value })} /></div>
        <div className="actions"><button className="btn primary" onClick={addStage}>Добавить этап</button></div>
      </section>
      <section className="card">
        <h3>Условия формирования предупреждений</h3>
        <table>
          <thead><tr><th>Условие</th><th>Сообщение</th><th /></tr></thead>
          <tbody>
            {p.rules.filter((r) => r.is_active).map((r) => (
              <tr key={r.id}><td>{r.condition}</td><td>{r.message}</td>
                <td className="actions-cell"><button className="btn ghost small" onClick={async () => { await programApi.deleteRule(r.id); load(); }}>Удалить</button></td></tr>
            ))}
          </tbody>
        </table>
        <div className="inline-form form-grid">
          <div><label>Вид условия</label>
            <select value={rule.kind} onChange={(e) => setRule({ ...rule, kind: e.target.value })}>
              <option value="threshold">пороговое значение</option><option value="trend">ухудшение подряд</option>
            </select></div>
          <div><label>Показатель</label>
            <select value={rule.metric} onChange={(e) => setRule({ ...rule, metric: e.target.value })}>
              {Object.entries(METRICS).filter(([k]) => k !== "adherence").map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select></div>
          {rule.kind === "threshold" ? <>
            <div><label>Оператор</label><select value={rule.operator} onChange={(e) => setRule({ ...rule, operator: e.target.value })}>{OPERATORS.map((o) => <option key={o}>{o}</option>)}</select></div>
            <div><label>Пороговое значение</label><input type="number" value={rule.threshold} onChange={(e) => setRule({ ...rule, threshold: e.target.value })} /><FieldError text={ruleErr.threshold} /></div>
          </> : <div><label>Число записей подряд</label><input type="number" min={2} max={10} value={rule.window_size} onChange={(e) => setRule({ ...rule, window_size: e.target.value })} /><FieldError text={ruleErr.window_size} /></div>}
          <div className="span2"><label>Текст предупреждения</label><input value={rule.message} onChange={(e) => setRule({ ...rule, message: e.target.value })} /><FieldError text={ruleErr.message} /></div>
          <div className="actions"><button className="btn primary small" onClick={addRule}>Добавить условие</button></div>
        </div>
      </section>
    </>
  );
}
