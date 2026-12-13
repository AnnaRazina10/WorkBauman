"""Механизм проверки критериев и условий предупреждений (формулы (3)–(6) РПЗ).

Правила задает врач (база знаний: критерии этапа и условия предупреждений), механизм применяет их к фактам –
показателям текущего этапа. Модуль не обращается к базе данных и не переводит спортсмена на следующий этап.
"""
from dataclasses import dataclass, field
from decimal import Decimal

METRIC_TITLES = {"pain": "Боль", "swelling": "Отечность", "well_being": "Самочувствие", "adherence": "Выполнение, %"}
# для боли и отечности ухудшение – рост значения, для самочувствия и выполнения – снижение
WORSE_UP = {"pain": True, "swelling": True, "well_being": False, "adherence": False}
STATE_TITLES = {"met": "выполнен", "not_met": "не выполнен", "no_data": "недостаточно данных"}


@dataclass
class Metrics:
    """Фактические значения показателей текущего этапа; None – данных нет."""
    pain: float | None = None
    swelling: float | None = None
    well_being: float | None = None
    adherence: float | None = None
    last_entry_date: object = None
    series: dict = field(default_factory=dict)      # показатель -> значения последних записей дневника

    def value(self, metric: str) -> float | None:
        return getattr(self, metric)


@dataclass
class CriterionCheck:
    criterion_id: int
    metric: str
    operator: str
    target: float
    is_required: bool
    actual: float | None
    state: str                                       # met | not_met | no_data


@dataclass
class RuleHit:
    rule_id: int
    actual: str
    message: str


def compare(x: float, op: str, c: float) -> bool:
    return {"<=": x <= c, "<": x < c, ">=": x >= c, ">": x > c, "=": abs(x - c) < 1e-9}[op]


def fmt(x: float | Decimal | None) -> str:
    if x is None:
        return "—"
    x = float(x)
    return str(int(x)) if x == int(x) else f"{x:.1f}".replace(".", ",")


class AnalysisEngine:
    """Применяет активные критерии этапа и условия предупреждений к показателям."""

    def __init__(self, criteria: list, rules: list):
        self.criteria = [c for c in criteria if c.is_active]
        self.rules = [r for r in rules if r.is_active]

    def evaluate(self, m: Metrics) -> list[CriterionCheck]:
        """(3) Состояние критерия: «недостаточно данных», если значения нет; «выполнен», если x ⊙ c; иначе «не выполнен»."""
        out = []
        for c in self.criteria:
            x, target = m.value(c.metric), float(c.target_value)
            state = "no_data" if x is None else ("met" if compare(float(x), c.operator, target) else "not_met")
            out.append(CriterionCheck(c.id, c.metric, c.operator, target, c.is_required, x, state))
        return out

    @staticmethod
    def stage_ready(checks: list[CriterionCheck]) -> bool:
        """(4) Этап готов к рассмотрению врачом, если выполнены все обязательные критерии (и они заданы)."""
        required = [c for c in checks if c.is_required]
        return bool(required) and all(c.state == "met" for c in required)

    def check_rules(self, m: Metrics) -> list[RuleHit]:
        """(5) порог: x ⊙ c; (6) тренд: m последних значений последовательно ухудшаются."""
        hits = []
        for r in self.rules:
            if r.kind == "threshold":
                x = m.value(r.metric)
                if x is not None and compare(float(x), r.operator, float(r.threshold)):
                    hits.append(RuleHit(r.id, fmt(x), f"{r.message} ({METRIC_TITLES[r.metric]} = {fmt(x)}, "
                                                       f"условие {r.operator} {fmt(r.threshold)})"))
            else:
                xs = m.series.get(r.metric, [])[-r.window_size:]
                if len(xs) == r.window_size and self.worsening(r.metric, xs):
                    seq = " → ".join(fmt(v) for v in xs)
                    hits.append(RuleHit(r.id, seq, f"{r.message} ({METRIC_TITLES[r.metric]}: {seq})"))
        return hits

    @staticmethod
    def worsening(metric: str, xs: list[float]) -> bool:
        pairs = list(zip(xs, xs[1:]))
        return all(b > a for a, b in pairs) if WORSE_UP[metric] else all(b < a for a, b in pairs)

    @staticmethod
    def explain(c: CriterionCheck) -> str:
        """Показатель, условие и фактическое значение, на основании которых получено состояние критерия."""
        return (f"{METRIC_TITLES[c.metric]} {c.operator} {fmt(c.target)}: факт {fmt(c.actual)} – "
                f"{STATE_TITLES[c.state]}")
