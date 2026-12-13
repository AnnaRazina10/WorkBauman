"""Модуль начального заполнения: первый врач и (по DEMO_DATA=true) демонстрационные данные.
Демонстрационная история строится по дням через те же сервисы, что используются в работе системы."""
import random
from datetime import date, datetime, time, timedelta

from sqlalchemy import select

from app.core.config import settings
from app.core.db import SessionLocal
from app.core.security import hash_password
from app.models import (ActivityCompletion, Athlete, DiaryEntry, Notification, StageCriterion,
                        User)
from app.repositories import ProgramRepository
from app.services.analysis_service import AnalysisService
from app.services.program_service import ProgramService
from app.services import schedule

DEMO_PASSWORD = "athlete12345"


def user(db, login, name, role, password, spec=None):
    u = db.scalar(select(User).where(User.login == login))
    if not u:
        u = User(login=login, full_name=name, role=role, password_hash=hash_password(password), specialization=spec)
        db.add(u)
        db.flush()
    return u


def athlete(db, login, name, birth, sport):
    u = user(db, login, name, "athlete", DEMO_PASSWORD)
    a = Athlete(user_id=u.id, birth_date=birth, sport=sport)
    db.add(a)
    db.flush()
    return a


def at(day: date, h: int, m: int = 0) -> datetime:
    """Момент времени демонстрационных данных; события сегодняшнего дня не позже текущего момента."""
    moment = datetime.combine(day, time(h, m)).astimezone()
    now = datetime.now().astimezone()
    return min(moment, now - timedelta(minutes=60 - m)) if day == now.date() else moment


def build_program(db, doctor, a, case_data, goal, stages, rules):
    ps = ProgramService(db)
    case = ps.register_case(doctor.id, a.id, case_data, case_data["start_date"])
    program = ps.create_program(case, goal)
    for st in stages:
        s = ps.add_stage(program, {"title": st["title"], "description": st.get("description"), "planned_days": st["days"]})
        for act in st["activities"]:
            ps.add_activity(s, {"name": act[0], "periodicity_days": act[1], "volume": act[2],
                                "comment": act[3] if len(act) > 3 else None}, case.start_date)
        for c in st["criteria"]:
            db.add(StageCriterion(
                stage_id=s.id, metric=c[0], operator=c[1], target_value=c[2], is_required=c[3]))
    db.flush()
    for r in rules:
        ps.add_rule(program, r)
    db.commit()
    return case, program


def simulate(db, case, program, today, diary, done_share, transitions, comments, corrections=None, seed=1):
    """Проходит дни восстановления: отметки выполнения, записи дневника, анализ, переходы по решению врача."""
    rnd = random.Random(seed)
    analysis, ps, repo = AnalysisService(db), ProgramService(db), ProgramRepository(db)
    day = case.start_date
    while day <= today:
        if day in transitions:
            t = ps.confirm_transition(case, case.doctor_id, transitions[day], day)
            t.decided_at = at(day, 18, 30)
        if corrections and day in corrections:
            corrections[day](db, ps, repo, day)
        stage = repo.current_stage(program.id)
        if stage is None:
            break
        for a in stage.activities:
            w = schedule.activity_window(a, stage, day)
            if w and day in schedule.plan_dates(w, day, day):
                share = 1.0 if day == stage.started_at else done_share(day)
                if day == today and a.name.startswith(("Баланс", "Ходьба", "Холод")):
                    share = 0.0                     # часть назначений на сегодня еще не выполнена
                if rnd.random() < share:
                    db.add(ActivityCompletion(activity_id=a.id, plan_date=day, completed_at=at(day, 10 + rnd.randint(0, 9)),
                                              comment=None))
        db.flush()
        if day in diary:
            p, s, w = diary[day]
            db.add(DiaryEntry(case_id=case.id, entry_date=day, pain_level=p, swelling_level=s, well_being=w,
                              comment=comments.get(day), created_at=at(day, 21)))
            db.flush()
            r = analysis.run(case, "Запись дневника", day)
            if r:
                r.created_at = at(day, 21, 1)
        db.flush()
        day += timedelta(days=1)
    for n in db.scalars(select(Notification).where(Notification.case_id == case.id)):
        n.created_at = at(n.source_date, 21, 2)
    db.commit()


