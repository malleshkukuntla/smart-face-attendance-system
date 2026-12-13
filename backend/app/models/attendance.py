from ..extensions import db
from .base import DictMixin, TimestampMixin, utcnow


class FaceEmbedding(db.Model, TimestampMixin, DictMixin):
    """Encrypted face embedding (128-d SFace vector). Never exposed by any API."""
    __tablename__ = "face_embeddings"
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    embedding_enc = db.Column(db.LargeBinary, nullable=False)
    quality = db.Column(db.Float)
    enrolled_at = db.Column(db.DateTime, default=utcnow, nullable=False)


class ConsentRecord(db.Model, TimestampMixin, DictMixin):
    __tablename__ = "consent_records"
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    granted = db.Column(db.Boolean, nullable=False)
    text_version = db.Column(db.String(20), nullable=False)
    ip_address = db.Column(db.String(64))


class AttendanceSession(db.Model, TimestampMixin, DictMixin):
    __tablename__ = "attendance_sessions"
    id = db.Column(db.Integer, primary_key=True)
    class_id = db.Column(db.Integer, db.ForeignKey("classes.id"), nullable=False, index=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False, index=True)
    faculty_id = db.Column(db.Integer, db.ForeignKey("faculty.id"), nullable=False, index=True)
    session_date = db.Column(db.Date, nullable=False, index=True)
    started_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    ended_at = db.Column(db.DateTime)
    status = db.Column(db.String(10), nullable=False, default="active", index=True)
    classroom = db.relationship("ClassRoom")
    subject = db.relationship("Subject")
    faculty = db.relationship("Faculty")
    __table_args__ = (db.CheckConstraint("status in ('active','closed')", name="ck_session_status"),)


class Attendance(db.Model, TimestampMixin, DictMixin):
    __tablename__ = "attendance"
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("attendance_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    status = db.Column(db.String(10), nullable=False)
    method = db.Column(db.String(10), nullable=False)  # face | manual
    confidence = db.Column(db.Float)
    marked_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    marked_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    correction_reason = db.Column(db.String(255))
    session = db.relationship("AttendanceSession")
    student = db.relationship("Student")
    # Duplicate prevention at database level
    __table_args__ = (db.UniqueConstraint("session_id", "student_id", name="uq_attendance_session_student"),
                      db.CheckConstraint("status in ('present','absent')", name="ck_attendance_status"),
                      db.CheckConstraint("method in ('face','manual')", name="ck_attendance_method"))


class UnknownFaceAlert(db.Model, TimestampMixin, DictMixin):
    """Only metadata; no image or embedding of the unknown person is stored."""
    __tablename__ = "unknown_face_alerts"
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("attendance_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    reason = db.Column(db.String(120), nullable=False)
    session = db.relationship("AttendanceSession")


class LeaveRequest(db.Model, TimestampMixin, DictMixin):
    __tablename__ = "leave_requests"
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    reason = db.Column(db.String(500), nullable=False)
    status = db.Column(db.String(10), nullable=False, default="pending", index=True)
    reviewed_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    reviewed_at = db.Column(db.DateTime)
    remarks = db.Column(db.String(255))
    student = db.relationship("Student")
    __table_args__ = (db.CheckConstraint("status in ('pending','approved','rejected')", name="ck_leave_status"),
                      db.CheckConstraint("end_date >= start_date", name="ck_leave_dates"))


class Notification(db.Model, TimestampMixin, DictMixin):
    __tablename__ = "notifications"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.String(500), nullable=False)
    kind = db.Column(db.String(30), nullable=False, default="info")
    is_read = db.Column(db.Boolean, nullable=False, default=False)
