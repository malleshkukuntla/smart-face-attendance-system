import secrets
from datetime import timedelta

from flask import Blueprint, current_app, g
from werkzeug.security import generate_password_hash
from flask_jwt_extended import create_access_token, get_jwt, jwt_required
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import (AcademicYear, ClassRoom, Department, EmailVerificationToken, Enrollment, PasswordResetToken,
                      RevokedToken, Student, User, FacultyRequest, utcnow)
from ..services.email_service import email_enabled, send_email
from ..utils.crypto import hash_token
from ..utils.helpers import (EMAIL_RE, PHONE_RE, ApiError, audit, body, fail, notify, ok, rate_limit, require,
                             roles_required, to_int, validate_password)
from ..utils.serializers import serialize_user

bp = Blueprint("auth", __name__, url_prefix="/api")


@bp.get("/public/options")
def options():
    return ok({"departments": [d.to_dict() for d in Department.query.order_by(Department.name)],
               "academic_years": [y.to_dict() for y in AcademicYear.query.order_by(AcademicYear.start_date.desc())],
               "classes": [{"id": c.id, "name": c.name, "department_id": c.department_id, "academic_year_id": c.academic_year_id}
                           for c in ClassRoom.query.order_by(ClassRoom.name)]})


def _issue_email_token(user):
    raw = secrets.token_urlsafe(32)
    db.session.add(EmailVerificationToken(user_id=user.id, token_hash=hash_token(raw), expires_at=utcnow() + timedelta(hours=24)))
    return raw


@bp.post("/auth/register")
@rate_limit(10)
def register():
    d = body()
    require(d, "full_name", "roll_number", "email", "password", "confirm_password", "department_id", "academic_year_id", "phone")
    errors = {}
    email = str(d["email"]).strip().lower()
    if not EMAIL_RE.match(email): errors["email"] = "Invalid email format"
    pw_err = validate_password(d["password"])
    if pw_err: errors["password"] = pw_err
    if d["password"] != d["confirm_password"]: errors["confirm_password"] = "Passwords do not match"
    phone = str(d["phone"]).strip().replace(" ", "")
    if not PHONE_RE.match(phone): errors["phone"] = "Enter 10-15 digits (optional leading +)"
    name = str(d["full_name"]).strip()
    if len(name) < 3: errors["full_name"] = "Enter your full name"
    roll = str(d["roll_number"]).strip().upper()
    if not roll: errors["roll_number"] = "Required"
    dept = db.session.get(Department, to_int(d["department_id"], "department_id"))
    year = db.session.get(AcademicYear, to_int(d["academic_year_id"], "academic_year_id"))
    if not dept: errors["department_id"] = "Unknown department"
    if not year: errors["academic_year_id"] = "Unknown academic year"
    cls = None
    if d.get("class_id"):
        cls = db.session.get(ClassRoom, to_int(d["class_id"], "class_id"))
        if not cls or (dept and cls.department_id != dept.id) or (year and cls.academic_year_id != year.id):
            errors["class_id"] = "Class does not match the selected department and year"
    if User.query.filter_by(email=email).first(): errors["email"] = "This email is already registered"
    if Student.query.filter_by(roll_number=roll).first(): errors["roll_number"] = "This roll number is already registered"
    if errors:
        raise ApiError("Validation failed", 422, errors)
    user = User(email=email, full_name=name, phone=phone, role="student", is_active=True)
    user.set_password(d["password"])
    db.session.add(user)
    try:
        db.session.flush()
        st = Student(user_id=user.id, roll_number=roll, department_id=dept.id, academic_year_id=year.id,
                     class_id=cls.id if cls else None)
        db.session.add(st)
        db.session.flush()
        if cls:
            db.session.add(Enrollment(student_id=st.id, class_id=cls.id, academic_year_id=year.id))
        audit("student.register", "student", st.id, actor=user)
        notify(user.id, "Welcome", "Your account was created. Please enrol your face from the Face Enrollment page.", "info")
        token = _issue_email_token(user) if email_enabled() else None
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ApiError("Email or roll number already registered", 409)
    verified_msg = ""
    if token:
        sent = send_email(email, "Verify your email", f"Open this link to verify: {current_app.config['FRONTEND_URL']}/verify-email?token={token}")
        verified_msg = " A verification email was sent." if sent else " Verification email could not be sent."
    return ok({"email": email}, "Registration successful. Please log in." + verified_msg, 201)


@bp.get("/auth/verify-email/<token>")
def verify_email(token):
    t = EmailVerificationToken.query.filter_by(token_hash=hash_token(token)).first()
    if not t or t.used_at or t.expires_at < utcnow():
        raise ApiError("Invalid or expired verification link", 400)
    t.used_at = utcnow()
    db.session.get(User, t.user_id).email_verified = True
    audit("auth.email_verified", "user", t.user_id, actor=db.session.get(User, t.user_id))
    db.session.commit()
    return ok(message="Email verified")


