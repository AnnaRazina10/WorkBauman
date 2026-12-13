// Модуль маршрутизации и меню: пункты меню зависят от роли пользователя.
import React from "react";
import { useAuth } from "../hooks/useAuth";

interface Item { title: string; path: string }

export const ATHLETE_MENU: Item[] = [
  { title: "Главная", path: "/home" },
  { title: "Программа восстановления", path: "/program" },
  { title: "Дневник состояния", path: "/diary" },
  { title: "Ход восстановления", path: "/progress" },
];
export const DOCTOR_MENU: Item[] = [
  { title: "Предупреждения", path: "/notices" },
  { title: "Спортсмены", path: "/athletes" },
  { title: "Отчеты", path: "/reports" },
];

export default function Sidebar({ route }: { route: string }) {
  const { user, logout } = useAuth();
  const items = [...(user?.role === "doctor" ? DOCTOR_MENU : ATHLETE_MENU), { title: "Справка", path: "/help" }];
  const active = (p: string) => (route === p || route.startsWith(p + "/") || (p === "/athletes" && route.startsWith("/cases")) ? "on" : "");
  return (
    <aside className="sidebar">
      <nav>
        {items.map((i) => <a key={i.path} href={"#" + i.path} className={active(i.path)}>{i.title}</a>)}
      </nav>
      <div className="sidebar-user">
        <div className="avatar">{(user?.full_name || "?").split(" ").slice(0, 2).map((s) => s[0]).join("")}</div>
        <div>
          <div className="name">{user?.full_name}</div>
          <div className="role">{user?.role === "doctor" ? "врач" : "спортсмен"}</div>
        </div>
        <button className="btn ghost small" onClick={logout}>Выйти</button>
      </div>
    </aside>
  );
}
