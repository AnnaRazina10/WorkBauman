"""Преобразование ORM-объектов в ответы REST API (JSON)."""
from datetime import date

from app.services import schedule
from app.services.analysis_engine import METRIC_TITLES, STATE_TITLES, AnalysisEngine, CriterionCheck, fmt


def num(x):
    return None if x is None else float(x)


def activity_view(a, stage, today: date) -> dict:
    w = schedule.activity_window(a, stage, today)
    nxt = None
    if stage.status == "current":
        w2 = schedule.activity_window(a, stage, date(2100, 1, 1))
        future = schedule.plan_dates(w2, today, date.fromordinal(today.toordinal() + 60)) if w2 else []
        nxt = future[0].isoformat() if future else None
    return {"id": a.id, "name": a.name, "periodicity_days": a.periodicity_days, "volume": a.volume, "comment": a.comment,
            "valid_from": a.valid_from.isoformat() if a.valid_from else None,
            "valid_to": a.valid_to.isoformat() if a.valid_to else None,
            "is_closed": a.valid_to is not None and (stage.status != "current" or a.valid_to <= today),
            "next_date": nxt, "started": w is not None}


def criterion_view(c, item=None) -> dict:
    out = {"id": c.id, "metric": c.metric, "metric_title": METRIC_TITLES[c.metric], "operator": c.operator,
           "target_value": num(c.target_value), "is_required": c.is_required, "is_active": c.is_active,
           "state": None, "state_title": None, "actual_value": None, "explain": None}
    if item is not None:
        chk = CriterionCheck(c.id, c.metric, c.operator, float(c.target_value), c.is_required, num(item.actual_value),
                             item.state)
        out.update(state=item.state, state_title=STATE_TITLES[item.state], actual_value=num(item.actual_value),
                   explain=AnalysisEngine.explain(chk))
    return out


def stage_view(s, today: date, analysis=None, full=True) -> dict:
    items = {it.criterion_id: it for it in analysis.items} if analysis is not None and analysis.stage_id == s.id else {}
    out = {"id": s.id, "order_no": s.order_no, "title": s.title, "description": s.description,
           "planned_days": s.planned_days, "status": s.status,
           "started_at": s.started_at.isoformat() if s.started_at else None,
           "completed_at": s.completed_at.isoformat() if s.completed_at else None}
    if full:
        out["activities"] = [activity_view(a, s, today) for a in s.activities]
        out["criteria"] = [criterion_view(c, items.get(c.id)) for c in s.criteria if c.is_active]
    return out


def rule_view(r) -> dict:
    cond = (f"{METRIC_TITLES[r.metric]} {r.operator} {fmt(r.threshold)}" if r.kind == "threshold"
            else f"{METRIC_TITLES[r.metric]}: ухудшение {r.window_size} записей подряд")
    return {"id": r.id, "kind": r.kind, "metric": r.metric, "operator": r.operator, "threshold": num(r.threshold),
            "window_size": r.window_size, "message": r.message, "is_active": r.is_active, "condition": cond}


def analysis_view(a) -> dict | None:
    if a is None:
        return None
    return {"id": a.id, "created_at": a.created_at.isoformat(), "trigger": a.trigger, "adherence": num(a.adherence_pct),
            "all_required_met": a.all_required_met, "stage_id": a.stage_id}


def notification_view(n) -> dict:
    return {"id": n.id, "case_id": n.case_id, "athlete": n.case.athlete.user.full_name, "kind": n.kind,
            "source_date": n.source_date.isoformat(), "actual_value": n.actual_value, "message": n.message,
            "is_read": n.is_read, "created_at": n.created_at.isoformat()}


def case_view(case, program, today: date, analysis=None) -> dict:
    a = case.athlete
    stages = program.stages if program else []
    cur = next((s for s in stages if s.status == "current"), None)
    return {"id": case.id, "status": case.status, "injury_name": case.injury_name,
            "injury_date": case.injury_date.isoformat(), "injury_details": case.injury_details,
            "start_date": case.start_date.isoformat(), "doctor": case.doctor.full_name,
            "athlete": {"id": a.id, "full_name": a.user.full_name, "login": a.user.login, "sport": a.sport,
                        "birth_date": a.birth_date.isoformat()},
            "program": None if not program else {
                "id": program.id, "goal": program.goal,
                "stages": [stage_view(s, today, analysis) for s in stages],
                "rules": [rule_view(r) for r in program.rules if r.is_active]},
            "current_stage_id": cur.id if cur else None,
            "analysis": analysis_view(analysis)}


def diary_view(e) -> dict:
    return {"id": e.id, "entry_date": e.entry_date.isoformat(), "pain_level": e.pain_level,
            "swelling_level": e.swelling_level, "well_being": e.well_being, "comment": e.comment}


def progress_view(pr: dict) -> dict:
    titles = {s.id: s.title for s in pr["stages"]}
    return {"adherence": pr["adherence"], "done": pr["done"], "planned": pr["planned"],
            "diary": [diary_view(e) for e in pr["diary"]],
            "completions": [{"plan_date": c.plan_date.isoformat(), "activity": c.activity.name, "volume": c.activity.volume,
                             "completed_at": c.completed_at.isoformat(), "comment": c.comment} for c in pr["completions"]],
            "stages": [{"order_no": s.order_no, "title": s.title, "status": s.status,
                        "started_at": s.started_at.isoformat() if s.started_at else None,
                        "completed_at": s.completed_at.isoformat() if s.completed_at else None} for s in pr["stages"]],
            "transitions": [{"decided_at": t.decided_at.isoformat(), "from": titles.get(t.from_stage_id),
                             "to": titles.get(t.to_stage_id), "comment": t.comment} for t in pr["transitions"]]}
