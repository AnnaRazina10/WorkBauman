// UI-06 «Предупреждения»: предупреждения и сообщения о выполнении критериев этапа по всем спортсменам врача.
import React, { useEffect, useState } from "react";
import { noticeApi } from "../../api";
import type { Notice } from "../../api/types";
import { Alert, Loading, PageHead, dmy } from "../../components/ui";
import { go } from "../../hooks/useRoute";

export default function NoticesPage() {
  const [list, setList] = useState<Notice[] | null>(null);
  const [unread, setUnread] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const load = () => noticeApi.list(unread).then(setList).catch((e) => setError(e.message));
  useEffect(() => { load(); }, [unread]);
  const read = async (n: Notice) => { await noticeApi.read(n.id); load(); };
  if (error) return <Alert>{error}</Alert>;
  if (!list) return <Loading />;
  const ready = list.filter((n) => n.kind === "stage_ready").length;
  return (
    <>
      <PageHead title="Предупреждения" sub="Результаты автоматической проверки, требующие внимания врача">
        <label className="check"><input type="checkbox" checked={unread} onChange={(e) => setUnread(e.target.checked)} /> только непрочитанные</label>
      </PageHead>
      <div className="stats">
        <div className="stat bad"><div className="stat-label">Предупреждения</div><div className="stat-value">{list.length - ready}</div></div>
        <div className="stat ok"><div className="stat-label">Этап готов к рассмотрению</div><div className="stat-value">{ready}</div></div>
      </div>
      {!list.length && <div className="card muted-text">Новых предупреждений и сообщений нет.</div>}
      {list.map((n) => (
        <div key={n.id} className={"notice " + n.kind + (n.is_read ? " read" : "")}>
          <div className="notice-head">
            <span className={"badge " + (n.kind === "warning" ? "bad" : "ok")}>{n.kind === "warning" ? "Предупреждение" : "Критерии этапа выполнены"}</span>
            <b>{n.athlete}</b><span className="muted-text">{dmy(n.source_date)}</span>
          </div>
          <div>{n.message}</div>
          <div className="actions">
            <button className="btn small" onClick={() => go(`/cases/${n.case_id}`)}>Открыть случай</button>
            {!n.is_read && <button className="btn ghost small" onClick={() => read(n)}>Отметить прочитанным</button>}
          </div>
        </div>
      ))}
    </>
  );
}
