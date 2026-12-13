from datetime import date, timedelta

from app.extensions import db
from app.models import Attendance, AttendanceSession, Holiday

from .conftest import enroll, login, start_session, turn_frames


def test_session_requires_assignment(client, world, fac2_h):
    r = client.post("/api/sessions", json={"class_id": world["cls"], "subject_id": world["sub"]}, headers=fac2_h)
    assert r.status_code == 403


def test_session_blocked_on_holiday(client, world, fac1_h, app):
    with app.app_context():
        db.session.add(Holiday(date=date.today(), name="Test holiday", kind="holiday")); db.session.commit()
    r = client.post("/api/sessions", json={"class_id": world["cls"], "subject_id": world["sub"]}, headers=fac1_h)
    assert r.status_code == 409


def test_only_one_active_session_per_class_subject(client, world, fac1_h):
    start_session(client, fac1_h, world)
    r = client.post("/api/sessions", json={"class_id": world["cls"], "subject_id": world["sub"]}, headers=fac1_h)
    assert r.status_code == 409


def test_manual_attendance_and_duplicates(client, world, fac1_h, app):
    sid = start_session(client, fac1_h, world)
    s1 = world["students"][0]
    payload = {"records": [{"student_id": s1, "status": "present"}]}
    r = client.post(f"/api/sessions/{sid}/manual", json=payload, headers=fac1_h)
    assert r.get_json()["data"] == {"created": 1, "updated": 0, "skipped": 0}
    r = client.post(f"/api/sessions/{sid}/manual", json=payload, headers=fac1_h)       # repeat = idempotent
    assert r.get_json()["data"] == {"created": 0, "updated": 0, "skipped": 1}
    with app.app_context():
        assert Attendance.query.filter_by(session_id=sid, student_id=s1).count() == 1


def test_db_unique_constraint_blocks_duplicates(world, app):
    from sqlalchemy.exc import IntegrityError
    import pytest
    with app.app_context():
        s = AttendanceSession(class_id=world["cls"], subject_id=world["sub"], faculty_id=world["fac1"], session_date=date.today())
        db.session.add(s); db.session.flush()
        db.session.add(Attendance(session_id=s.id, student_id=world["students"][0], status="present", method="manual"))
        db.session.flush()
        db.session.add(Attendance(session_id=s.id, student_id=world["students"][0], status="present", method="manual"))
        with pytest.raises(IntegrityError):
            db.session.flush()


def test_correction_requires_reason(client, world, fac1_h):
    sid = start_session(client, fac1_h, world)
    s1 = world["students"][0]
    client.post(f"/api/sessions/{sid}/manual", json={"records": [{"student_id": s1, "status": "present"}]}, headers=fac1_h)
    r = client.post(f"/api/sessions/{sid}/manual", json={"records": [{"student_id": s1, "status": "absent"}]}, headers=fac1_h)
    assert r.status_code == 422
    r = client.post(f"/api/sessions/{sid}/manual", json={"records": [{"student_id": s1, "status": "absent"}], "reason": "Left early"}, headers=fac1_h)
    assert r.get_json()["data"]["updated"] == 1
    rec = client.get("/api/attendance?student_id=%d" % s1, headers=fac1_h).get_json()["data"]["items"][0]
    assert rec["status"] == "absent" and rec["correction_reason"] == "Left early"
    assert client.put(f"/api/attendance/{rec['id']}", json={"status": "present"}, headers=fac1_h).status_code == 422


def test_other_faculty_cannot_modify_session(client, world, fac1_h, fac2_h):
    sid = start_session(client, fac1_h, world)
    r = client.post(f"/api/sessions/{sid}/manual", json={"records": [{"student_id": world["students"][0], "status": "present"}]}, headers=fac2_h)
    assert r.status_code == 403


def test_manual_rejects_student_from_other_class(client, world, fac1_h):
    sid = start_session(client, fac1_h, world)
    r = client.post(f"/api/sessions/{sid}/manual", json={"records": [{"student_id": 9999, "status": "present"}]}, headers=fac1_h)
    assert r.status_code == 422


