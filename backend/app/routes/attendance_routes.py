from datetime import date

from flask import Blueprint, g, jsonify, request
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import (Attendance, AttendanceSession, ClassRoom, Faculty, FacultyAssignment, Holiday, Student,
                      UnknownFaceAlert, User, utcnow)
from ..services import attendance_service as svc
from ..services import face_service
from ..utils.helpers import (ApiError, audit, body, get_or_404, notify, ok, paginate, require, roles_required, sort_clause,
                             to_date, to_int, get_float)
from ..utils.serializers import serialize_assignment, serialize_attendance, serialize_session

bp = Blueprint("attendance", __name__, url_prefix="/api")


def _can_manage(session):
    if g.user.role == "admin":
        return True
    return g.user.role == "faculty" and session.faculty_id == g.user.faculty.id


def _session(sid):
    s = get_or_404(AttendanceSession, sid, "Session")
    if not _can_manage(s):
        raise ApiError("You do not manage this session", 403)
    return s


@bp.get("/my-assignments")
@roles_required("faculty", "admin")
def my_assignments():
    q = FacultyAssignment.query
    if g.user.role == "faculty":
        q = q.filter_by(faculty_id=g.user.faculty.id)
    return ok([serialize_assignment(a) for a in q.all()])


@bp.post("/sessions")
@roles_required("faculty", "admin")
def start_session():
    d = body()
    require(d, "class_id", "subject_id")
    cid, sid = to_int(d["class_id"], "class_id"), to_int(d["subject_id"], "subject_id")
    if g.user.role == "faculty":
        fid = g.user.faculty.id
    else:
        require(d, "faculty_id")
        fid = get_or_404(Faculty, to_int(d["faculty_id"], "faculty_id"), "Faculty").id
    if not FacultyAssignment.query.filter_by(faculty_id=fid, class_id=cid, subject_id=sid).first():
        raise ApiError("Faculty is not assigned to this class and subject", 403)
    today = date.today()
    if Holiday.query.filter_by(date=today, kind="holiday").first():
        raise ApiError("Today is marked as a holiday in the academic calendar", 409)
    active = AttendanceSession.query.filter_by(faculty_id=fid, class_id=cid, subject_id=sid, status="active").first()
    if active:
        raise ApiError(f"A session is already active for this class and subject (id {active.id})", 409, {"session_id": active.id})
    s = AttendanceSession(class_id=cid, subject_id=sid, faculty_id=fid, session_date=today, started_at=utcnow(), status="active")
    db.session.add(s)
    db.session.flush()
    audit("session.start", "attendance_session", s.id)
    db.session.commit()
    return ok(serialize_session(s), "Attendance session started", 201)


@bp.post("/sessions/<int:sid>/stop")
@roles_required("faculty", "admin")
def stop_session(sid):
    s = _session(sid)
    if s.status != "active":
        raise ApiError("Session is already closed", 409)
    s.status, s.ended_at = "closed", utcnow()
    audit("session.stop", "attendance_session", s.id)
    thr = get_float("min_attendance_percent")
    for r in svc.overall_by_student(class_id=s.class_id, subject_id=s.subject_id):
        if r["percentage"] is not None and r["percentage"] < thr:
            st = db.session.get(Student, r["student_id"])
            notify(st.user_id, "Low attendance", f"Your attendance in {s.subject.name} is {r['percentage']}% (minimum {thr:g}%).", "low_attendance")
    db.session.commit()
    return ok(serialize_session(s), "Session closed")


@bp.get("/sessions")
@roles_required("faculty", "admin")
def list_sessions():
    q = AttendanceSession.query
    if g.user.role == "faculty":
        q = q.filter_by(faculty_id=g.user.faculty.id)
    for f in ("class_id", "subject_id", "status"):
        if request.args.get(f): q = q.filter(getattr(AttendanceSession, f) == request.args[f])
    if g.user.role == "admin" and request.args.get("faculty_id"): q = q.filter_by(faculty_id=to_int(request.args["faculty_id"]))
    if request.args.get("date_from"): q = q.filter(AttendanceSession.session_date >= to_date(request.args["date_from"], "date_from"))
    if request.args.get("date_to"): q = q.filter(AttendanceSession.session_date <= to_date(request.args["date_to"], "date_to"))
    q = q.order_by(sort_clause({"date": AttendanceSession.session_date, "started": AttendanceSession.started_at}, "started"))

    def ser(s):
        d = serialize_session(s)
        d["present_count"] = Attendance.query.filter_by(session_id=s.id, status="present").count()
        d["total_students"] = Student.query.filter_by(class_id=s.class_id).count()
        return d
    return ok(paginate(q, ser))


def _roster(s):
    students = Student.query.join(User, User.id == Student.user_id).filter(Student.class_id == s.class_id).order_by(Student.roll_number).all()
    recs = {a.student_id: a for a in Attendance.query.filter_by(session_id=s.id).all()}
    present, absent = [], []
    for st in students:
        a = recs.get(st.id)
        row = {"student_id": st.id, "name": st.user.full_name, "roll_number": st.roll_number,
               "record_id": a.id if a else None, "method": a.method if a else None,
               "marked_at": a.marked_at.isoformat() if a else None}
        (present if a and a.status == "present" else absent).append(row)
    return present, absent


