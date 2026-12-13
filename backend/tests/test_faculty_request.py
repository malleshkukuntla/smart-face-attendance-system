from .conftest import PW, login

REQ = {"full_name": "Dr New Teacher", "email": "Teacher@Test.local", "password": PW, "confirm_password": PW,
       "employee_id": "t100", "phone": "9876543210"}


def test_request_creates_no_account_until_approved(client, world, admin_h):
    r = client.post("/api/auth/faculty-request", json=dict(REQ, department_id=world["dept"]))
    assert r.status_code == 201
    assert client.post("/api/auth/login", json={"email": "teacher@test.local", "password": PW}).status_code == 401
    reqs = client.get("/api/admin/faculty-requests?status=pending", headers=admin_h).get_json()["data"]["items"]
    assert len(reqs) == 1 and "password_hash" not in reqs[0]
    r = client.post(f"/api/admin/faculty-requests/{reqs[0]['id']}/review", json={"status": "approved"}, headers=admin_h)
    assert r.status_code == 200
    h = login(client, "teacher@test.local")
    assert client.get("/api/auth/me", headers=h).get_json()["data"]["role"] == "faculty"
    assert client.post(f"/api/admin/faculty-requests/{reqs[0]['id']}/review", json={"status": "rejected"}, headers=admin_h).status_code == 409


def test_rejected_request_cannot_login(client, world, admin_h):
    client.post("/api/auth/faculty-request", json=dict(REQ, department_id=world["dept"]))
    rid = client.get("/api/admin/faculty-requests", headers=admin_h).get_json()["data"]["items"][0]["id"]
    client.post(f"/api/admin/faculty-requests/{rid}/review", json={"status": "rejected", "remarks": "Unknown"}, headers=admin_h)
    assert client.post("/api/auth/login", json={"email": "teacher@test.local", "password": PW}).status_code == 401


def test_request_validation_and_duplicates(client, world, stu1_h):
    assert client.post("/api/auth/faculty-request", json={}).status_code == 422
    bad = dict(REQ, department_id=world["dept"], password="weak", confirm_password="x")
    assert client.post("/api/auth/faculty-request", json=bad).status_code == 422
    assert client.post("/api/auth/faculty-request", json=dict(REQ, department_id=world["dept"], email="fac1@test.local")).status_code == 422
    assert client.post("/api/auth/faculty-request", json=dict(REQ, department_id=world["dept"])).status_code == 201
    assert client.post("/api/auth/faculty-request", json=dict(REQ, department_id=world["dept"])).status_code == 422


def test_only_admin_can_review(client, world, fac1_h, stu1_h):
    assert client.get("/api/admin/faculty-requests", headers=fac1_h).status_code == 403
    assert client.post("/api/admin/faculty-requests/1/review", json={"status": "approved"}, headers=stu1_h).status_code == 403
