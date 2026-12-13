from app.extensions import db
from app.models import AuditLog

from .conftest import start_session


def test_backup_validate_and_restore(client, world, admin_h, fac1_h, app):
    r = client.post("/api/admin/backups", headers=admin_h)
    assert r.status_code == 201
    name = r.get_json()["data"]["filename"]
    assert client.post("/api/admin/backups/validate", json={"filename": name}, headers=admin_h).get_json()["data"]["valid"] is True
    client.post("/api/departments", json={"name": "Temp", "code": "TMP"}, headers=admin_h)       # change after backup
    assert any(d["code"] == "TMP" for d in client.get("/api/departments", headers=admin_h).get_json()["data"])
    r = client.post("/api/admin/backups/restore", json={"filename": name}, headers=admin_h)
    assert r.status_code == 200
    assert not any(d["code"] == "TMP" for d in client.get("/api/departments", headers=admin_h).get_json()["data"])


def test_backup_rejects_bad_names_and_corrupt_files(client, world, admin_h, app, tmp_path):
    assert client.post("/api/admin/backups/restore", json={"filename": "../../etc/passwd"}, headers=admin_h).status_code == 422
    bad = tmp_path / "backups"
    bad.mkdir(exist_ok=True)
    (bad / "attendance_backup_20200101_000000.db").write_bytes(b"not a database")
    r = client.post("/api/admin/backups/validate", json={"filename": "attendance_backup_20200101_000000.db"}, headers=admin_h)
    assert r.get_json()["data"]["valid"] is False
    assert client.post("/api/admin/backups/restore", json={"filename": "attendance_backup_20200101_000000.db"}, headers=admin_h).status_code == 422


def test_audit_log_written_and_append_only(client, world, admin_h, fac1_h, app):
    start_session(client, fac1_h, world)
    logs = client.get("/api/audit-logs?action=session.start", headers=admin_h).get_json()["data"]["items"]
    assert len(logs) == 1
    import pytest
    with app.app_context():
        row = AuditLog.query.first()
        row.action = "tampered"
        with pytest.raises(RuntimeError):
            db.session.flush()
        db.session.rollback()
        with pytest.raises(RuntimeError):
            db.session.delete(AuditLog.query.first()); db.session.flush()
        db.session.rollback()


def test_audit_log_has_no_passwords(client, world, admin_h):
    client.post("/api/auth/login", json={"email": "stu1@test.local", "password": "SecretWrong1!"})
    body = client.get("/api/audit-logs", headers=admin_h).data
    assert b"SecretWrong1!" not in body and b"password_hash" not in body


def test_settings_validation(client, world, admin_h, stu1_h):
    assert client.put("/api/settings", json={"min_attendance_percent": 150}, headers=admin_h).status_code == 422
    assert client.put("/api/settings", json={"bogus": 1}, headers=admin_h).status_code == 422
    assert client.put("/api/settings", json={"min_attendance_percent": 80}, headers=admin_h).status_code == 200
    assert client.put("/api/settings", json={"min_attendance_percent": 80}, headers=stu1_h).status_code == 403
    assert client.get("/api/settings/public", headers=stu1_h).get_json()["data"]["min_attendance_percent"] == 80.0


def test_notifications_and_announcements(client, world, admin_h, stu1_h):
    client.post("/api/notifications/announcement", json={"title": "Hello", "message": "Exams soon", "role": "student"}, headers=admin_h)
    d = client.get("/api/notifications", headers=stu1_h).get_json()["data"]
    assert d["unread_count"] >= 1
    client.post("/api/notifications/read-all", headers=stu1_h)
    assert client.get("/api/notifications", headers=stu1_h).get_json()["data"]["unread_count"] == 0


def test_calendar_events_validation(client, world, admin_h, stu1_h):
    assert client.post("/api/holidays", json={"date": "2026-12-25", "name": "Xmas", "kind": "holiday"}, headers=admin_h).status_code == 201
    assert client.post("/api/holidays", json={"date": "2026-12-25", "name": "Xmas", "kind": "holiday"}, headers=admin_h).status_code == 409
    assert client.post("/api/holidays", json={"date": "bad", "name": "X"}, headers=admin_h).status_code == 422
    assert client.post("/api/holidays", json={"date": "2026-12-26", "name": "X", "kind": "party"}, headers=admin_h).status_code == 422
    assert client.get("/api/holidays", headers=stu1_h).status_code == 200
    assert client.post("/api/holidays", json={"date": "2026-12-27", "name": "Y"}, headers=stu1_h).status_code == 403


def test_cannot_delete_department_in_use(client, world, admin_h):
    assert client.delete(f"/api/departments/{world['dept']}", headers=admin_h).status_code == 409
def test_admin_backup_endpoints_reject_student_and_faculty(
    client, world, stu1_h, fac1_h
):
    # Students must not access admin backup APIs
    assert client.get(
        "/api/admin/backups", headers=stu1_h
    ).status_code == 403

    # Faculty must not access admin backup APIs
    assert client.get(
        "/api/admin/backups", headers=fac1_h
    ).status_code == 403
