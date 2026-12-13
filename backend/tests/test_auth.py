from .conftest import PW, login

REG = {"full_name": "New Student", "roll_number": "n100", "email": "New@Test.local", "password": PW, "confirm_password": PW,
       "phone": "9876543210"}


def reg(world, **over):
    d = dict(REG, department_id=world["dept"], academic_year_id=world["year"], class_id=world["cls"])
    d.update(over)
    return d


def test_student_registration_success(client, world):
    r = client.post("/api/auth/register", json=reg(world))
    assert r.status_code == 201
    login(client, "new@test.local")          # email is normalised to lower case


def test_duplicate_email_and_roll_rejected(client, world):
    assert client.post("/api/auth/register", json=reg(world)).status_code == 201
    r = client.post("/api/auth/register", json=reg(world))
    assert r.status_code == 422
    errs = r.get_json()["errors"]
    assert "email" in errs and "roll_number" in errs


def test_weak_password_and_mismatch(client, world):
    r = client.post("/api/auth/register", json=reg(world, password="weak", confirm_password="other"))
    assert r.status_code == 422
    assert "password" in r.get_json()["errors"] and "confirm_password" in r.get_json()["errors"]


def test_missing_fields(client, world):
    r = client.post("/api/auth/register", json={})
    assert r.status_code == 422 and "email" in r.get_json()["errors"]


def test_public_cannot_register_admin_or_faculty(client, world):
    r = client.post("/api/auth/register", json=reg(world, role="admin"))
    assert r.status_code == 201
    r = client.post("/api/auth/login", json={"email": "new@test.local", "password": PW})
    assert r.get_json()["data"]["user"]["role"] == "student"


def test_login_invalid_password(client, world):
    r = client.post("/api/auth/login", json={"email": "stu1@test.local", "password": "Wrong123!"})
    assert r.status_code == 401
    r2 = client.post("/api/auth/login", json={"email": "nobody@test.local", "password": "Wrong123!"})
    assert r.get_json()["message"] == r2.get_json()["message"]   # same message: no account enumeration


def test_protected_routes_need_token(client, world):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/admin/students").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_role_permissions(client, world, stu1_h, fac1_h, admin_h):
    assert client.get("/api/admin/students", headers=stu1_h).status_code == 403
    assert client.get("/api/admin/students", headers=fac1_h).status_code == 403
    assert client.post("/api/admin/faculty", json={}, headers=fac1_h).status_code == 403
    assert client.post("/api/sessions", json={"class_id": 1, "subject_id": 1}, headers=stu1_h).status_code == 403
    assert client.get("/api/admin/students", headers=admin_h).status_code == 200
    assert client.get("/api/audit-logs", headers=fac1_h).status_code == 403


def test_deactivated_account_blocked(client, world, admin_h):
    uid = client.get("/api/admin/users?q=stu2", headers=admin_h).get_json()["data"]["items"][0]["id"]
    assert client.post(f"/api/admin/users/{uid}/active", json={"is_active": False}, headers=admin_h).status_code == 200
    r = client.post("/api/auth/login", json={"email": "stu2@test.local", "password": PW})
    assert r.status_code == 403


def test_logout_revokes_token(client, world, stu1_h):
    assert client.get("/api/auth/me", headers=stu1_h).status_code == 200
    assert client.post("/api/auth/logout", headers=stu1_h).status_code == 200
    assert client.get("/api/auth/me", headers=stu1_h).status_code == 401


def test_change_password(client, world, stu1_h):
    r = client.post("/api/auth/change-password", json={"current_password": "bad", "new_password": "NewPassw0rd!"}, headers=stu1_h)
    assert r.status_code == 422
    r = client.post("/api/auth/change-password", json={"current_password": PW, "new_password": "NewPassw0rd!"}, headers=stu1_h)
    assert r.status_code == 200
    login(client, "stu1@test.local", "NewPassw0rd!")


def test_forgot_password_does_not_reveal_accounts(client, world):
    a = client.post("/api/auth/forgot-password", json={"email": "stu1@test.local"}).get_json()["message"]
    b = client.post("/api/auth/forgot-password", json={"email": "ghost@test.local"}).get_json()["message"]
    assert a == b


def test_admin_reset_link_flow(client, world, admin_h):
    uid = client.get("/api/admin/users?q=stu3", headers=admin_h).get_json()["data"]["items"][0]["id"]
    tok = client.post(f"/api/admin/users/{uid}/reset-link", headers=admin_h).get_json()["data"]["token"]
    assert client.post("/api/auth/reset-password", json={"token": tok, "new_password": "Resetted1!x"}).status_code == 200
    assert client.post("/api/auth/reset-password", json={"token": tok, "new_password": "Resetted1!y"}).status_code == 400  # one-time
    login(client, "stu3@test.local", "Resetted1!x")


def test_admin_creates_faculty(client, world, admin_h):
    r = client.post("/api/admin/faculty", headers=admin_h, json={"full_name": "New Fac", "email": "nf@test.local", "password": PW,
                                                                   "employee_id": "e9", "department_id": world["dept"]})
    assert r.status_code == 201
    login(client, "nf@test.local")


def test_api_error_handling(client, world, admin_h):
    assert client.get("/api/does-not-exist").status_code == 404
    r = client.get("/api/admin/students?page=abc", headers=admin_h)
    assert r.status_code == 422 and r.get_json()["success"] is False
    assert client.delete("/api/departments/9999", headers=admin_h).status_code == 404
