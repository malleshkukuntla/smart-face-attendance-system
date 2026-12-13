import secrets
from datetime import timedelta

from flask import Blueprint, g, request
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import (ClassRoom, Department, Enrollment, Faculty, FacultyRequest, FacultyAssignment, PasswordResetToken, Student, User,
                      AcademicYear, utcnow)
from ..utils.crypto import hash_token
from ..utils.helpers import (EMAIL_RE, PHONE_RE, ApiError, audit, body, get_or_404, ok, paginate, require, roles_required,
                             sort_clause, to_int, validate_password)
from ..utils.serializers import serialize_faculty, serialize_student, serialize_user

bp = Blueprint("users", __name__, url_prefix="/api")


@bp.get("/admin/users")
@roles_required("admin")
def list_users():
    q = User.query
    if request.args.get("role"): q = q.filter(User.role == request.args["role"])
    if request.args.get("q"):
        like = f"%{request.args['q'].strip()}%"
        q = q.filter(db.or_(User.full_name.ilike(like), User.email.ilike(like)))
    q = q.order_by(sort_clause({"created_at": User.created_at, "name": User.full_name, "email": User.email}, "created_at"))
    return ok(paginate(q, serialize_user))


@bp.get("/admin/students")
@roles_required("admin")
def list_students():
    q = Student.query.join(User, User.id == Student.user_id)
    for f in ("department_id", "class_id", "academic_year_id"):
        if request.args.get(f): q = q.filter(getattr(Student, f) == to_int(request.args[f], f))
    if request.args.get("q"):
        like = f"%{request.args['q'].strip()}%"
        q = q.filter(db.or_(User.full_name.ilike(like), Student.roll_number.ilike(like), User.email.ilike(like)))
    q = q.order_by(sort_clause({"roll": Student.roll_number, "name": User.full_name, "registered": Student.registered_at}, "roll"))
    return ok(paginate(q, serialize_student))


@bp.put("/admin/students/<int:sid>")
@roles_required("admin")
def update_student(sid):
    s = get_or_404(Student, sid, "Student")
    d = body()
    if d.get("full_name"): s.user.full_name = str(d["full_name"]).strip()
    if d.get("phone"):
        if not PHONE_RE.match(str(d["phone"])): raise ApiError("Validation failed", 422, {"phone": "Invalid phone"})
        s.user.phone = d["phone"]
    if d.get("roll_number"): s.roll_number = str(d["roll_number"]).strip().upper()
    if d.get("department_id"): s.department_id = get_or_404(Department, to_int(d["department_id"]), "Department").id
    if d.get("academic_year_id"): s.academic_year_id = get_or_404(AcademicYear, to_int(d["academic_year_id"]), "Academic year").id
    if "class_id" in d:
        if d["class_id"] in (None, ""):
            s.class_id = None
        else:
            c = get_or_404(ClassRoom, to_int(d["class_id"]), "Class")
            s.class_id = c.id
            if not Enrollment.query.filter_by(student_id=s.id, class_id=c.id, academic_year_id=c.academic_year_id).first():
                db.session.add(Enrollment(student_id=s.id, class_id=c.id, academic_year_id=c.academic_year_id))
    try:
        audit("student.update", "student", s.id, {k: v for k, v in d.items() if k != "password"})
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ApiError("Roll number already in use", 409)
    return ok(serialize_student(s), "Student updated")


@bp.get("/admin/faculty")
@roles_required("admin")
def list_faculty():
    q = Faculty.query.join(User, User.id == Faculty.user_id)
    if request.args.get("department_id"): q = q.filter(Faculty.department_id == to_int(request.args["department_id"]))
    if request.args.get("q"):
        like = f"%{request.args['q'].strip()}%"
        q = q.filter(db.or_(User.full_name.ilike(like), Faculty.employee_id.ilike(like), User.email.ilike(like)))
    q = q.order_by(User.full_name)
    if request.args.get("all") == "1":
        return ok([serialize_faculty(f) for f in q.all()])
    return ok(paginate(q, serialize_faculty))


@bp.post("/admin/faculty")
@roles_required("admin")
def create_faculty():
    d = body()
    require(d, "full_name", "email", "password", "employee_id", "department_id")
    errors = {}
    email = str(d["email"]).strip().lower()
    if not EMAIL_RE.match(email): errors["email"] = "Invalid email"
    pe = validate_password(d["password"])
    if pe: errors["password"] = pe
    if User.query.filter_by(email=email).first(): errors["email"] = "Email already registered"
    emp = str(d["employee_id"]).strip().upper()
    if Faculty.query.filter_by(employee_id=emp).first(): errors["employee_id"] = "Employee ID already exists"
    if d.get("phone") and not PHONE_RE.match(str(d["phone"])): errors["phone"] = "Invalid phone"
    dept = db.session.get(Department, to_int(d["department_id"], "department_id"))
    if not dept: errors["department_id"] = "Unknown department"
    if errors: raise ApiError("Validation failed", 422, errors)
    u = User(email=email, full_name=str(d["full_name"]).strip(), phone=d.get("phone"), role="faculty", is_active=True, email_verified=True)
    u.set_password(d["password"])
    db.session.add(u)
    db.session.flush()
    f = Faculty(user_id=u.id, employee_id=emp, department_id=dept.id)
    db.session.add(f)
    db.session.flush()
    audit("faculty.create", "faculty", f.id, {"email": email})
    db.session.commit()
    return ok(serialize_faculty(f), "Faculty account created", 201)