@bp.get("/sessions/<int:sid>/live")
@roles_required("faculty", "admin")
def live(sid):
    s = _session(sid)
    present, absent = _roster(s)
    total = len(present) + len(absent)
    recent = sorted(present, key=lambda r: r["marked_at"], reverse=True)[:10]
    alerts = UnknownFaceAlert.query.filter_by(session_id=s.id).order_by(UnknownFaceAlert.id.desc()).limit(10).all()
    return ok({"session": serialize_session(s), "total": total, "present_count": len(present), "absent_count": len(absent),
               "percentage": round(100 * len(present) / total, 1) if total else 0, "present": present, "absent": absent,
               "recent": recent, "alerts": [{"id": a.id, "reason": a.reason, "created_at": a.created_at.isoformat()} for a in alerts],
               "server_time": utcnow().isoformat()})


@bp.post("/sessions/<int:sid>/verify")
@roles_required("faculty", "admin")
def verify(sid):
    s = _session(sid)
    d = body()
    result = face_service.verify_and_mark(s, d.get("frames"), g.user.id)
    if result["status"] in ("low_quality", "rejected"):
        return jsonify({"success": False, "message": result["message"], "data": result}), 422
    return ok(result, result.get("message"))


@bp.post("/sessions/<int:sid>/manual")
@roles_required("faculty", "admin")
def manual(sid):
    s = _session(sid)
    d = body()
    recs = d.get("records")
    if not isinstance(recs, list) or not recs:
        raise ApiError("Validation failed", 422, {"records": "Provide a non-empty list"})
    reason = (d.get("reason") or "").strip()
    class_ids = {st.id for st in Student.query.filter_by(class_id=s.class_id).all()}
    created = updated = skipped = 0
    for r in recs:
        stid, status = to_int(r.get("student_id"), "student_id"), r.get("status")
        if status not in ("present", "absent"):
            raise ApiError("Validation failed", 422, {"status": "present or absent"})
        if stid not in class_ids:
            raise ApiError(f"Student {stid} is not in this class", 422)
        existing = Attendance.query.filter_by(session_id=s.id, student_id=stid).first()
        if existing and existing.status == status:
            skipped += 1
            continue
        if existing:
            if len(reason) < 3:
                raise ApiError("A reason is required to change an existing record", 422, {"reason": "Required"})
            old = existing.status
            existing.status, existing.method, existing.marked_by, existing.correction_reason = status, "manual", g.user.id, reason[:255]
            existing.marked_at = utcnow()
            audit("attendance.correct", "attendance", existing.id, {"from": old, "to": status, "reason": reason})
            updated += 1
        else:
            rec, made = svc.mark(s, stid, status, "manual", g.user.id, reason=reason[:255] or None)
            if made:
                created += 1
                audit("attendance.manual", "attendance", rec.id, {"status": status})
                if status == "present":
                    notify(db.session.get(Student, stid).user_id, "Attendance marked", f"Marked present for {s.subject.name} on {s.session_date}.", "attendance")
            else:
                skipped += 1
    db.session.commit()
    return ok({"created": created, "updated": updated, "skipped": skipped}, "Manual attendance saved")


@bp.put("/attendance/<int:aid>")
@roles_required("faculty", "admin")
def correct(aid):
    a = get_or_404(Attendance, aid, "Attendance record")
    _session(a.session_id)
    d = body()
    require(d, "status", "reason")
    if d["status"] not in ("present", "absent") or len(str(d["reason"]).strip()) < 3:
        raise ApiError("Validation failed", 422, {"status": "present or absent", "reason": "At least 3 characters"})
    old = a.status
    a.status, a.method, a.marked_by, a.correction_reason, a.marked_at = d["status"], "manual", g.user.id, str(d["reason"]).strip()[:255], utcnow()
    audit("attendance.correct", "attendance", a.id, {"from": old, "to": a.status, "reason": a.correction_reason})
    notify(a.student.user_id, "Attendance corrected", f"Your attendance for {a.session.subject.name} on {a.session.session_date} is now {a.status}.", "attendance")
    db.session.commit()
    return ok(serialize_attendance(a), "Attendance corrected")


@bp.get("/attendance")
@roles_required("admin", "faculty", "student")
def list_attendance():
    try:
        q = svc.attendance_query(g.user, request.args)
    except ValueError:
        raise ApiError("Invalid filter value", 422)
    q = q.order_by(sort_clause({"date": AttendanceSession.session_date, "marked": Attendance.marked_at,
                                "roll": Student.roll_number, "name": User.full_name}, "date"))
    return ok(paginate(q, serialize_attendance))


@bp.get("/alerts")
@roles_required("faculty", "admin")
def alerts():
    q = UnknownFaceAlert.query.join(AttendanceSession, AttendanceSession.id == UnknownFaceAlert.session_id)
    if g.user.role == "faculty":
        q = q.filter(AttendanceSession.faculty_id == g.user.faculty.id)
    q = q.order_by(UnknownFaceAlert.id.desc())
    return ok(paginate(q, lambda a: {"id": a.id, "session_id": a.session_id, "subject": a.session.subject.name,
                                     "class": a.session.classroom.name, "reason": a.reason, "created_at": a.created_at.isoformat()}))
