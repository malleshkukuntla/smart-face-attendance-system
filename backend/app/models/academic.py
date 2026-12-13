from ..extensions import db
from .base import DictMixin, TimestampMixin


class Department(db.Model, TimestampMixin, DictMixin):
    __tablename__ = "departments"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)


class AcademicYear(db.Model, TimestampMixin, DictMixin):
    __tablename__ = "academic_years"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    is_current = db.Column(db.Boolean, default=False, nullable=False)


class Semester(db.Model, TimestampMixin, DictMixin):
    __tablename__ = "semesters"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    academic_year_id = db.Column(db.Integer, db.ForeignKey("academic_years.id"), nullable=False, index=True)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    __table_args__ = (db.UniqueConstraint("name", "academic_year_id", name="uq_semester_name_year"),)


class ClassRoom(db.Model, TimestampMixin, DictMixin):
    __tablename__ = "classes"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=False, index=True)
    academic_year_id = db.Column(db.Integer, db.ForeignKey("academic_years.id"), nullable=False, index=True)
    department = db.relationship("Department")
    academic_year = db.relationship("AcademicYear")
    __table_args__ = (db.UniqueConstraint("name", "department_id", "academic_year_id", name="uq_class"),)


class Subject(db.Model, TimestampMixin, DictMixin):
    __tablename__ = "subjects"
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(30), unique=True, nullable=False)
    name = db.Column(db.String(150), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=False, index=True)
    department = db.relationship("Department")


class FacultyAssignment(db.Model, TimestampMixin, DictMixin):
    __tablename__ = "faculty_assignments"
    id = db.Column(db.Integer, primary_key=True)
    faculty_id = db.Column(db.Integer, db.ForeignKey("faculty.id", ondelete="CASCADE"), nullable=False, index=True)
    class_id = db.Column(db.Integer, db.ForeignKey("classes.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False)
    faculty = db.relationship("Faculty")
    classroom = db.relationship("ClassRoom")
    subject = db.relationship("Subject")
    __table_args__ = (db.UniqueConstraint("faculty_id", "class_id", "subject_id", name="uq_assignment"),)


class Enrollment(db.Model, TimestampMixin, DictMixin):
    __tablename__ = "enrollments"
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    class_id = db.Column(db.Integer, db.ForeignKey("classes.id", ondelete="CASCADE"), nullable=False)
    academic_year_id = db.Column(db.Integer, db.ForeignKey("academic_years.id"), nullable=False)
    __table_args__ = (db.UniqueConstraint("student_id", "class_id", "academic_year_id", name="uq_enrollment"),)


class Timetable(db.Model, TimestampMixin, DictMixin):
    __tablename__ = "timetables"
    id = db.Column(db.Integer, primary_key=True)
    class_id = db.Column(db.Integer, db.ForeignKey("classes.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False)
    faculty_id = db.Column(db.Integer, db.ForeignKey("faculty.id", ondelete="CASCADE"), nullable=False, index=True)
    weekday = db.Column(db.Integer, nullable=False)  # 0=Monday .. 6=Sunday
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    room = db.Column(db.String(50))
    __table_args__ = (db.CheckConstraint("weekday between 0 and 6", name="ck_weekday"),)


class Holiday(db.Model, TimestampMixin, DictMixin):
    """Academic calendar entry. kind: holiday | working | exam | event"""
    __tablename__ = "holidays"
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False)
    kind = db.Column(db.String(20), nullable=False, default="holiday")
    __table_args__ = (db.UniqueConstraint("date", "name", name="uq_holiday"),
                      db.CheckConstraint("kind in ('holiday','working','exam','event')", name="ck_holiday_kind"))
