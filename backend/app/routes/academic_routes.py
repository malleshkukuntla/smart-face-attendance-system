from flask import Blueprint

from ..extensions import db
from ..models import (AcademicYear, ClassRoom, Department, Faculty, FacultyAssignment, Holiday, Semester, Student,
                      Subject, Timetable)
from ..utils.helpers import ApiError, notify
from ..utils.serializers import serialize_assignment, serialize_class, serialize_subject, serialize_timetable
from .crud import register_crud

bp = Blueprint("academic", __name__, url_prefix="/api")

register_crud(bp, "departments", Department, {"name": "str", "code": "str"}, required=("name", "code"), label="department")


def _year_hook(data, obj):
    s, e = data.get("start_date", obj.start_date if obj else None), data.get("end_date", obj.end_date if obj else None)
    if s and e and e <= s:
        raise ApiError("Validation failed", 422, {"end_date": "Must be after start date"})
    if data.get("is_current"):
        AcademicYear.query.update({"is_current": False})


register_crud(bp, "academic-years", AcademicYear, {"name": "str", "start_date": "date", "end_date": "date", "is_current": "bool"},
              required=("name", "start_date", "end_date"), hook=_year_hook, label="academic_year")


def _sem_hook(data, obj):
    s, e = data.get("start_date", obj.start_date if obj else None), data.get("end_date", obj.end_date if obj else None)
    if s and e and e <= s:
        raise ApiError("Validation failed", 422, {"end_date": "Must be after start date"})


register_crud(bp, "semesters", Semester, {"name": "str", "academic_year_id": "int", "start_date": "date", "end_date": "date"},
              required=("name", "academic_year_id", "start_date", "end_date"), hook=_sem_hook, label="semester",
              filters=("academic_year_id",))
register_crud(bp, "classes", ClassRoom, {"name": "str", "department_id": "int", "academic_year_id": "int"},
              required=("name", "department_id", "academic_year_id"), serializer=serialize_class, label="class",
              filters=("department_id", "academic_year_id"))
register_crud(bp, "subjects", Subject, {"code": "str", "name": "str", "department_id": "int"},
              required=("code", "name", "department_id"), serializer=serialize_subject, label="subject", filters=("department_id",))
register_crud(bp, "faculty-assignments", FacultyAssignment, {"faculty_id": "int", "class_id": "int", "subject_id": "int"},
              required=("faculty_id", "class_id", "subject_id"), serializer=serialize_assignment, label="assignment",
              filters=("faculty_id", "class_id"), write_roles=("admin",), read_roles=("admin", "faculty"))
def _holiday_hook(data, obj):
    if data.get("kind", "holiday") not in ("holiday", "working", "exam", "event"):
        raise ApiError("Validation failed", 422, {"kind": "Use holiday, working, exam or event"})


register_crud(bp, "holidays", Holiday, {"date": "date", "name": "str", "kind": "str"}, required=("date", "name"),
              hook=_holiday_hook, order_by=Holiday.date, label="calendar_event")


# ---------- timetable ----------
def _overlap(a_start, a_end, b_start, b_end):
    return a_start < b_end and b_start < a_end


def _tt_hook(data, obj):
    def val(k): return data.get(k, getattr(obj, k) if obj else None)
    start, end, day = val("start_time"), val("end_time"), val("weekday")
    if day is None or not 0 <= day <= 6:
        raise ApiError("Validation failed", 422, {"weekday": "0 (Monday) to 6 (Sunday)"})
    if start >= end:
        raise ApiError("Validation failed", 422, {"end_time": "Must be after start time"})
    if not FacultyAssignment.query.filter_by(faculty_id=val("faculty_id"), class_id=val("class_id"), subject_id=val("subject_id")).first():
        raise ApiError("Faculty is not assigned to this class and subject. Create the assignment first.", 422)
    for other in Timetable.query.filter_by(weekday=day).all():
        if obj and other.id == obj.id:
            continue
        if not _overlap(start, end, other.start_time, other.end_time):
            continue
        if other.class_id == val("class_id"):
            raise ApiError("Conflict: this class already has a lesson in that time slot", 409)
        if other.faculty_id == val("faculty_id"):
            raise ApiError("Conflict: this faculty member already teaches in that time slot", 409)
    cid = val("class_id")
    for s in Student.query.filter_by(class_id=cid).all():
        notify(s.user_id, "Timetable updated", "Your class timetable was changed. Please check the latest schedule.", "timetable")
    if val("faculty_id"):
        f = db.session.get(Faculty, val("faculty_id"))
        if f: notify(f.user_id, "Timetable updated", "Your teaching timetable was changed.", "timetable")


def _tt_scope(q, user):
    if user.role == "faculty":
        return q.filter(Timetable.faculty_id == user.faculty.id)
    if user.role == "student":
        return q.filter(Timetable.class_id == (user.student.class_id or -1))
    return q


register_crud(bp, "timetables", Timetable,
              {"class_id": "int", "subject_id": "int", "faculty_id": "int", "weekday": "int", "start_time": "time",
               "end_time": "time", "room": "str"},
              required=("class_id", "subject_id", "faculty_id", "weekday", "start_time", "end_time"),
              hook=_tt_hook, serializer=serialize_timetable, scope=_tt_scope, filters=("class_id", "faculty_id"),
              order_by=(Timetable.weekday, Timetable.start_time), label="timetable")