def demo(db, doctor):
    today = date.today()
    d = lambda n: today - timedelta(days=n)
    # ---------- Белова: этап 2 почти завершен, все обязательные критерии выполнены ----------
    a1 = athlete(db, "belova", "Белова Ксения Андреевна", date(2004, 3, 14), "Волейбол")
    case, program = build_program(
        db, doctor, a1,
        {"injury_name": "Растяжение связок голеностопного сустава II степени", "injury_date": d(32),
         "start_date": d(30), "injury_details": "Травма правого голеностопа при приземлении после блока."},
        "Восстановить стабильность голеностопного сустава и вернуться к тренировкам в полном объеме.",
        [{"title": "Снятие острой симптоматики", "days": 10,
          "activities": [("Холод и компрессия", 1, "15 мин, 3 раза в день"),
                         ("Изометрия мышц голени", 1, "3 × 10 по 5 с"),
                         ("Подъем ноги и лимфодренаж", 1, "20 мин вечером")],
          "criteria": [("pain", "<=", 4, True), ("swelling", "<=", 3, True), ("adherence", ">=", 70, True)]},
         {"title": "Восстановление подвижности", "days": 14,
          "activities": [("Мобилизация голеностопа", 1, "3 × 15", "Без боли выше 3 баллов"),
                         ("Велотренажер", 2, "20 мин, низкая нагрузка"),
                         ("Баланс на неустойчивой опоре", 2, "3 × 30 с на каждую ногу"),
                         ("Подъемы на носки", 1, "3 × 10")],
          "criteria": [("pain", "<=", 2, True), ("swelling", "<=", 1, True), ("well_being", ">=", 8, True),
                       ("adherence", ">=", 80, True)]},
         {"title": "Укрепление и баланс", "days": 14,
          "activities": [("Прыжки на двух ногах", 2, "3 × 20"), ("Баланс с мячом", 1, "4 × 45 с"),
                         ("Беговые упражнения", 2, "15 мин")],
          "criteria": [("pain", "<=", 1, True), ("swelling", "<=", 1, True), ("well_being", ">=", 8, True),
                       ("adherence", ">=", 85, True)]},
         {"title": "Возвращение к тренировкам", "days": 10,
          "activities": [("Тренировка с командой без контакта", 1, "60 мин")],
          "criteria": [("pain", "=", 0, True), ("well_being", ">=", 9, True), ("adherence", ">=", 90, False)]}],
        [{"kind": "threshold", "metric": "pain", "operator": ">=", "threshold": 6,
          "message": "Резкое усиление боли – требуется осмотр врача"},
         {"kind": "trend", "metric": "swelling", "window_size": 3, "message": "Нарастание отечности"},
         {"kind": "threshold", "metric": "well_being", "operator": "<=", "threshold": 3,
          "message": "Резкое ухудшение самочувствия"}])
    diary = {}
    pain = [6, 6, 5, 5, 5, 4, 4, 4, 3, 3, 3,   4, 3, 3, 3, 3, 2, 3, 2, 2, 2, 2, 2, 2, 1, 2, 2, 2, 1, 2, 2]
    swel = [4, 4, 4, 3, 3, 3, 3, 2, 2, 2, 2,   2, 2, 1, 2, 3, 2, 2, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
    well = [4, 4, 5, 5, 5, 5, 6, 6, 6, 6, 6,   6, 6, 6, 6, 6, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 8, 8, 8]
    for i in range(30):                              # запись за сегодня спортсменка еще не сделала
        diary[d(30 - i)] = (pain[i], swel[i], well[i])
    comments = {d(30): "Сильная боль при опоре, отек вокруг лодыжки", d(19): "Начал велотренажер, после него ноет",
                d(15): "После баланса голеностоп опух сильнее", d(9): "Боль почти не ощущается",
                d(1): "Мобилизацию выполнила без боли"}

    def fix(db_, ps, repo, day):                    # корректировка: объем подъемов на носки увеличен
        st = repo.current_stage(program.id)
        act = next(a for a in st.activities if a.name == "Подъемы на носки")
        ps.update_activity(act, {"name": "Подъемы на носки", "periodicity_days": 1, "volume": "3 × 15",
                                 "comment": "Объем увеличен по самочувствию"}, day)

    simulate(db, case, program, today, diary, lambda day: 0.96, {d(19): "Боль и отек снизились, критерии этапа 1 выполнены"},
             comments, {d(6): fix}, seed=3)

    # ---------- Воронцов: усиление боли – предупреждения ----------
    a2 = athlete(db, "vorontsov", "Воронцов Илья Сергеевич", date(2002, 9, 2), "Баскетбол")
    case2, program2 = build_program(
        db, doctor, a2,
        {"injury_name": "Ушиб коленного сустава", "injury_date": d(13), "start_date": d(12),
         "injury_details": "Столкновение с соперником, ушиб медиальной поверхности левого колена."},
        "Купировать боль и восстановить полную амплитуду движений в колене.",
        [{"title": "Щадящий режим", "days": 7,
          "activities": [("Холод на область ушиба", 1, "15 мин, 2 раза в день"),
                         ("Изометрия четырехглавой мышцы", 1, "3 × 12"),
                         ("Ходьба без нагрузки на колено", 2, "15 мин")],
          "criteria": [("pain", "<=", 3, True), ("swelling", "<=", 2, True), ("adherence", ">=", 75, True)]},
         {"title": "Восстановление амплитуды", "days": 10,
          "activities": [("Сгибание-разгибание колена", 1, "3 × 15")],
          "criteria": [("pain", "<=", 2, True), ("well_being", ">=", 7, True)]}],
        [{"kind": "threshold", "metric": "pain", "operator": ">=", "threshold": 6,
          "message": "Резкое усиление боли – требуется осмотр врача"},
         {"kind": "trend", "metric": "pain", "window_size": 3, "message": "Боль усиливается несколько дней подряд"}])
    p2 = [5, 5, 4, 4, 3, 3, 3, 4, 5, 6, 6, 5, 5]
    s2 = [3, 3, 3, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3]
    w2 = [5, 5, 6, 6, 6, 7, 7, 6, 5, 4, 4, 5, 5]
    diary2 = {d(12 - i): (p2[i], s2[i], w2[i]) for i in range(13)}
    simulate(db, case2, program2, today, diary2, lambda day: 0.7, {}, {d(4): "Колено заболело после игры во дворе"}, seed=5)

    # ---------- Ким: низкое выполнение назначений, недостаточно данных ----------
    a3 = athlete(db, "kim", "Ким Алина Тимуровна", date(2005, 11, 21), "Легкая атлетика")
    case3, program3 = build_program(
        db, doctor, a3,
        {"injury_name": "Повреждение задней поверхности бедра", "injury_date": d(10), "start_date": d(9),
         "injury_details": "Растяжение двуглавой мышцы бедра на финише забега 200 м."},
        "Восстановить силу и эластичность мышц задней поверхности бедра.",
        [{"title": "Защита и ранняя нагрузка", "days": 7,
          "activities": [("Изометрия задней поверхности бедра", 1, "4 × 10 с"),
                         ("Ходьба", 1, "20 мин в комфортном темпе"), ("Мягкая растяжка", 2, "10 мин")],
          "criteria": [("pain", "<=", 2, True), ("adherence", ">=", 80, True), ("well_being", ">=", 7, False)]},
         {"title": "Эксцентрическая нагрузка", "days": 14,
          "activities": [("Северные сгибания", 2, "3 × 6")], "criteria": [("pain", "<=", 1, True)]}],
        [{"kind": "threshold", "metric": "pain", "operator": ">=", "threshold": 5,
          "message": "Боль при нагрузке – уменьшить объем упражнений"},
         {"kind": "trend", "metric": "well_being", "window_size": 2, "message": "Самочувствие снижается"}])
    diary3 = {d(9): (4, 1, 5), d(7): (3, 1, 6), d(6): (3, 1, 5)}
    simulate(db, case3, program3, today, diary3, lambda day: 0.3, {}, {}, seed=7)
    analysis = AnalysisService(db)
    for c in (case3,):
        r = analysis.run(c, "Проверка по запросу врача", today)
        r.created_at = at(today, 9, 15)
    db.commit()

    # ---------- учетная запись без случая (для связывания) и второй врач ----------
    athlete(db, "sokolov", "Соколов Денис Олегович", date(2003, 6, 30), "Футбол")
    doc2 = user(db, "lebedeva", "Лебедева Ольга Игоревна", "doctor", "doctor12345", "Травматология и ортопедия")
    a5 = athlete(db, "orlova", "Орлова Мария Павловна", date(2001, 1, 9), "Плавание")
    build_program(db, doc2, a5, {"injury_name": "Тендинит плечевого сустава", "injury_date": d(20), "start_date": d(18)},
                  "Устранить воспаление сухожилия и вернуть объем движений.",
                  [{"title": "Противовоспалительный этап", "days": 10,
                    "activities": [("Изометрия ротаторов плеча", 1, "3 × 10")], "criteria": [("pain", "<=", 2, True)]}], [])
    db.commit()


def main():
    db = SessionLocal()
    try:
        exists = db.scalar(select(User).where(User.role == "doctor"))
        if exists:
            print("Начальное заполнение уже выполнено")
            return
        doctor = user(db, settings.initial_doctor_login, settings.initial_doctor_name, "doctor",
                      settings.initial_doctor_password, "Спортивная медицина")
        db.commit()
        if settings.demo_data:
            demo(db, doctor)
        print("Начальное заполнение выполнено")
    finally:
        db.close()


if __name__ == "__main__":
    main()
