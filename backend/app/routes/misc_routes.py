"""Leave requests, notifications, profile, settings, audit logs, backups."""
import json

from flask import Blueprint, g, request

from ..extensions import db
from ..models import (AuditLog, ClassRoom, FacultyAssignment, LeaveRequest, Notification, Student, SystemSettings, User, utcnow)
from ..services import backup_service
from ..utils.helpers import (DEFAULT_SETTINGS, PHONE_RE, ApiError, audit, body, get_or_404, notify, ok, paginate, require,
                             roles_required, sort_clause, to_date, to_int)
from ..utils.serializers import serialize_leave, serialize_user

bp = Blueprint("misc", __name__, url_prefix="/api")


# ---------------- leave ----------------
@bp.post("/leaves")
@roles_required("student")
def submit_leave():
    d = body()
    require(d, "start_date", "end_date", "reason")
    a, b = to_date(d["start_date"], "start_date"), to_date(d["end_date"], "end_date")
    reason = str(d["reason"]).strip()
    if b < a: raise ApiError("Validation failed", 422, {"end_date": "Must not be before start date"})
    if len(reason) < 5: raise ApiError("Validation failed", 422, {"reason": "Please give a short reason"})
    st = g.user.student
    clash = LeaveRequest.query.filter(LeaveRequest.student_id == st.id, LeaveRequest.status.in_(("pending", "approved")),
                                      LeaveRequest.start_date <= b, LeaveRequest.end_date >= a).first()
    if clash: raise ApiError("You already have a pending or approved leave overlapping these dates", 409)
    lv = LeaveRequest(student_id=st.id, start_date=a, end_date=b, reason=reason[:500])
    db.session.add(lv)
    db.session.flush()
    targets = {x.faculty.user_id for x in FacultyAssignment.query.filter_by(class_id=st.class_id).all()} if st.class_id else set()
    targets = targets or {u.id for u in User.query.filter_by(role="admin", is_active=True).all()}
    for uid in targets:
        notify(uid, "Leave request submitted", f"{g.user.full_name} requested leave {a} to {b}.", "leave")
    audit("leave.submit", "leave_request", lv.id)
    db.session.commit()
    return ok(serialize_leave(lv), "Leave request submitted", 201)


def _leave_scope(q):
    if g.user.role == "student":
        return q.filter(LeaveRequest.student_id == g.user.student.id)
    if g.user.role == "faculty":
        cids = [x.class_id for x in FacultyAssignment.query.filter_by(faculty_id=g.user.faculty.id).all()]
        return q.join(Student, Student.id == LeaveRequest.student_id).filter(Student.class_id.in_(cids or [-1]))
    return q


@bp.get("/leaves")
@roles_required("student", "faculty", "admin")
def list_leaves():
    q = _leave_scope(LeaveRequest.query)
    if request.args.get("status"): q = q.filter(LeaveRequest.status == request.args["status"])
    return ok(paginate(q.order_by(LeaveRequest.id.desc()), serialize_leave))


@bp.put("/leaves/<int:lid>/review")
@roles_required("faculty", "admin")
def review_leave(lid):
    lv = get_or_404(LeaveRequest, lid, "Leave request")
    if _leave_scope(LeaveRequest.query).filter(LeaveRequest.id == lid).first() is None:
        raise ApiError("You are not authorised to review this request", 403)
    d = body()
    require(d, "status")
    if d["status"] not in ("approved", "rejected"): raise ApiError("Validation failed", 422, {"status": "approved or rejected"})
    if lv.status != "pending": raise ApiError("This request has already been reviewed", 409)
    lv.status, lv.reviewed_by, lv.reviewed_at, lv.remarks = d["status"], g.user.id, utcnow(), (d.get("remarks") or "")[:255]
    notify(lv.student.user_id, f"Leave {lv.status}", f"Your leave {lv.start_date} to {lv.end_date} was {lv.status}. {lv.remarks}".strip(), "leave")
    audit(f"leave.{lv.status}", "leave_request", lv.id)
    db.session.commit()
    return ok(serialize_leave(lv), f"Leave {lv.status}")


# ---------------- notifications ----------------
@bp.get("/notifications")
@roles_required()
def list_notifications():
    q = Notification.query.filter_by(user_id=g.user.id)
    unread = q.filter_by(is_read=False).count()
    if request.args.get("unread") == "1": q = q.filter_by(is_read=False)
    res = paginate(q.order_by(Notification.id.desc()), lambda n: n.to_dict())
    res["unread_count"] = unread
    return ok(res)


@bp.put("/notifications/<int:nid>/read")
@roles_required()
def read_notification(nid):
    n = get_or_404(Notification, nid, "Notification")
    if n.user_id != g.user.id: raise ApiError("Not found", 404)
    n.is_read = True
    db.session.commit()
    return ok(message="Marked as read")


@bp.post("/notifications/read-all")
@roles_required()
def read_all():
    Notification.query.filter_by(user_id=g.user.id, is_read=False).update({"is_read": True})
    db.session.commit()
    return ok(message="All marked as read")


