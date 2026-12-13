from datetime import date

import numpy as np
import pytest

from app import create_app
from app.extensions import db
from app.models import (AcademicYear, Admin, ClassRoom, Department, Enrollment, Faculty, FacultyAssignment, Student,
                        Subject, User)
from config import Config

PW = "Passw0rd!x"


@pytest.fixture
def app(tmp_path):
    class Cfg(Config):
        TESTING = True
        RATE_LIMIT_ENABLED = False
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{(tmp_path / 'test.db').as_posix()}"
        BACKUP_DIR = str(tmp_path / "backups")
        SMTP_HOST = ""
    return create_app(Cfg)


@pytest.fixture
def client(app):
    return app.test_client()


def _user(email, name, role):
    u = User(email=email, full_name=name, role=role, phone="9000000000", is_active=True, email_verified=True)
    u.set_password(PW)
    db.session.add(u)
    db.session.flush()
    return u


@pytest.fixture
def world(app):
    """Small teaching world: 1 dept, 1 class, 1 subject, admin, 2 faculty (f1 assigned), 3 students."""
    with app.app_context():
        dept = Department(name="Computer Science", code="CSE")
        year = AcademicYear(name="2026-27", start_date=date(2026, 6, 1), end_date=date(2027, 5, 31), is_current=True)
        db.session.add_all([dept, year]); db.session.flush()
        cls = ClassRoom(name="CSE-A", department_id=dept.id, academic_year_id=year.id)
        sub = Subject(code="CS101", name="Data Structures", department_id=dept.id)
        db.session.add_all([cls, sub]); db.session.flush()
        a = _user("admin@test.local", "Admin", "admin"); db.session.add(Admin(user_id=a.id))
        facs = []
        for i in (1, 2):
            u = _user(f"fac{i}@test.local", f"Faculty {i}", "faculty")
            f = Faculty(user_id=u.id, employee_id=f"E{i}", department_id=dept.id); db.session.add(f); facs.append(f)
        db.session.flush()
        db.session.add(FacultyAssignment(faculty_id=facs[0].id, class_id=cls.id, subject_id=sub.id))
        studs = []
        for i in (1, 2, 3):
            u = _user(f"stu{i}@test.local", f"Student {i}", "student")
            s = Student(user_id=u.id, roll_number=f"R{i}", department_id=dept.id, academic_year_id=year.id, class_id=cls.id)
            db.session.add(s); db.session.flush()
            db.session.add(Enrollment(student_id=s.id, class_id=cls.id, academic_year_id=year.id)); studs.append(s)
        db.session.commit()
        return {"dept": dept.id, "year": year.id, "cls": cls.id, "sub": sub.id, "fac1": facs[0].id, "fac2": facs[1].id,
                "students": [s.id for s in studs]}


def login(client, email, password=PW):
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.get_json()
    return {"Authorization": "Bearer " + r.get_json()["data"]["access_token"]}


@pytest.fixture
def admin_h(client, world): return login(client, "admin@test.local")
@pytest.fixture
def fac1_h(client, world): return login(client, "fac1@test.local")
@pytest.fixture
def fac2_h(client, world): return login(client, "fac2@test.local")
@pytest.fixture
def stu1_h(client, world): return login(client, "stu1@test.local")
@pytest.fixture
def stu2_h(client, world): return login(client, "stu2@test.local")


@pytest.fixture
def fake_face(monkeypatch):
    """Replaces ONLY the image->embedding step with deterministic data so the workflow can be tested
    without models or a camera. A frame is the string '<person>|<yaw>' (person<0 = no face).
    This does NOT test real recognition accuracy - see documentation/TESTING.md for manual camera tests."""
    from app.services import face_service as fs

    def analyze(frame):
        who, yaw = frame.split("|")
        who, yaw = int(who), float(yaw)
        if who < 0:
            return fs.FrameResult(False, "no_face")
        v = np.random.RandomState(who).randn(128).astype(np.float32)
        v /= np.linalg.norm(v)
        return fs.FrameResult(True, "", yaw, v, np.full((24, 24), yaw * 50, np.float32), 0.99)
    monkeypatch.setattr(fs.engine, "analyze", analyze)


def turn_frames(person):
    return [f"{person}|{y}" for y in (0.0, -0.3, -0.15, 0.0, 0.15, 0.3, 0.0)]


def enroll(client, headers, person):
    client.post("/api/face/consent", json={"granted": True}, headers=headers)
    return client.post("/api/face/enroll", json={"frames": [f"{person}|0.0"] * 6}, headers=headers)


def start_session(client, headers, world):
    r = client.post("/api/sessions", json={"class_id": world["cls"], "subject_id": world["sub"]}, headers=headers)
    assert r.status_code == 201, r.get_json()
    return r.get_json()["data"]["id"]
