// Типы ответов REST API.
export interface User { id: number; login: string; full_name: string; role: "doctor" | "athlete"; specialization: string | null }

export interface Activity {
  id: number; name: string; periodicity_days: number; volume: string; comment: string | null;
  valid_from: string | null; valid_to: string | null; is_closed: boolean; next_date: string | null; started: boolean;
}
export interface Criterion {
  id: number; metric: string; metric_title: string; operator: string; target_value: number; is_required: boolean;
  is_active: boolean; state: "met" | "not_met" | "no_data" | null; state_title: string | null; actual_value: number | null;
  explain: string | null;
}
export interface Stage {
  id: number; order_no: number; title: string; description: string | null; planned_days: number;
  status: "planned" | "current" | "completed"; started_at: string | null; completed_at: string | null;
  activities: Activity[]; criteria: Criterion[];
}
export interface Rule {
  id: number; kind: "threshold" | "trend"; metric: string; operator: string | null; threshold: number | null;
  window_size: number; message: string; is_active: boolean; condition: string;
}
export interface Analysis { id: number; created_at: string; trigger: string; adherence: number | null; all_required_met: boolean; stage_id: number }
export interface Notice {
  id: number; case_id: number; athlete: string; kind: "warning" | "stage_ready"; source_date: string;
  actual_value: string | null; message: string; is_read: boolean; created_at: string;
}
export interface Case {
  id: number; status: string; injury_name: string; injury_date: string; injury_details: string | null; start_date: string;
  doctor: string; athlete: { id: number; full_name: string; login: string; sport: string; birth_date: string };
  program: null | { id: number; goal: string; stages: Stage[]; rules: Rule[] };
  current_stage_id: number | null; analysis: Analysis | null; notifications?: Notice[];
}
export interface TodayItem { activity_id: number; name: string; volume: string; comment: string | null; plan_date: string; done: boolean; completed_at: string | null }
export interface DiaryEntry { id: number; entry_date: string; pain_level: number; swelling_level: number; well_being: number; comment: string | null }
export interface Progress {
  adherence: number | null; done: number; planned: number; diary: DiaryEntry[];
  completions: { plan_date: string; activity: string; volume: string; completed_at: string; comment: string | null }[];
  stages: { order_no: number; title: string; status: string; started_at: string | null; completed_at: string | null }[];
  transitions: { decided_at: string; from: string; to: string | null; comment: string | null }[];
}
export interface AthleteRow {
  id: number; full_name: string; login: string; sport: string; birth_date: string;
  case: null | { id: number; status: string; injury_name: string; stage: string | null; adherence: number | null; ready: boolean; unread: number };
}
