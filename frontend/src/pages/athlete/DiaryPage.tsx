// UI-03 «Дневник состояния»: ввод боли, отечности, самочувствия и комментария; история записей.
import React, { useEffect, useState } from "react";
import { athleteApi } from "../../api";
import { ApiError } from "../../api/client";
import type { DiaryEntry } from "../../api/types";
import { Alert, FieldError, PageHead, Scale, dmy, todayIso } from "../../components/ui";

type Form = { entry_date: string; pain_level: number | null; swelling_level: number | null; well_being: number | null; comment: string };
const EMPTY: Form = { entry_date: todayIso(), pain_level: null, swelling_level: null, well_being: null, comment: "" };
const TITLES: Record<string, string> = { pain_level: "уровень боли", swelling_level: "уровень отечности", well_being: "общее самочувствие" };

export function validateDiary(f: Form): Record<string, string> {
  const errors: Record<string, string> = {};
  for (const k of ["pain_level", "swelling_level", "well_being"] as const) {
    const v = f[k];
    if (v === null) errors[k] = `Укажите ${TITLES[k]}.`;
    else if (!Number.isInteger(v) || v < 0 || v > 10) errors[k] = `Значение «${TITLES[k]}» должно быть целым числом от 0 до 10.`;
  }
  if (!f.entry_date) errors.entry_date = "Укажите дату записи.";
  else if (f.entry_date > todayIso()) errors.entry_date = "Дата записи не может быть позже текущей даты.";
  return errors;
}

export default function DiaryPage() {
  const [form, setForm] = useState<Form>(EMPTY);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [history, setHistory] = useState<DiaryEntry[]>([]);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const load = () => athleteApi.diary().then(setHistory).catch((e) => setError(e.message));
  useEffect(() => { load(); }, []);

  const set = (k: keyof Form, v: number | string) => {
    setForm({ ...form, [k]: v });
    setErrors({ ...errors, [k]: "" });
  };
  const submit = async () => {
    setMsg(null); setError(null);
    const e = validateDiary(form);
    setErrors(e);
    if (Object.values(e).some(Boolean)) return;
    try {
      const res = await athleteApi.saveDiary({ ...form, comment: form.comment.trim() || null });
      setMsg(`Запись за ${dmy(res.entry.entry_date)} сохранена. Критерии текущего этапа проверены.`);
      setForm({ ...EMPTY, entry_date: todayIso() });
      load();
    } catch (err) {
      const ae = err as ApiError;
      if (ae.field) setErrors({ [ae.field]: ae.message });
      else setError(ae.message);
    }
  };

  return (
    <>
      <PageHead title="Дневник состояния" sub="Оцените показатели по шкале от 0 до 10" />
      <div className="grid2 wide-left">
        <section className="card">
          <h3>Новая запись</h3>
          <label>Дата</label>
          <input type="date" value={form.entry_date} max={todayIso()} onChange={(e) => set("entry_date", e.target.value)} />
          <FieldError text={errors.entry_date} />
          <label>Боль: 0 – нет боли, 10 – максимальная</label>
          <Scale value={form.pain_level} onChange={(v) => set("pain_level", v)} />
          <FieldError text={errors.pain_level} />
          <label>Отечность: 0 – нет отека, 10 – выраженный</label>
          <Scale value={form.swelling_level} onChange={(v) => set("swelling_level", v)} />
          <FieldError text={errors.swelling_level} />
          <label>Общее самочувствие: 0 – очень плохое, 10 – отличное</label>
          <Scale value={form.well_being} onChange={(v) => set("well_being", v)} invert />
          <FieldError text={errors.well_being} />
          <label>Комментарий</label>
          <textarea rows={3} maxLength={1000} value={form.comment} placeholder="Например: после упражнений боль не усилилась"
            onChange={(e) => set("comment", e.target.value)} />
          {msg && <Alert kind="ok">{msg}</Alert>}
          {error && <Alert>{error}</Alert>}
          <button className="btn primary" onClick={submit}>Сохранить запись</button>
        </section>
        <section className="card">
          <h3>История записей</h3>
          <table>
            <thead><tr><th>Дата</th><th>Боль</th><th>Отеч.</th><th>Самоч.</th><th>Комментарий</th></tr></thead>
            <tbody>
              {history.slice(0, 14).map((e) => (
                <tr key={e.id}><td>{dmy(e.entry_date)}</td><td>{e.pain_level}</td><td>{e.swelling_level}</td><td>{e.well_being}</td>
                  <td className="small-text">{e.comment || ""}</td></tr>
              ))}
            </tbody>
          </table>
          {history.length > 14 && <div className="muted-text">Полная история – в разделе «Ход восстановления».</div>}
        </section>
      </div>
    </>
  );
}
