// Каркас страницы: шапка, меню (Sidebar) и область экранной формы.
import React from "react";
import Sidebar from "./Sidebar";

export default function AppShell({ route, children }: { route: string; children: React.ReactNode }) {
  return (
    <div className="app">
      <header className="topbar">
        <div className="logo"><span className="logo-mark">RP</span>Recovery Path</div>
        <div className="topbar-sub">Сопровождение этапного восстановления спортсмена после травмы</div>
      </header>
      <div className="body">
        <Sidebar route={route} />
        <main className="content">{children}</main>
      </div>
    </div>
  );
}