def test_student_sees_only_own_attendance(client, world, fac1_h, stu1_h, stu2_h):
    sid = start_session(client, fac1_h, world)
    a, b = world["students"][:2]
    client.post(f"/api/sessions/{sid}/manual", json={"records": [{"student_id": a, "status": "present"}, {"student_id": b, "status": "present"}]}, headers=fac1_h)
    mine = client.get("/api/attendance", headers=stu1_h).get_json()["data"]["items"]
    assert len(mine) == 1 and mine[0]["student_id"] == a
    assert len(client.get(f"/api/attendance?student_id={b}", headers=stu1_h).get_json()["data"]["items"]) == 1  # filter ignored for students


def test_live_endpoint_counts(client, world, fac1_h):
    sid = start_session(client, fac1_h, world)
    client.post(f"/api/sessions/{sid}/manual", json={"records": [{"student_id": world["students"][0], "status": "present"}]}, headers=fac1_h)
    d = client.get(f"/api/sessions/{sid}/live", headers=fac1_h).get_json()["data"]
    assert (d["total"], d["present_count"], d["absent_count"]) == (3, 1, 2)


# ---------------- face workflow (fake image analysis) ----------------
def test_enrollment_requires_consent(client, world, stu1_h, fake_face):
    r = client.post("/api/face/enroll", json={"frames": ["1|0.0"] * 6}, headers=stu1_h)
    assert r.status_code == 403


def test_enroll_and_verify_marks_attendance_once(client, world, fac1_h, stu1_h, fake_face):
    assert enroll(client, stu1_h, 1).status_code == 201
    sid = start_session(client, fac1_h, world)
    r = client.post(f"/api/sessions/{sid}/verify", json={"frames": turn_frames(1)}, headers=fac1_h)
    assert r.get_json()["data"]["status"] == "marked"
    assert r.get_json()["data"]["student"]["roll_number"] == "R1"
    r = client.post(f"/api/sessions/{sid}/verify", json={"frames": turn_frames(1)}, headers=fac1_h)
    assert r.get_json()["data"]["status"] == "already_marked"
    items = client.get(f"/api/attendance?session_id={sid}", headers=fac1_h).get_json()["data"]["items"]
    assert len(items) == 1


def test_static_photo_fails_liveness(client, world, fac1_h, stu1_h, fake_face):
    enroll(client, stu1_h, 1)
    sid = start_session(client, fac1_h, world)
    r = client.post(f"/api/sessions/{sid}/verify", json={"frames": ["1|0.0"] * 7}, headers=fac1_h)
    assert r.get_json()["data"]["status"] == "liveness_failed"
    assert client.get(f"/api/attendance?session_id={sid}", headers=fac1_h).get_json()["data"]["total"] == 0


def test_unknown_face_creates_alert_not_attendance(client, world, fac1_h, stu1_h, fake_face):
    enroll(client, stu1_h, 1)
    sid = start_session(client, fac1_h, world)
    r = client.post(f"/api/sessions/{sid}/verify", json={"frames": turn_frames(99)}, headers=fac1_h)
    assert r.get_json()["data"]["status"] == "unknown"
    assert client.get("/api/alerts", headers=fac1_h).get_json()["data"]["total"] == 1
    assert client.get(f"/api/attendance?session_id={sid}", headers=fac1_h).get_json()["data"]["total"] == 0


def test_no_face_frames_are_low_quality(client, world, fac1_h, stu1_h, fake_face):
    enroll(client, stu1_h, 1)
    sid = start_session(client, fac1_h, world)
    r = client.post(f"/api/sessions/{sid}/verify", json={"frames": ["-1|0"] * 6}, headers=fac1_h)
    assert r.status_code == 422


def test_duplicate_face_enrollment_blocked(client, world, stu1_h, stu2_h, fake_face):
    assert enroll(client, stu1_h, 5).status_code == 201
    assert enroll(client, stu2_h, 5).status_code == 409        # same face for a different student


