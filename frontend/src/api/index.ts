// Функции обращения к ресурсам серверной части (REST API).
import { qs, request, requestBinary } from "./client";
import type { Analysis, AthleteRow, Case, DiaryEntry, Notice, Progress, TodayItem, User } from "./types";

type Ok = { ok: boolean };

export const authApi = {
  login: (login: string, password: string) => request<{ token: string; user: User }>("POST", "/auth/login", { login, password }),
  me: () => request<User>("GET", "/auth/me"),
};

export const athleteApi = {
  myCase: () => request<Case>("GET", "/me/case"),
  today: () => request<TodayItem[]>("GET", "/me/today"),
  complete: (activity_id: number, plan_date: string) =>
    request<{ analysis: Analysis | null }>("POST", "/me/completions", { activity_id, plan_date }),
  diary: () => request<DiaryEntry[]>("GET", "/me/diary"),
  saveDiary: (data: Record<string, unknown>) => request<{ entry: DiaryEntry; analysis: Analysis | null }>("POST", "/me/diary", data),
  progress: (date_from: string, date_to: string) => request<Progress>("GET", "/me/progress" + qs({ date_from, date_to })),
};

export const doctorApi = {
  athletes: () => request<AthleteRow[]>("GET", "/athletes"),
  createAthlete: (data: Record<string, unknown>) =>
    request<{ athlete_id: number; login: string; password: string }>("POST", "/athletes", data),
  findAthlete: (login: string) => request<{ athlete_id: number; full_name: string; sport: string }>("POST", "/athletes/link", { login }),
  registerCase: (data: Record<string, unknown>) => request<{ case_id: number }>("POST", "/cases", data),
  getCase: (id: number) => request<Case>("GET", `/cases/${id}`),
  progress: (id: number, date_from: string, date_to: string) => request<Progress>("GET", `/cases/${id}/progress` + qs({ date_from, date_to })),
  analyze: (id: number) => request<{ analysis: Analysis | null }>("POST", `/cases/${id}/analyze`),
  createProgram: (id: number, goal: string) => request<{ program_id: number }>("POST", `/cases/${id}/program`, { goal }),
  transition: (id: number, comment: string) => request<{ transition_id: number; case_status: string }>("POST", `/cases/${id}/transition`, { comment }),
  report: (id: number, date_from: string, date_to: string) => requestBinary(`/cases/${id}/report.pdf` + qs({ date_from, date_to })),
};

export const programApi = {
  addStage: (programId: number, data: Record<string, unknown>) => request<{ stage_id: number }>("POST", `/programs/${programId}/stages`, data),
  updateStage: (id: number, data: Record<string, unknown>) => request<Ok>("PUT", `/stages/${id}`, data),
  deleteStage: (id: number) => request<Ok>("DELETE", `/stages/${id}`),
  addActivity: (stageId: number, data: Record<string, unknown>) => request<{ activity_id: number }>("POST", `/stages/${stageId}/activities`, data),
  updateActivity: (id: number, data: Record<string, unknown>) => request<{ activity_id: number }>("PUT", `/activities/${id}`, data),
  closeActivity: (id: number) => request<Ok>("DELETE", `/activities/${id}`),
  addCriterion: (stageId: number, data: Record<string, unknown>) => request<{ criterion_id: number }>("POST", `/stages/${stageId}/criteria`, data),
  deleteCriterion: (id: number) => request<Ok>("DELETE", `/criteria/${id}`),
  addRule: (programId: number, data: Record<string, unknown>) => request<{ rule_id: number }>("POST", `/programs/${programId}/rules`, data),
  deleteRule: (id: number) => request<Ok>("DELETE", `/rules/${id}`),
};

export const noticeApi = {
  list: (unread = false) => request<Notice[]>("GET", "/notifications" + qs({ unread: unread ? "true" : null })),
  read: (id: number) => request<Ok>("POST", `/notifications/${id}/read`),
};
