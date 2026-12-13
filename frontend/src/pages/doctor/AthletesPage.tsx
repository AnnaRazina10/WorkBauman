// UI-07 «Спортсмены»: спортсмены врача, создание профиля, связывание учетной записи и регистрация случая.
import React, { useEffect, useState } from "react";
import { doctorApi } from "../../api";
import { ApiError } from "../../api/client";
import type { AthleteRow } from "../../api/types";
import { Alert, FieldError, Loading, PageHead, num, todayIso } from "../../components/ui";
import { go } from "../../hooks/useRoute";

type Mode = null | "new" | "link" | { athlete_id: number; full_name: string };

export default function AthletesPage() {
  const [rows, setRows] = useState<AthleteRow[] | null>(null);
  const [mode, setMode] = useState<Mode>(null);
  const [form, setForm] = useState<Record<string, string>>({});
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const load = () => doctorApi.athletes().then(setRows).catch((e) => setError(e.message));
  useEffect(() => { load(); }, []);
  const f = (k: string) => ({ value: form[k] || "", onChange: (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => setForm({ ...form, [k]: e.target.value }) });
  const fail = (e: unknown) => {
    const ae = e as ApiError;
    if (ae.field) setErrors({ [ae.field]: ae.message }); else setError(ae.message);
  };
  const open = (m: Mode) => { setMode(m); setErrors({}); setError(null); setMsg(null); setForm(typeof m === "object" && m ? { start_date: todayIso() } : {}); };

  const create = async () => {
    try {
      const r = await doctorApi.createAthlete({ full_name: form.full_name, login: form.login, birth_date: form.birth_date || null, sport: form.sport });
      setMsg(`Учетная запись создана. Логин: ${r.login}, пароль: ${r.password} (показывается один раз). Зарегистрируйте случай восстановления.`);
      const name = form.full_name;
      open({ athlete_id: r.athlete_id, full_name: name });
      setMsg(`Учетная запись создана. Логин: ${r.login}, пароль: ${r.password} (показывается один раз).`);
    } catch (e) { fail(e); }
  };
  const link = async () => {
    try {
      const r = await doctorApi.findAthlete(form.login || "");
      open({ athlete_id: r.athlete_id, full_name: r.full_name });
    } catch (e) { fail(e); }
  };
  const register = async () => {
    if (typeof mode !== "object" || !mode) return;
    try {
      const r = await doctorApi.registerCase({ athlete_id: mode.athlete_id, injury_name: form.injury_name, injury_date: form.injury_date || null,
        start_date: form.start_date || null, injury_details: form.injury_details || null });
      go(`/cases/${r.case_id}`);
    } catch (e) { fail(e); }
  };

  if (!rows) return error ? <Alert>{error}</Alert> : <Loading />;
  return (
    <>
      <PageHead title="Спортсмены" sub="Спортсмены, программы восстановления которых вы ведете">
        <button className="btn primary small" onClick={() => open("new")}>Добавить спортсмена</button>
        <button className="btn small" onClick={() => open("link")}>Связать учетную запись</button>
      </PageHead>
      {msg && <Alert kind="ok">{msg}</Alert>}
      {mode === "new" && (
        <section className="card form-grid">
          <h3>Новый спортсмен</h3>
          <div><label>ФИО</label><input {...f("full_name")} /><FieldError text={errors.full_name} /></div>
          <div><label>Логин</label><input {...f("login")} /><FieldError text={errors.login} /></div>
          <div><label>Дата рождения</label><input type="date" {...f("birth_date")} /><FieldError text={errors.birth_date} /></div>
          <div><label>Вид спорта</label><input {...f("sport")} /><FieldError text={errors.sport} /></div>
          <div className="actions"><button className="btn primary" onClick={create}>Создать</button><button className="btn ghost" onClick={() => open(null)}>Отмена</button></div>
        </section>
      )}
      {mode === "link" && (
        <section className="card form-grid">
          <h3>Связать существующую учетную запись</h3>
          <div><label>Логин спортсмена</label><input {...f("login")} /><FieldError text={errors.login} /></div>
          {error && <Alert>{error}</Alert>}
          <div className="actions"><button className="btn primary" onClick={link}>Найти</button><button className="btn ghost" onClick={() => open(null)}>Отмена</button></div>
        </section>
      )}
      {typeof mode === "object" && mode && (
        <section className="card form-grid">
          <h3>Регистрация случая восстановления: {mode.full_name}</h3>
          <div><label>Травма</label><input {...f("injury_name")} /><FieldError text={errors.injury_name} /></div>
          <div><label>Дата травмы</label><input type="date" {...f("injury_date")} /><FieldError text={errors.injury_date} /></div>
          <div><label>Начало восстановления</label><input type="date" {...f("start_date")} /><FieldError text={errors.start_date} /></div>
          <div className="span2"><label>Сведения о травме</label><textarea rows={2} {...f("injury_details")} /></div>
          {error && <Alert>{error}</Alert>}
          {errors.athlete_id && <Alert>{errors.athlete_id}</Alert>}
          <div className="actions"><button className="btn primary" onClick={register}>Зарегистрировать</button><button className="btn ghost" onClick={() => open(null)}>Отмена</button></div>
        </section>
      )}
      <section className="card">
        <table>
          <thead><tr><th>Спортсмен</th><th>Вид спорта</th><th>Травма</th><th>Текущий этап</th><th>Выполнение</th><th>Критерии</th><th>Новые</th><th></th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                <td>{r.full_name}<div className="muted-text">{r.login}</div></td>
                <td>{r.sport}</td>
                <td>{r.case?.injury_name || "—"}</td>
                <td>{r.case?.stage || (r.case?.status === "completed" ? "программа завершена" : "—")}</td>
                <td>{r.case ? (r.case.adherence === null ? "—" : num(r.case.adherence) + " %") : "—"}</td>
                <td>{r.case ? (r.case.ready ? <span className="badge ok">выполнены</span> : <span className="badge muted">не все</span>) : "—"}</td>
                <td>{r.case?.unread ? <span className="badge bad">{r.case.unread}</span> : "—"}</td>
                <td>{r.case && <button className="btn small" onClick={() => go(`/cases/${r.case!.id}`)}>Открыть</button>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </>
  );
}