def test_reenroll_and_delete_and_withdraw(client, world, stu1_h, fake_face):
    enroll(client, stu1_h, 1)
    assert client.post("/api/face/enroll", json={"frames": ["1|0.0"] * 6}, headers=stu1_h).status_code == 409
    assert client.post("/api/face/enroll", json={"frames": ["1|0.0"] * 6, "replace": True}, headers=stu1_h).status_code == 201
    assert client.get("/api/face/status", headers=stu1_h).get_json()["data"]["enrolled"] is True
    client.post("/api/face/consent", json={"granted": False}, headers=stu1_h)     # withdrawal deletes data
    assert client.get("/api/face/status", headers=stu1_h).get_json()["data"]["enrolled"] is False


def test_embeddings_not_exposed_by_any_api(client, world, stu1_h, admin_h, fake_face):
    enroll(client, stu1_h, 1)
    for url in ("/api/face/status", "/api/admin/students", "/api/auth/me"):
        h = stu1_h if url != "/api/admin/students" else admin_h
        assert b"embedding" not in client.get(url, headers=h).data


# ---------------- percentages, leave policy, reports ----------------
def _make_sessions(app, world, statuses):
    """statuses: list of 'present'/'absent' for student 0 over consecutive past days."""
    with app.app_context():
        for i, st in enumerate(statuses):
            s = AttendanceSession(class_id=world["cls"], subject_id=world["sub"], faculty_id=world["fac1"],
                                  session_date=date.today() - timedelta(days=i + 1), status="closed")
            db.session.add(s); db.session.flush()
            db.session.add(Attendance(session_id=s.id, student_id=world["students"][0], status=st, method="manual"))
        db.session.commit()


def test_low_attendance_notification_on_session_close(client, world, fac1_h, stu1_h, app):
    _make_sessions(app, world, ["present", "absent"])

    sid = start_session(client, fac1_h, world)

    r = client.post(f"/api/sessions/{sid}/stop", headers=fac1_h)
    assert r.status_code == 200, r.get_json()

    notes = client.get("/api/notifications", headers=stu1_h).get_json()["data"]["items"]

    assert any(
        n["title"] == "Low attendance" and n["kind"] == "low_attendance"
        for n in notes
    )
def test_percentage_and_low_attendance(client, world, stu1_h, admin_h, app):
    _make_sessions(app, world, ["present", "present", "absent", "absent"])
    d = client.get("/api/analytics/student", headers=stu1_h).get_json()["data"]
    assert d["total_classes"] == 4 and d["attended"] == 2 and d["percentage"] == 50.0 and d["low_attendance"] is True
    adm = client.get("/api/analytics/admin", headers=admin_h).get_json()["data"]
    assert adm["low_attendance_count"] >= 1
    client.put("/api/settings", json={"min_attendance_percent": 40}, headers=admin_h)
    assert client.get("/api/analytics/student", headers=stu1_h).get_json()["data"]["low_attendance"] is False
  

def test_holiday_sessions_are_excluded_from_percentage(client, world, stu1_h, app):
    _make_sessions(app, world, ["present", "absent"])
    with app.app_context():
        db.session.add(Holiday(date=date.today() - timedelta(days=2), name="H", kind="holiday")); db.session.commit()
    assert client.get("/api/analytics/student", headers=stu1_h).get_json()["data"]["percentage"] == 100.0


def test_leave_workflow_and_policy(client, world, stu1_h, fac1_h, fac2_h, admin_h, app):
    _make_sessions(app, world, ["present", "absent"])        # yesterday present, 2 days ago absent
    d = (date.today() - timedelta(days=2)).isoformat()
    r = client.post("/api/leaves", json={"start_date": d, "end_date": d, "reason": "Medical appointment"}, headers=stu1_h)
    assert r.status_code == 201
    lid = r.get_json()["data"]["id"]
    assert client.post("/api/leaves", json={"start_date": d, "end_date": d, "reason": "Duplicate request"}, headers=stu1_h).status_code == 409
    assert client.put(f"/api/leaves/{lid}/review", json={"status": "approved"}, headers=fac2_h).status_code == 403   # not assigned
    assert client.put(f"/api/leaves/{lid}/review", json={"status": "approved", "remarks": "ok"}, headers=fac1_h).status_code == 200
    assert client.put(f"/api/leaves/{lid}/review", json={"status": "rejected"}, headers=fac1_h).status_code == 409
    assert client.get("/api/analytics/student", headers=stu1_h).get_json()["data"]["percentage"] == 100.0   # excused
    client.put("/api/settings", json={"leave_policy": "none"}, headers=admin_h)
    assert client.get("/api/analytics/student", headers=stu1_h).get_json()["data"]["percentage"] == 50.0
    notes = client.get("/api/notifications", headers=stu1_h).get_json()["data"]["items"]
    assert any("approved" in n["title"].lower() for n in notes)


