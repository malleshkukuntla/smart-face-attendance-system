from datetime import timedelta

from flask import Blueprint, g, request

from ..extensions import db
from ..models import ConsentRecord, FaceEmbedding, Student, utcnow
from ..services import face_service
from ..utils.helpers import ApiError, audit, body, get_int, get_or_404, ok, rate_limit, require, roles_required

bp = Blueprint("face", __name__, url_prefix="/api/face")
CONSENT_VERSION = "v1"
CONSENT_TEXT = ("I consent to the college collecting facial measurements (a numeric template, not my photo) to mark my attendance. "
                "The template is encrypted, visible to no one through the application, and I can withdraw consent and delete it at any time. "
                "Manual attendance remains available if I decline.")


def _consented(student_id):
    last = ConsentRecord.query.filter_by(student_id=student_id).order_by(ConsentRecord.id.desc()).first()
    return bool(last and last.granted)


@bp.get("/status")
@roles_required("student")
def status():
    sid = g.user.student.id
    last = FaceEmbedding.query.filter_by(student_id=sid).order_by(FaceEmbedding.enrolled_at.desc()).first()
    return ok({"consent_granted": _consented(sid), "consent_text": CONSENT_TEXT, "consent_version": CONSENT_VERSION,
               "enrolled": last is not None, "enrolled_at": last.enrolled_at.isoformat() if last else None,
               "samples": FaceEmbedding.query.filter_by(student_id=sid).count()})


@bp.post("/consent")
@roles_required("student")
def consent():
    d = body()
    require(d, "granted")
    sid = g.user.student.id
    granted = bool(d["granted"])
    db.session.add(ConsentRecord(student_id=sid, granted=granted, text_version=CONSENT_VERSION, ip_address=request.remote_addr))
    removed = 0
    if not granted:     # withdrawal deletes biometric data
        removed = FaceEmbedding.query.filter_by(student_id=sid).delete()
    audit("face.consent_granted" if granted else "face.consent_withdrawn", "student", sid, {"embeddings_deleted": removed})
    db.session.commit()
    return ok({"consent_granted": granted, "embeddings_deleted": removed}, "Consent recorded")


@bp.post("/enroll")
@roles_required("student")
@rate_limit(20)
def enroll():
    s = g.user.student
    if not _consented(s.id):
        raise ApiError("Consent is required before face enrollment", 403)
    d = body()
    n = face_service.enroll(s, d.get("frames"), replace=bool(d.get("replace")))
    return ok({"samples": n}, "Face enrolled successfully", 201)


@bp.delete("")
@roles_required("student")
def delete_own():
    n = FaceEmbedding.query.filter_by(student_id=g.user.student.id).delete()
    audit("face.delete", "student", g.user.student.id, {"deleted": n})
    db.session.commit()
    return ok({"deleted": n}, "Face data deleted")


@bp.delete("/student/<int:sid>")
@roles_required("admin")
def delete_for_student(sid):
    get_or_404(Student, sid, "Student")
    n = FaceEmbedding.query.filter_by(student_id=sid).delete()
    audit("face.delete_by_admin", "student", sid, {"deleted": n})
    db.session.commit()
    return ok({"deleted": n}, "Face data deleted; the student may re-enroll")


@bp.post("/purge-expired")
@roles_required("admin")
def purge_expired():
    cutoff = utcnow() - timedelta(days=get_int("face_retention_days"))
    n = FaceEmbedding.query.filter(FaceEmbedding.enrolled_at < cutoff).delete()
    audit("face.retention_purge", "face_embeddings", None, {"deleted": n})
    db.session.commit()
    return ok({"deleted": n}, "Expired face data purged")
