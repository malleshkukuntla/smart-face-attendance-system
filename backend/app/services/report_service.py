import csv
import io
from datetime import date, timedelta

from ..models import Semester
from ..utils.helpers import ApiError, get_float, to_date, to_int
from . import attendance_service as svc

COLUMNS = ["Roll No", "Student", "Subject", "Total", "Present", "Absent", "Excused", "Percentage"]
TYPES = ("daily", "weekly", "monthly", "semester", "student", "subject", "class", "department", "faculty", "low-attendance")


def _month_range(m):
    try:
        y, mo = m.split("-")
        start = date(int(y), int(mo), 1)
    except ValueError:
        raise ApiError("Validation failed", 422, {"month": "Use YYYY-MM"})
    nxt = date(start.year + (start.month == 12), start.month % 12 + 1, 1)
    return start, nxt - timedelta(days=1)


def build(rtype, args, user):
    if rtype not in TYPES:
        raise ApiError("Unknown report type", 404)
    f, title = {}, rtype.replace("-", " ").title() + " Attendance Report"
    if user.role == "faculty":
        f["faculty_id"] = user.faculty.id           # faculty may only report on their own sessions
    for k in ("class_id", "subject_id", "department_id", "student_id"):
        if args.get(k):
            f[k] = to_int(args[k], k)
    if args.get("faculty_id") and user.role == "admin":
        f["faculty_id"] = to_int(args["faculty_id"], "faculty_id")
    if rtype == "daily":
        d = to_date(args.get("date", date.today().isoformat()), "date"); f.update(date_from=d, date_to=d); title += f" - {d}"
    elif rtype == "weekly":
        d = to_date(args.get("start", (date.today() - timedelta(days=date.today().weekday())).isoformat()), "start")
        f.update(date_from=d, date_to=d + timedelta(days=6)); title += f" - week of {d}"
    elif rtype == "monthly":
        a, b = _month_range(args.get("month", date.today().strftime("%Y-%m"))); f.update(date_from=a, date_to=b); title += f" - {a:%B %Y}"
    elif rtype == "semester":
        sem = Semester.query.get(to_int(args.get("semester_id"), "semester_id"))
        if not sem: raise ApiError("Semester not found", 404)
        f.update(date_from=sem.start_date, date_to=sem.end_date); title += f" - {sem.name}"
    elif rtype == "student" and "student_id" not in f:
        raise ApiError("Validation failed", 422, {"student_id": "Required"})
    elif rtype == "subject" and "subject_id" not in f:
        raise ApiError("Validation failed", 422, {"subject_id": "Required"})
    elif rtype == "class" and "class_id" not in f:
        raise ApiError("Validation failed", 422, {"class_id": "Required"})
    elif rtype == "department" and "department_id" not in f:
        raise ApiError("Validation failed", 422, {"department_id": "Required"})
    elif rtype == "faculty" and "faculty_id" not in f:
        raise ApiError("Validation failed", 422, {"faculty_id": "Required"})
    rows = svc.compute_summary(**f)
    if rtype == "low-attendance":
        thr = get_float("min_attendance_percent")
        rows = [r for r in rows if r["percentage"] is not None and r["percentage"] < thr]
        title += f" (below {thr:g}%)"
    rows.sort(key=lambda r: (r["roll_number"], r["subject_name"] or ""))
    table = [[r["roll_number"], r["student_name"], r["subject_name"], r["total"], r["present"], r["absent"],
              r["excused"], "" if r["percentage"] is None else r["percentage"]] for r in rows]
    return title, COLUMNS, table


def _safe(v):
    s = str(v)
    return "'" + s if s[:1] in ("=", "+", "-", "@") else s   # CSV/Excel formula-injection guard


def to_csv(columns, rows):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(columns)
    for r in rows:
        w.writerow([_safe(c) for c in r])
    return buf.getvalue()


def to_pdf(title, columns, rows):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), title=title)
    st = getSampleStyleSheet()
    data = [columns] + [[str(c) for c in r] for r in rows] if rows else [columns, ["No records"] + [""] * (len(columns) - 1)]
    t = Table(data, repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                           ("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("FONTSIZE", (0, 0), (-1, -1), 8),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")])]))
    doc.build([Paragraph(title, st["Title"]), Paragraph(f"Generated on {date.today()}", st["Normal"]), Spacer(1, 12), t])
    return buf.getvalue()