def test_leave_validation(client, world, stu1_h):
    r = client.post("/api/leaves", json={"start_date": "2026-05-10", "end_date": "2026-05-01", "reason": "Trip home"}, headers=stu1_h)
    assert r.status_code == 422


def test_reports_csv_pdf_json(client, world, fac1_h, admin_h, app):
    _make_sessions(app, world, ["present", "absent"])
    r = client.get("/api/reports/class?class_id=%d&format=csv" % world["cls"], headers=admin_h)
    assert r.status_code == 200 and r.mimetype == "text/csv" and b"R1" in r.data
    r = client.get("/api/reports/class?class_id=%d&format=pdf" % world["cls"], headers=admin_h)
    assert r.data[:4] == b"%PDF"
    r = client.get("/api/reports/low-attendance", headers=admin_h)
    assert r.status_code == 200 and r.get_json()["data"]["columns"][0] == "Roll No"
    assert client.get("/api/reports/nonsense", headers=admin_h).status_code == 404
    assert client.get("/api/reports/class", headers=admin_h).status_code == 422


def test_students_cannot_generate_reports(client, world, stu1_h):
    assert client.get("/api/reports/daily", headers=stu1_h).status_code == 403


# ---------------- timetable ----------------
def test_timetable_conflicts(client, world, admin_h):
    base = {"class_id": world["cls"], "subject_id": world["sub"], "faculty_id": world["fac1"], "weekday": 0,
            "start_time": "09:00", "end_time": "10:00", "room": "101"}
    assert client.post("/api/timetables", json=base, headers=admin_h).status_code == 201
    clash = dict(base, start_time="09:30", end_time="10:30")
    assert client.post("/api/timetables", json=clash, headers=admin_h).status_code == 409
    assert client.post("/api/timetables", json=dict(base, start_time="10:00", end_time="11:00"), headers=admin_h).status_code == 201   # back-to-back ok
    assert client.post("/api/timetables", json=dict(base, start_time="12:00", end_time="11:00"), headers=admin_h).status_code == 422
    assert client.post("/api/timetables", json=dict(base, faculty_id=world["fac2"], weekday=1), headers=admin_h).status_code == 422  # not assigned


def test_student_sees_class_timetable_only(client, world, admin_h, stu1_h):
    client.post("/api/timetables", headers=admin_h, json={"class_id": world["cls"], "subject_id": world["sub"], "faculty_id": world["fac1"],
                                                          "weekday": 2, "start_time": "09:00", "end_time": "10:00"})
    items = client.get("/api/timetables", headers=stu1_h).get_json()["data"]
    assert len(items) == 1 and items[0]["subject_name"] == "Data Structures"
    assert client.post("/api/timetables", json={}, headers=stu1_h).status_code == 403
def test_student_cannot_modify_attendance(client, world, fac1_h, stu1_h):
    sid = start_session(client, fac1_h, world)
    student_id = world["students"][0]

    client.post(
        f"/api/sessions/{sid}/manual",
        json={"records": [{"student_id": student_id, "status": "present"}]},
        headers=fac1_h
    )

    records = client.get("/api/attendance", headers=stu1_h).get_json()["data"]["items"]
    attendance_id = records[0]["id"]

    assert client.put(
        f"/api/attendance/{attendance_id}",
        json={"status": "absent"},
        headers=stu1_h
    ).status_code == 403

   
