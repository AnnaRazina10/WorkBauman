// UI-04 «Ход восстановления»: процент выполнения за период, динамика показателей, история выполнения и этапов.
import React, { useEffect, useState } from "react";
import { athleteApi } from "../../api";
import type { Progress } from "../../api/types";
import ProgressView from "../../components/ProgressView";
import { Alert, PageHead, shiftIso, todayIso } from "../../components/ui";

export default function ProgressPage() {
  const [period, setPeriod] = useState({ from: shiftIso(todayIso(), -27), to: todayIso() });
  const [data, setData] = useState<Progress | null>(null);
  const [error, setError] = useState<string | null>(null);
  const load = () => {
    setError(null);
    athleteApi.progress(period.from, period.to).then(setData).catch((e) => setError(e.message));
  };
  useEffect(load, []);
  return (
    <>
      <PageHead title="Ход восстановления" sub="Выполнение программы и динамика показателей за период">
        <div className="period">
          <input type="date" value={period.from} onChange={(e) => setPeriod({ ...period, from: e.target.value })} />
          <span>–</span>
          <input type="date" value={period.to} onChange={(e) => setPeriod({ ...period, to: e.target.value })} />
          <button className="btn primary small" onClick={load}>Показать</button>
        </div>
      </PageHead>
      {error && <Alert>{error}</Alert>}
      {data && <ProgressView data={data} />}
    </>
  );
}
