"""Подсистема отчетности: отчет о ходе восстановления за период в формате PDF."""
import io
import os
from datetime import date

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.models import RecoveryCase
from app.repositories import AnalysisRepository, NotificationRepository
from app.services.analysis_engine import METRIC_TITLES, STATE_TITLES, fmt
from app.services.monitoring_service import MonitoringService

FONT_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "fonts")
STAGE_STATUS = {"planned": "запланирован", "current": "текущий", "completed": "завершен"}


class ReportService:
    def __init__(self, db: Session):
        self.db = db
        self.monitoring = MonitoringService(db)
        self.results = AnalysisRepository(db)
        self.notifications = NotificationRepository(db)

    def build_pdf(self, case: RecoveryCase, d1: date, d2: date, today: date) -> bytes:
        """Сведения о случае, этапы, процент выполнения, дневник, проверка критериев, предупреждения и переходы."""
        pr = self.monitoring.progress(case, d1, d2, today)
        if "DejaVu" not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont("DejaVu", os.path.join(FONT_DIR, "DejaVuSans.ttf")))
            pdfmetrics.registerFont(TTFont("DejaVu-Bold", os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")))
        h1 = ParagraphStyle("h1", fontName="DejaVu-Bold", fontSize=14, spaceAfter=6)
        h2 = ParagraphStyle("h2", fontName="DejaVu-Bold", fontSize=11, spaceBefore=10, spaceAfter=4)
        p = ParagraphStyle("p", fontName="DejaVu", fontSize=9, leading=12)
        style = TableStyle([("FONT", (0, 0), (-1, -1), "DejaVu", 8), ("FONT", (0, 0), (-1, 0), "DejaVu-Bold", 8),
                            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8F0EC"))])

        def table(rows, widths):
            t = Table(rows, colWidths=widths, repeatRows=1)
            t.setStyle(style)
            return t

        a = case.athlete
        parts = [Paragraph("Отчет о ходе восстановления", h1),
                 Paragraph(f"Спортсмен: {a.user.full_name}, {a.sport}. Врач: {case.doctor.full_name}.", p),
                 Paragraph(f"Травма: {case.injury_name} ({case.injury_date:%d.%m.%Y}). Начало восстановления: "
                           f"{case.start_date:%d.%m.%Y}. Период отчета: {d1:%d.%m.%Y} – {d2:%d.%m.%Y}.", p),
                 Paragraph(f"Процент выполнения назначенных мероприятий за период: "
                           f"{'не рассчитывается (нет запланированных мероприятий)' if pr['adherence'] is None else fmt(pr['adherence']) + ' %'}"
                           f" (выполнено {pr['done']} из {pr['planned']}).", p),
                 Paragraph("Этапы программы", h2)]
        rows = [["№", "Этап", "Статус", "Начало", "Завершение"]]
        for s in pr["stages"]:
            rows.append([s.order_no, Paragraph(s.title, p), STAGE_STATUS[s.status],
                         f"{s.started_at:%d.%m.%Y}" if s.started_at else "—",
                         f"{s.completed_at:%d.%m.%Y}" if s.completed_at else "—"])
        parts.append(table(rows, [25, 250, 80, 70, 70]))
        last = self.results.last(case.id)
        if last:
            parts.append(Paragraph(f"Последняя проверка критериев ({last.created_at.astimezone():%d.%m.%Y %H:%M})", h2))
            rows = [["Показатель", "Условие", "Факт", "Состояние", "Обязательный"]]
            for it in last.items:
                c = it.criterion
                rows.append([METRIC_TITLES[c.metric], f"{c.operator} {fmt(c.target_value)}", fmt(it.actual_value),
                             STATE_TITLES[it.state], "да" if c.is_required else "нет"])
            parts.append(table(rows, [110, 80, 60, 120, 80]))
        parts.append(Paragraph("Дневник состояния", h2))
        rows = [["Дата", "Боль", "Отечность", "Самочувствие", "Комментарий"]]
        for e in pr["diary"]:
            rows.append([f"{e.entry_date:%d.%m.%Y}", e.pain_level, e.swelling_level, e.well_being, Paragraph(e.comment or "", p)])
        parts.append(table(rows, [60, 40, 62, 82, 251]) if len(rows) > 1 else Paragraph("Записей за период нет.", p))
        warns = [n for n in self.notifications.of_case(case.id) if d1 <= n.source_date <= d2]
        parts.append(Paragraph("Предупреждения и сообщения врачу", h2))
        rows = [["Дата", "Тип", "Текст"]]
        for n in warns:
            rows.append([f"{n.source_date:%d.%m.%Y}", "предупреждение" if n.kind == "warning" else "этап выполнен",
                         Paragraph(n.message, p)])
        parts.append(table(rows, [60, 90, 345]) if len(rows) > 1 else Paragraph("Нет.", p))
        parts.append(Paragraph("Переходы между этапами", h2))
        titles = {s.id: s.title for s in pr["stages"]}
        rows = [["Дата", "С этапа", "На этап", "Комментарий врача"]]
        for t in pr["transitions"]:
            rows.append([f"{t.decided_at.astimezone():%d.%m.%Y}", Paragraph(titles.get(t.from_stage_id, ""), p),
                         Paragraph(titles.get(t.to_stage_id, "программа завершена"), p), Paragraph(t.comment or "", p)])
        parts.append(table(rows, [60, 130, 130, 175]) if len(rows) > 1 else Paragraph("Переходов не было.", p))
        parts += [Spacer(1, 12), Paragraph("Система не ставит диагноз и не принимает решений о переходе между этапами: "
                                           "результаты проверки носят информационный характер для врача.", p)]
        buf = io.BytesIO()
        SimpleDocTemplate(buf, pagesize=A4, leftMargin=40, rightMargin=40, topMargin=40, bottomMargin=40).build(parts)
        return buf.getvalue()
