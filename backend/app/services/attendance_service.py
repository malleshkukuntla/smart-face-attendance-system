"""Attendance business logic: duplicate-safe marking, percentage calculation, listing queries."""
from collections import defaultdict
from datetime import date

from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import (Attendance, AttendanceSession, ClassRoom, Holiday, LeaveRequest, Student, Subject, User, utcnow)
from ..utils.helpers import get_float, get_setting


def mark(session, student_id, status, method, user_id=None, confidence=None, reason=None):
    """Insert an attendance row. Returns (record, created). Safe under concurrent requests because
    the unique constraint (session_id, student_id) decides the winner."""
    existing = Attendance.query.filter_by(session_id=session.id, student_id=student_id).first()
    if existing:
        return existing, False
    try:
        with db.session.begin_nested():
            rec = Attendance(session_id=session.id, student_id=student_id, status=status, method=method,
                             confidence=confidence, marked_by=user_id, marked_at=utcnow(), correction_reason=reason)
            db.session.add(rec)
            db.session.flush()
        return rec, True
    except IntegrityError:
        return Attendance.query.filter_by(session_id=session.id, student_id=student_id).first(), False


def iter_statuses(student_id=None, class_id=None, subject_id=None, department_id=None, faculty_id=None,
                  date_from=None, date_to=None):
    """Yield (student, session, status) with status in present/absent/excused for every
    (student, session) pair of the student's own class. Holiday dates are skipped."""
    q = AttendanceSession.query
    if class_id: q = q.filter(AttendanceSession.class_id == class_id)
    if subject_id: q = q.filter(AttendanceSession.subject_id == subject_id)
    if faculty_id: q = q.filter(AttendanceSession.faculty_id == faculty_id)
    if date_from: q = q.filter(AttendanceSession.session_date >= date_from)
    if date_to: q = q.filter(AttendanceSession.session_date <= date_to)
    if department_id: q = q.join(ClassRoom, ClassRoom.id == AttendanceSession.class_id).filter(ClassRoom.department_id == department_id)
    holidays = {h.date for h in Holiday.query.filter_by(kind="holiday").all()}
    sessions = [s for s in q.all() if s.session_date not in holidays]
    if not sessions:
        return
    by_class = defaultdict(list)
    for s in sessions:
        by_class[s.class_id].append(s)
    sq = Student.query.filter(Student.class_id.in_(list(by_class)))
    if student_id: sq = sq.filter(Student.id == student_id)
    students = sq.all()
    recs = {}
    sids = [s.id for s in sessions]
    for a in Attendance.query.filter(Attendance.session_id.in_(sids)).all():
        recs[(a.session_id, a.student_id)] = a.status
    excuse = get_setting("leave_policy") == "excuse"
    leaves = defaultdict(list)
    if excuse:
        for l in LeaveRequest.query.filter_by(status="approved").all():
            leaves[l.student_id].append((l.start_date, l.end_date))
    for st in students:
        for s in by_class[st.class_id]:
            status = recs.get((s.id, st.id), "absent")
            if status == "absent" and any(a <= s.session_date <= b for a, b in leaves.get(st.id, [])):
                status = "excused"
            yield st, s, status


def compute_summary(**filters):
    """Per (student, subject) totals. Excused sessions are not counted in the denominator."""
    agg = {}
    names = {s.id: s.name for s in Subject.query.all()}
    for st, s, status in iter_statuses(**filters):
        key = (st.id, s.subject_id)
        row = agg.setdefault(key, {"student_id": st.id, "roll_number": st.roll_number, "student_name": st.user.full_name,
                                   "class_id": st.class_id, "department_id": st.department_id, "subject_id": s.subject_id,
                                   "subject_name": names.get(s.subject_id), "total": 0, "present": 0, "absent": 0, "excused": 0})
        if status == "excused":
            row["excused"] += 1
        else:
            row["total"] += 1
            row["present" if status == "present" else "absent"] += 1
    rows = list(agg.values())
    for r in rows:
        r["percentage"] = round(100 * r["present"] / r["total"], 2) if r["total"] else None
    return rows


def overall_by_student(**filters):
    agg = {}
    for r in compute_summary(**filters):
        a = agg.setdefault(r["student_id"], {"student_id": r["student_id"], "roll_number": r["roll_number"],
                                             "student_name": r["student_name"], "class_id": r["class_id"],
                                             "department_id": r["department_id"], "total": 0, "present": 0})
        a["total"] += r["total"]; a["present"] += r["present"]
    for a in agg.values():
        a["percentage"] = round(100 * a["present"] / a["total"], 2) if a["total"] else None
    return list(agg.values())


def low_attendance(**filters):
    thr = get_float("min_attendance_percent")
    return sorted([r for r in overall_by_student(**filters) if r["percentage"] is not None and r["percentage"] < thr],
                  key=lambda r: r["percentage"])


def attendance_query(user, args):
    """Role-scoped, filterable attendance listing."""
    q = (Attendance.query.join(AttendanceSession, AttendanceSession.id == Attendance.session_id)
         .join(Student, Student.id == Attendance.student_id).join(User, User.id == Student.user_id))
    if user.role == "student":
        q = q.filter(Attendance.student_id == user.student.id)
    elif user.role == "faculty":
        q = q.filter(AttendanceSession.faculty_id == user.faculty.id)
    elif args.get("faculty_id"):
        q = q.filter(AttendanceSession.faculty_id == int(args["faculty_id"]))
    if args.get("student_id") and user.role != "student": q = q.filter(Attendance.student_id == int(args["student_id"]))
    if args.get("class_id"): q = q.filter(AttendanceSession.class_id == int(args["class_id"]))
    if args.get("subject_id"): q = q.filter(AttendanceSession.subject_id == int(args["subject_id"]))
    if args.get("session_id"): q = q.filter(Attendance.session_id == int(args["session_id"]))
    if args.get("department_id"): q = q.filter(Student.department_id == int(args["department_id"]))
    if args.get("status") in ("present", "absent"): q = q.filter(Attendance.status == args["status"])
    if args.get("date_from"): q = q.filter(AttendanceSession.session_date >= date.fromisoformat(args["date_from"]))
    if args.get("date_to"): q = q.filter(AttendanceSession.session_date <= date.fromisoformat(args["date_to"]))
    if args.get("month"):
        y, m = args["month"].split("-")
        start = date(int(y), int(m), 1)
        end = date(int(y) + (int(m) == 12), int(m) % 12 + 1, 1)
        q = q.filter(AttendanceSession.session_date >= start, AttendanceSession.session_date < end)
    if args.get("q"):
        like = f"%{args['q'].strip()}%"
        q = q.filter(db.or_(User.full_name.ilike(like), Student.roll_number.ilike(like)))
    return q
