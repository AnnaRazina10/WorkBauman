// UI-00 «Вход в систему».
import React, { useState } from "react";
import { useAuth } from "../hooks/useAuth";
import { go } from "../hooks/useRoute";
import { Alert } from "../components/ui";

export default function LoginPage() {
  const { login } = useAuth();
  const [form, setForm] = useState({ login: "", password: "" });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.login.trim() || !form.password) {
      setError("Введите логин и пароль.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const user = await login(form.login.trim(), form.password);
      go(user.role === "athlete" ? "/home" : "/notices");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="login-page">
      <div className="login-brand">
        <div className="logo light"><span className="logo-mark">RP</span>Recovery Path</div>
        <h1>Интеллектуальная система восстановления спортсмена после травм</h1>
        <p>Программа восстановления по этапам, дневник состояния и контроль критериев этапа в одном пространстве врача и спортсмена.</p>
      </div>
      <form className="login-card" onSubmit={submit}>
        <h2>Вход в систему</h2>
        <label>Логин</label>
        <input value={form.login} onChange={(e) => setForm({ ...form, login: e.target.value })} autoComplete="username" />
        <label>Пароль</label>
        <input type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} autoComplete="current-password" />
        {error && <Alert>{error}</Alert>}
        <button className="btn primary wide" disabled={busy}>{busy ? "Вход…" : "Войти"}</button>
        <div className="hint">Учетную запись спортсмену создает врач. Роль пользователя определяется учетной записью.</div>
      </form>
    </div>
  );
}
