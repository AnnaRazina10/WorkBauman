// Корневой компонент: проверка входа, выбор экранной формы по маршруту и роли пользователя.
import React from "react";
import AppShell from "./components/AppShell";
import { Loading } from "./components/ui";
import { useAuth } from "./hooks/useAuth";
import { go, useRoute } from "./hooks/useRoute";
import LoginPage from "./pages/LoginPage";
import HelpPage from "./pages/HelpPage";
import HomePage from "./pages/athlete/HomePage";
import ProgramPage from "./pages/athlete/ProgramPage";
import DiaryPage from "./pages/athlete/DiaryPage";
import ProgressPage from "./pages/athlete/ProgressPage";
import NoticesPage from "./pages/doctor/NoticesPage";
import AthletesPage from "./pages/doctor/AthletesPage";
import CasePage from "./pages/doctor/CasePage";
import ProgramEditorPage from "./pages/doctor/ProgramEditorPage";
import ReportsPage from "./pages/doctor/ReportsPage";

type Page = { pattern: RegExp; role?: "athlete" | "doctor"; render: (m: RegExpMatchArray) => React.ReactNode };

const PAGES: Page[] = [
  { pattern: /^\/home$/, role: "athlete", render: () => <HomePage /> },
  { pattern: /^\/program$/, role: "athlete", render: () => <ProgramPage /> },
  { pattern: /^\/diary$/, role: "athlete", render: () => <DiaryPage /> },
  { pattern: /^\/progress$/, role: "athlete", render: () => <ProgressPage /> },
  { pattern: /^\/help$/, render: () => <HelpPage /> },
  { pattern: /^\/notices$/, role: "doctor", render: () => <NoticesPage /> },
  { pattern: /^\/athletes$/, role: "doctor", render: () => <AthletesPage /> },
  { pattern: /^\/cases\/(\d+)$/, role: "doctor", render: (m) => <CasePage id={Number(m[1])} /> },
  { pattern: /^\/cases\/(\d+)\/program$/, role: "doctor", render: (m) => <ProgramEditorPage id={Number(m[1])} /> },
  { pattern: /^\/reports$/, role: "doctor", render: () => <ReportsPage /> },
];

export default function App() {
  const { user, ready } = useAuth();
  const route = useRoute();
  if (!ready) return <Loading />;
  if (!user) {
    if (route !== "/login") go("/login");
    return <LoginPage />;
  }
  const home = user.role === "athlete" ? "/home" : "/notices";
  for (const p of PAGES) {
    const m = route.match(p.pattern);
    if (m && (!p.role || p.role === user.role)) {
      return <AppShell route={route}>{p.render(m)}</AppShell>;
    }
  }
  go(home);
  return <Loading />;
}
