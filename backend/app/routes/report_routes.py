from datetime import date, timedelta

from flask import Blueprint, Response, g, request

from ..extensions import db
from ..models import (AuditLog, Attendance, AttendanceSession, ClassRoom, Department, Faculty, FacultyAssignment, Student,
                      Subject, Timetable, User)
from ..services import attendance_service as svc
from ..services import report_service
from ..utils.helpers import ApiError, audit, get_float, ok, roles_required

bp = Blueprint("reports", __name__, url_prefix="/api")


@bp.get("/reports/<rtype>")
@roles_required("admin", "faculty")
def report(rtype):
    title, cols, rows = report_service.build(rtype, request.args, g.user)
    fmt = request.args.get("format", "json")
    audit("report.generate", "report", rtype, {"format": fmt})
    db.session.commit()
    fname = f"{rtype}-{date.today()}"
    if fmt == "csv":
        return Response(report_service.to_csv(cols, rows), mimetype="text/csv",
                        headers={"Content-Disposition": f"attachment; filename={fname}.csv"})
    if fmt == "pdf":
        return Response(report_service.to_pdf(title, cols, rows), mimetype="application/pdf",
                        headers={"Content-Disposition": f"attachment; filename={fname}.pdf"})
    if fmt != "json":
        raise ApiError("format must be json, csv or pdf", 422)
    return ok({"title": title, "columns": cols, "rows": rows})


@bp.get("/reports-records.csv")
@roles_required("admin", "faculty", "student")
def records_csv():
    rows = svc.attendance_query(g.user, request.args).order_by(AttendanceSession.session_date.desc()).limit(10000).all()
    cols = ["Date", "Roll No", "Student", "Class", "Subject", "Status", "Method", "Marked At"]
    data = [[r.session.session_date, r.student.roll_number, r.student.user.full_name, r.session.classroom.name,
             r.session.subject.name, r.status, r.method, r.marked_at.isoformat(timespec="seconds")] for r in rows]
    return Response(report_service.to_csv(cols, data), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=attendance-records.csv"})


# ---------------- analytics ----------------
def _monthly(filters):
    agg = {}
    for st, s, status in svc.iter_statuses(**filters):
        if status == "excused": continue
        m = s.session_date.strftime("%Y-%m")
        a = agg.setdefault(m, [0, 0]); a[1] += 1; a[0] += status == "present"
    return [{"month": m, "present": p, "total": t, "percentage": round(100 * p / t, 1) if t else 0} for m, (p, t) in sorted(agg.items())]


@bp.get("/analytics/admin")
@roles_required("admin")
def admin_dash():
    rows = svc.overall_by_student()
    tp, tt = sum(r["present"] for r in rows), sum(r["total"] for r in rows)
    depts = {d.id: d.name for d in Department.query.all()}
    by_dept = {}
    for r in rows:
        a = by_dept.setdefault(r["department_id"], [0, 0]); a[0] += r["present"]; a[1] += r["total"]
    today = date.today()
    thr = get_float("min_attendance_percent")
    low = [r for r in rows if r["percentage"] is not None and r["percentage"] < thr]
    return ok({
        "totals": {"students": Student.query.count(), "faculty": Faculty.query.count(), "departments": Department.query.count(),
                   "classes": ClassRoom.query.count(), "sessions": AttendanceSession.query.count()},
        "today": {"sessions": AttendanceSession.query.filter_by(session_date=today).count(),
                  "present_marks": Attendance.query.join(AttendanceSession).filter(AttendanceSession.session_date == today, Attendance.status == "present").count()},
        "overall_percentage": round(100 * tp / tt, 1) if tt else None,
        "department_wise": [{"department": depts.get(k), "percentage": round(100 * p / t, 1) if t else None} for k, (p, t) in by_dept.items()],
        "monthly": _monthly({}), "threshold": thr,
        "low_attendance": sorted(low, key=lambda r: r["percentage"])[:10], "low_attendance_count": len(low),
        "recent_activity": [{"actor": a.actor.email if a.actor else None, "action": a.action, "created_at": a.created_at.isoformat()}
                            for a in AuditLog.query.order_by(AuditLog.id.desc()).limit(10)]})


@bp.get("/analytics/faculty")
@roles_required("faculty")
def faculty_dash():
    fid = g.user.faculty.id
    today = date.today()
    assigns = FacultyAssignment.query.filter_by(faculty_id=fid).all()
    sessions_today = AttendanceSession.query.filter_by(faculty_id=fid, session_date=today).all()
    pres = sum(Attendance.query.filter_by(session_id=s.id, status="present").count() for s in sessions_today)
    total = sum(Student.query.filter_by(class_id=s.class_id).count() for s in sessions_today)
    tt = Timetable.query.filter_by(faculty_id=fid, weekday=today.weekday()).order_by(Timetable.start_time).all()
    from ..utils.serializers import serialize_assignment, serialize_timetable
    return ok({"assignments": [serialize_assignment(a) for a in assigns], "today_timetable": [serialize_timetable(t) for t in tt],
               "today": {"sessions": len(sessions_today), "present": pres, "absent": max(total - pres, 0)},
               "history_sessions": AttendanceSession.query.filter_by(faculty_id=fid).count(),
               "threshold": get_float("min_attendance_percent"), "low_attendance": svc.low_attendance(faculty_id=fid)[:10]})


@bp.get("/analytics/student")
@roles_required("student")
def student_dash():
    st = g.user.student
    summ = svc.compute_summary(student_id=st.id)
    tp, tt = sum(r["present"] for r in summ), sum(r["total"] for r in summ)
    pct = round(100 * tp / tt, 1) if tt else None
    thr = get_float("min_attendance_percent")
    recent = (Attendance.query.filter_by(student_id=st.id).join(AttendanceSession)
              .order_by(AttendanceSession.session_date.desc(), Attendance.id.desc()).limit(8).all())
    from ..utils.serializers import serialize_attendance
    return ok({"student": {"name": g.user.full_name, "roll_number": st.roll_number, "class_name": st.classroom.name if st.classroom else None,
                           "department": st.department.name if st.department else None},
               "total_classes": tt, "attended": tp, "missed": tt - tp, "percentage": pct, "threshold": thr,
               "low_attendance": pct is not None and pct < thr, "subjects": summ, "monthly": _monthly({"student_id": st.id}),
               "recent": [serialize_attendance(a) for a in recent]})