@bp.post("/auth/login")
@rate_limit(10)
def login():
    d = body()
    require(d, "email", "password")
    email = str(d["email"]).strip().lower()
    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(str(d["password"])):
        audit("auth.login_failed", "user", user.id if user else None, {"email": email}, actor=user)
        db.session.commit()
        return fail("Invalid email or password", 401)
    if not user.is_active:
        return fail("Your account is deactivated. Contact the administrator.", 403)
    if current_app.config["REQUIRE_EMAIL_VERIFICATION"] and user.role == "student" and not user.email_verified:
        return fail("Please verify your email before logging in.", 403)
    user.last_login_at = utcnow()
    audit("auth.login", "user", user.id, actor=user)
    db.session.commit()
    token = create_access_token(identity=str(user.id), additional_claims={"role": user.role})
    return ok({"access_token": token, "user": serialize_user(user)}, "Login successful")


@bp.post("/auth/logout")
@jwt_required()
def logout():
    db.session.add(RevokedToken(jti=get_jwt()["jti"]))
    from flask_jwt_extended import get_jwt_identity
    audit("auth.logout", "user", get_jwt_identity(), actor=db.session.get(User, int(get_jwt_identity())))
    db.session.commit()
    return ok(message="Logged out")


@bp.get("/auth/me")
@roles_required()
def me():
    return ok(serialize_user(g.user))


@bp.post("/auth/change-password")
@roles_required()
@rate_limit(10)
def change_password():
    d = body()
    require(d, "current_password", "new_password")
    if not g.user.check_password(str(d["current_password"])):
        raise ApiError("Current password is incorrect", 422, {"current_password": "Incorrect"})
    err = validate_password(d["new_password"])
    if err: raise ApiError("Validation failed", 422, {"new_password": err})
    g.user.set_password(d["new_password"])
    audit("auth.password_change", "user", g.user.id)
    db.session.commit()
    return ok(message="Password changed")


GENERIC_RESET = "If that email is registered, password reset instructions have been prepared."


@bp.post("/auth/forgot-password")
@rate_limit(5)
def forgot_password():
    d = body()
    require(d, "email")
    user = User.query.filter_by(email=str(d["email"]).strip().lower()).first()
    if user and user.is_active:
        PasswordResetToken.query.filter_by(user_id=user.id, used_at=None).delete()
        raw = secrets.token_urlsafe(32)
        db.session.add(PasswordResetToken(user_id=user.id, token_hash=hash_token(raw), expires_at=utcnow() + timedelta(minutes=30)))
        audit("auth.password_reset_requested", "user", user.id, actor=user)
        db.session.commit()
        if email_enabled():
            send_email(user.email, "Password reset", f"Reset link (valid 30 minutes): {current_app.config['FRONTEND_URL']}/reset-password?token={raw}")
    return ok(message=GENERIC_RESET + (" " if email_enabled() else " Email is not configured on this server, so ask an administrator for a reset link."))


@bp.post("/auth/reset-password")
@rate_limit(10)
def reset_password():
    d = body()
    require(d, "token", "new_password")
    err = validate_password(d["new_password"])
    if err: raise ApiError("Validation failed", 422, {"new_password": err})
    t = PasswordResetToken.query.filter_by(token_hash=hash_token(str(d["token"]))).first()
    if not t or t.used_at or t.expires_at < utcnow():
        raise ApiError("Invalid or expired reset link", 400)
    user = db.session.get(User, t.user_id)
    user.set_password(d["new_password"])
    t.used_at = utcnow()
    audit("auth.password_reset", "user", user.id, actor=user)
    db.session.commit()
    return ok(message="Password updated. You can log in now.")


@bp.post("/auth/faculty-request")
@rate_limit(5)
def faculty_request():
    """Public faculty sign-up REQUEST. Creates no account; an admin must approve it."""
    d = body()
    require(d, "full_name", "email", "password", "confirm_password", "employee_id", "department_id", "phone")
    errors = {}
    email = str(d["email"]).strip().lower()
    emp = str(d["employee_id"]).strip().upper()
    if not EMAIL_RE.match(email): errors["email"] = "Invalid email format"
    pe = validate_password(d["password"])
    if pe: errors["password"] = pe
    if d["password"] != d["confirm_password"]: errors["confirm_password"] = "Passwords do not match"
    phone = str(d["phone"]).strip().replace(" ", "")
    if not PHONE_RE.match(phone): errors["phone"] = "Enter 10-15 digits (optional leading +)"
    if len(str(d["full_name"]).strip()) < 3: errors["full_name"] = "Enter your full name"
    dept = db.session.get(Department, to_int(d["department_id"], "department_id"))
    if not dept: errors["department_id"] = "Unknown department"
    from ..models import Faculty
    if User.query.filter_by(email=email).first() or FacultyRequest.query.filter_by(email=email, status="pending").first():
        errors["email"] = "This email is already registered or has a pending request"
    if Faculty.query.filter_by(employee_id=emp).first() or FacultyRequest.query.filter_by(employee_id=emp, status="pending").first():
        errors["employee_id"] = "This employee ID is already registered or has a pending request"
    if errors:
        raise ApiError("Validation failed", 422, errors)
    r = FacultyRequest(full_name=str(d["full_name"]).strip(), email=email, phone=phone, employee_id=emp,
                       department_id=dept.id, password_hash=generate_password_hash(d["password"]))
    db.session.add(r)
    db.session.flush()
    audit("faculty.request", "faculty_request", r.id, {"email": email}, actor=None)
    for a in User.query.filter_by(role="admin", is_active=True).all():
        notify(a.id, "Faculty registration request", f"{r.full_name} ({emp}) is waiting for approval.", "faculty_request")
    db.session.commit()
    return ok(message="Request submitted. You can log in after an administrator approves it.", status=201)
