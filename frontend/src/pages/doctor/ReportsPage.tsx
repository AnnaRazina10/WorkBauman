// UI-10 «Отчеты»: формирование отчета о ходе восстановления в формате PDF.
import React, { useEffect, useState } from "react";
import { doctorApi } from "../../api";
import { ApiError } from "../../api/client";
import type { AthleteRow } from "../../api/types";
import { Alert, FieldError, PageHead, shiftIso, todayIso } from "../../components/ui";

export default function ReportsPage() {
  const [rows, setRows] = useState<AthleteRow[]>([]);
  const [caseId, setCaseId] = useState<number | null>(null);
  const [period, setPeriod] = useState({ from: shiftIso(todayIso(), -29), to: todayIso() });
  const [error, setError] = useState<string | null>(null);
  const [fieldError, setFieldError] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  useEffect(() => {
    doctorApi.athletes().then((r) => {
      const withCase = r.filter((x) => x.case);
      setRows(withCase);
      if (withCase.length) setCaseId(withCase[0].case!.id);
    }).catch((e) => setError(e.message));
  }, []);
  const build = async () => {
    setError(null); setFieldError(null); setMsg(null);
    if (!caseId) { setError("Выберите спортсмена."); return; }
    try {
      const { blob, filename } = await doctorApi.report(caseId, period.from, period.to);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = filename; a.click();
      URL.revokeObjectURL(url);
      setMsg(`Отчет сформирован: ${filename}`);
    } catch (e) {
      const ae = e as ApiError;
      if (ae.field === "date_from") setFieldError(ae.message); else setError(ae.message);
    }
  };
  return (
    <>
      <PageHead title="Отчеты" sub="Отчет о ходе восстановления в формате PDF" />
      <section className="card form-grid">
        <div className="span2"><label>Спортсмен и случай восстановления</label>
          <select value={caseId ?? ""} onChange={(e) => setCaseId(Number(e.target.value))}>
            {rows.map((r) => <option key={r.case!.id} value={r.case!.id}>{r.full_name} – {r.case!.injury_name}</option>)}
          </select>
        </div>
        <div><label>Начало периода</label><input type="date" value={period.from} onChange={(e) => setPeriod({ ...period, from: e.target.value })} />
          <FieldError text={fieldError} /></div>
        <div><label>Окончание периода</label><input type="date" value={period.to} onChange={(e) => setPeriod({ ...period, to: e.target.value })} /></div>
        {error && <Alert>{error}</Alert>}
        {msg && <Alert kind="ok">{msg}</Alert>}
        <div className="actions"><button className="btn primary" onClick={build}>Сформировать PDF</button></div>
      </section>
      <section className="card">
        <h3>Содержание отчета</h3>
        <ul>
          <li>сведения о спортсмене, травме и программе восстановления;</li>
          <li>этапы программы с датами начала и завершения;</li>
          <li>процент выполнения назначенных мероприятий за период;</li>
          <li>результаты последней проверки критериев текущего этапа;</li>
          <li>записи дневника состояния, предупреждения и переходы между этапами.</li>
        </ul>
      </section>
    </>
  );
}
