"""Модуль расчета выполнения программы: расписание мероприятий и процент выполнения (формулы (1) и (2) РПЗ).
Не обращается к базе данных."""
from dataclasses import dataclass
from datetime import date, timedelta


@dataclass
class Window:
    """Период действия мероприятия: с даты s (первое выполнение) до даты e включительно, каждые k дней."""
    activity_id: int
    s: date
    e: date | None
    k: int


def activity_window(activity, stage, today: date) -> Window | None:
    """Период действия версии мероприятия в пределах этапа. Для запланированного этапа расписания еще нет."""
    if stage.started_at is None:
        return None
    s = max(stage.started_at, activity.valid_from or stage.started_at)
    ends = [d for d in (activity.valid_to, stage.completed_at, today) if d is not None]
    e = min(ends) if ends else None
    if e is not None and e < s:
        return None
    return Window(activity.id, s, e, activity.periodicity_days)


def plan_dates(w: Window, d1: date, d2: date) -> list[date]:
    """Даты выполнения s + j·k, попадающие в период [d1, d2] и в период действия мероприятия."""
    lo, hi = max(d1, w.s), d2 if w.e is None else min(d2, w.e)
    if hi < lo:
        return []
    first = (lo - w.s).days
    j = -(-first // w.k)                       # ⌈(L − s) / k⌉
    out, d = [], w.s + timedelta(days=j * w.k)
    while d <= hi:
        out.append(d)
        d += timedelta(days=w.k)
    return out


def planned_count(w: Window, d1: date, d2: date) -> int:
    """(2) n = ⌊(U − s) / k⌋ − ⌈(L − s) / k⌉ + 1, где L = max(d1, s), U = min(d2, e); 0, если U < L."""
    lo, hi = max(d1, w.s), d2 if w.e is None else min(d2, w.e)
    if hi < lo:
        return 0
    return (hi - w.s).days // w.k - (-(-(lo - w.s).days // w.k)) + 1


def adherence(done: int, planned: int) -> float | None:
    """(1) P = N_вып / N_пл · 100 %. При отсутствии запланированных мероприятий показатель не рассчитывается."""
    if planned <= 0:
        return None
    return round(done / planned * 100, 1)
