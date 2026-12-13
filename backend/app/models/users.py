from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db
from .base import DictMixin, TimestampMixin, utcnow


class User(db.Model, TimestampMixin, DictMixin):
    __tablename__ = "users"
    _hidden = ("password_hash",)
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, index=True)
    full_name = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(20))
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    email_verified = db.Column(db.Boolean, default=False, nullable=False)
    last_login_at = db.Column(db.DateTime)
    __table_args__ = (db.CheckConstraint("role in ('admin','faculty','student')", name="ck_users_role"),)

    def set_password(self, raw):
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw):
        return check_password_hash(self.password_hash, raw)


class Admin(db.Model, TimestampMixin, DictMixin):
    __tablename__ = "admins"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    user = db.relationship("User", backref=db.backref("admin", uselist=False, cascade="all, delete-orphan"))


class Faculty(db.Model, TimestampMixin, DictMixin):
    __tablename__ = "faculty"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    employee_id = db.Column(db.String(50), unique=True, nullable=False, index=True)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=False, index=True)
    user = db.relationship("User", backref=db.backref("faculty", uselist=False, cascade="all, delete-orphan"))
    department = db.relationship("Department")


class Student(db.Model, TimestampMixin, DictMixin):
    __tablename__ = "students"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    roll_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=False, index=True)
    academic_year_id = db.Column(db.Integer, db.ForeignKey("academic_years.id"), nullable=False)
    class_id = db.Column(db.Integer, db.ForeignKey("classes.id"), index=True)
    registered_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    user = db.relationship("User", backref=db.backref("student", uselist=False, cascade="all, delete-orphan"))
    department = db.relationship("Department")
    classroom = db.relationship("ClassRoom")
    academic_year = db.relationship("AcademicYear")


class FacultyRequest(db.Model, TimestampMixin, DictMixin):
    """Public faculty sign-up request. No login exists until an admin approves it."""
    __tablename__ = "faculty_requests"
    _hidden = ("password_hash",)
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(255), nullable=False, index=True)
    phone = db.Column(db.String(20))
    employee_id = db.Column(db.String(50), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(10), nullable=False, default="pending", index=True)
    reviewed_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    reviewed_at = db.Column(db.DateTime)
    remarks = db.Column(db.String(255))
    department = db.relationship("Department")
    __table_args__ = (db.CheckConstraint("status in ('pending','approved','rejected')", name="ck_freq_status"),)