@bp.post("/notifications/announcement")
@roles_required("admin")
def announcement():
    d = body()
    require(d, "title", "message")
    q = User.query.filter_by(is_active=True)
    if d.get("role") in ("student", "faculty", "admin"): q = q.filter_by(role=d["role"])
    users = q.all()
    for u in users: notify(u.id, str(d["title"]), str(d["message"]), "announcement")
    audit("announcement.send", "notification", None, {"recipients": len(users), "role": d.get("role")})
    db.session.commit()
    return ok({"recipients": len(users)}, "Announcement sent in-app (email is not used)")


# ---------------- profile ----------------
@bp.get("/profile")
@roles_required()
def get_profile():
    return ok(serialize_user(g.user))


@bp.put("/profile")
@roles_required()
def update_profile():
    d = body()
    if d.get("full_name"):
        if len(str(d["full_name"]).strip()) < 3: raise ApiError("Validation failed", 422, {"full_name": "Too short"})
        g.user.full_name = str(d["full_name"]).strip()
    if d.get("phone"):
        if not PHONE_RE.match(str(d["phone"]).replace(" ", "")): raise ApiError("Validation failed", 422, {"phone": "Invalid phone"})
        g.user.phone = str(d["phone"]).replace(" ", "")
    audit("profile.update", "user", g.user.id)
    db.session.commit()
    return ok(serialize_user(g.user), "Profile updated")


@bp.get("/profile/activity")
@roles_required()
def my_activity():
    rows = AuditLog.query.filter_by(actor_id=g.user.id).order_by(AuditLog.id.desc()).limit(15).all()
    return ok([{"action": r.action, "created_at": r.created_at.isoformat()} for r in rows])


# ---------------- settings ----------------
NUMERIC = {"min_attendance_percent": (0, 100), "recognition_threshold": (0.2, 0.9), "recognition_margin": (0, 0.5),
           "duplicate_face_threshold": (0.3, 0.95), "liveness_min_yaw_range": (0.1, 1.5),
           "face_retention_days": (1, 3650), "min_face_samples": (3, 15)}


@bp.get("/settings/public")
@roles_required()
def public_settings():
    from ..utils.helpers import get_setting
    return ok({"min_attendance_percent": float(get_setting("min_attendance_percent"))})


@bp.get("/settings")
@roles_required("admin")
def get_settings():
    out = dict(DEFAULT_SETTINGS)
    out.update({r.key: r.value for r in SystemSettings.query.all()})
    return ok(out)


@bp.put("/settings")
@roles_required("admin")
def put_settings():
    d = body()
    changed = {}
    for k, v in d.items():
        if k not in DEFAULT_SETTINGS: raise ApiError(f"Unknown setting: {k}", 422)
        if k == "leave_policy":
            if v not in ("excuse", "none"): raise ApiError("Validation failed", 422, {k: "excuse or none"})
        else:
            lo, hi = NUMERIC[k]
            try: f = float(v)
            except (TypeError, ValueError): raise ApiError("Validation failed", 422, {k: "Must be a number"})
            if not lo <= f <= hi: raise ApiError("Validation failed", 422, {k: f"Between {lo} and {hi}"})
        row = SystemSettings.query.filter_by(key=k).first() or SystemSettings(key=k, value=str(v))
        row.value = str(v)
        db.session.add(row)
        changed[k] = str(v)
    audit("settings.update", "system_settings", None, changed)
    db.session.commit()
    return get_settings()


# ---------------- audit logs ----------------
@bp.get("/audit-logs")
@roles_required("admin")
def audit_logs():
    q = AuditLog.query
    if request.args.get("action"): q = q.filter(AuditLog.action.ilike(f"%{request.args['action']}%"))
    if request.args.get("actor_id"): q = q.filter(AuditLog.actor_id == to_int(request.args["actor_id"]))
    if request.args.get("date_from"): q = q.filter(AuditLog.created_at >= to_date(request.args["date_from"]))

    def ser(a):
        return {"id": a.id, "actor": a.actor.email if a.actor else None, "action": a.action, "entity": a.entity,
                "entity_id": a.entity_id, "details": json.loads(a.details) if a.details else None,
                "ip_address": a.ip_address, "created_at": a.created_at.isoformat()}
    return ok(paginate(q.order_by(AuditLog.id.desc()), ser))


# ---------------- backups ----------------
@bp.get("/admin/backups")
@roles_required("admin")
def backups():
    return ok(backup_service.list_backups())


@bp.post("/admin/backups")
@roles_required("admin")
def make_backup():
    name = backup_service.create()
    audit("backup.create", "backup", name)
    db.session.commit()
    return ok({"filename": name}, "Backup created and validated", 201)


@bp.post("/admin/backups/validate")
@roles_required("admin")
def validate_backup():
    d = body(); require(d, "filename")
    good, msg = backup_service.validate(backup_service.resolve(d["filename"]))
    return ok({"valid": good, "detail": msg})


@bp.post("/admin/backups/restore")
@roles_required("admin")
def restore_backup():
    d = body(); require(d, "filename")
    safety = backup_service.restore(d["filename"])
    return ok({"safety_backup": safety}, "Database restored. Restart the backend and log in again.")