@bp.put("/admin/faculty/<int:fid>")
@roles_required("admin")
def update_faculty(fid):
    f = get_or_404(Faculty, fid, "Faculty")
    d = body()
    if d.get("full_name"): f.user.full_name = str(d["full_name"]).strip()
    if d.get("phone"):
        if not PHONE_RE.match(str(d["phone"])): raise ApiError("Validation failed", 422, {"phone": "Invalid phone"})
        f.user.phone = d["phone"]
    if d.get("department_id"): f.department_id = get_or_404(Department, to_int(d["department_id"]), "Department").id
    audit("faculty.update", "faculty", f.id)
    db.session.commit()
    return ok(serialize_faculty(f), "Faculty updated")


@bp.post("/admin/users/<int:uid>/active")
@roles_required("admin")
def set_active(uid):
    u = get_or_404(User, uid, "User")
    d = body()
    require(d, "is_active")
    if u.id == g.user.id and not d["is_active"]:
        raise ApiError("You cannot deactivate your own account", 409)
    u.is_active = bool(d["is_active"])
    audit("user.activate" if u.is_active else "user.deactivate", "user", u.id)
    db.session.commit()
    return ok(serialize_user(u), "Account activated" if u.is_active else "Account deactivated")


@bp.post("/admin/users/<int:uid>/reset-link")
@roles_required("admin")
def reset_link(uid):
    """Creates a one-time reset token the admin hands to the user (useful when email is not configured)."""
    u = get_or_404(User, uid, "User")
    PasswordResetToken.query.filter_by(user_id=u.id, used_at=None).delete()
    raw = secrets.token_urlsafe(32)
    db.session.add(PasswordResetToken(user_id=u.id, token_hash=hash_token(raw), expires_at=utcnow() + timedelta(minutes=30)))
    audit("user.reset_link_issued", "user", u.id)
    db.session.commit()
    return ok({"token": raw, "expires_in_minutes": 30, "path": f"/reset-password?token={raw}"}, "One-time reset token created")


@bp.get("/classes/<int:cid>/students")
@roles_required("admin", "faculty")
def class_students(cid):
    if g.user.role == "faculty" and not FacultyAssignment.query.filter_by(faculty_id=g.user.faculty.id, class_id=cid).first():
        raise ApiError("You are not assigned to this class", 403)
    get_or_404(ClassRoom, cid, "Class")
    studs = Student.query.join(User, User.id == Student.user_id).filter(Student.class_id == cid).order_by(Student.roll_number).all()
    return ok([serialize_student(s) for s in studs])


def _ser_req(r):
    d = r.to_dict()
    d["department"] = r.department.name if r.department else None
    return d


@bp.get("/admin/faculty-requests")
@roles_required("admin")
def list_faculty_requests():
    q = FacultyRequest.query
    if request.args.get("status"): q = q.filter(FacultyRequest.status == request.args["status"])
    return ok(paginate(q.order_by(FacultyRequest.id.desc()), _ser_req))


@bp.post("/admin/faculty-requests/<int:rid>/review")
@roles_required("admin")
def review_faculty_request(rid):
    r = get_or_404(FacultyRequest, rid, "Request")
    d = body()
    require(d, "status")
    if d["status"] not in ("approved", "rejected"): raise ApiError("Validation failed", 422, {"status": "approved or rejected"})
    if r.status != "pending": raise ApiError("This request was already reviewed", 409)
    if d["status"] == "approved":
        if User.query.filter_by(email=r.email).first() or Faculty.query.filter_by(employee_id=r.employee_id).first():
            raise ApiError("Email or employee ID is now in use by another account", 409)
        u = User(email=r.email, full_name=r.full_name, phone=r.phone, role="faculty", is_active=True,
                 email_verified=True, password_hash=r.password_hash)
        db.session.add(u)
        db.session.flush()
        f = Faculty(user_id=u.id, employee_id=r.employee_id, department_id=r.department_id)
        db.session.add(f)
        db.session.flush()
        audit("faculty.request_approved", "faculty", f.id, {"request": r.id})
    else:
        audit("faculty.request_rejected", "faculty_request", r.id)
    r.status, r.reviewed_by, r.reviewed_at, r.remarks = d["status"], g.user.id, utcnow(), (d.get("remarks") or "")[:255]
    db.session.commit()
    return ok(_ser_req(r), f"Request {r.status}")
