# Smart Face Attendance Management System

College final-year project: React + Vite frontend, Flask REST backend, SQLite (switchable via `DATABASE_URL`), OpenCV face detection/recognition (YuNet + SFace ONNX models), head-turn liveness check.

> **Honest status:** this code was written and statically checked (Python compiles, every JSX file parses, import names verified) but **the backend tests, the Vite build and all camera features have not been run by the author.** Run the checklist in section 11 and fix anything that fails. Recognition accuracy and spoof resistance are **untested** and must be evaluated on your own hardware (see `documentation/TESTING.md`).

## 1. Objectives
Automate class attendance with face recognition, keep a manual fallback, protect biometric data, and give admin / faculty / students role-based dashboards and reports.

## 2. Features
Student self-registration, faculty registration *requests* (no login until an admin approves, page `/register-faculty`), JWT login/logout, forgot/reset password, admin-created faculty, role-based access (enforced in the backend), departments/classes/subjects/academic years/semesters, faculty assignments, timetable with conflict detection, academic calendar (holidays excluded from percentages), attendance sessions, face enrollment with consent + withdrawal + deletion, face attendance with liveness and duplicate prevention (DB unique constraint), unknown-face alerts, manual attendance and corrections with reasons, leave workflow (configurable policy), low-attendance alerts, in-app notifications and announcements, dashboards with charts, reports (JSON/CSV/PDF/print), audit logs (append-only), settings, SQLite backup/validate/restore, offline queue for manual attendance.

## 3. Architecture
```
React (Vite, Axios, Router)  --JSON/JWT-->  Flask blueprints (routes) -> services -> SQLAlchemy models -> SQLite
                                                       \-> OpenCV YuNet (detect) + SFace (128-d embedding), Fernet-encrypted at rest
```
Real-time dashboard = **3-second polling** of `GET /api/sessions/<id>/live` (not WebSockets). It reconnects automatically and rows are keyed by student id, so nothing is duplicated.

## 4. Folder structure
```
backend/   app/{models,routes,services,utils}  tests/  config.py  run.py  requirements.txt  .env.example
frontend/  src/{api,components,context,hooks,layouts,pages,routes,styles,utils}
scripts/   download_models.py  setup-backend.ps1  setup-frontend.ps1  run-*.bat
database/  README.md (schema overview)      documentation/  API.md PRIVACY.md LIVENESS.md TESTING.md
testing/   manual-test-checklist.md
```

## 5. Install (Windows PowerShell)
Prerequisites: Python **3.11**, Node.js 18+ (LTS), a webcam, Chrome or Edge.
```powershell
cd smart-face-attendance-system\backend
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1          # if blocked: Set-ExecutionPolicy -Scope Process Bypass
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env               # then edit secrets (see section 7)
python ..\scripts\download_models.py # one-time download of the two ONNX models (needs internet)
flask --app run init-db              # optional: tables are also created automatically on start
flask --app run create-admin         # prompts for email, name and password (never stored in a file)
flask --app run seed-sample          # OPTIONAL demo data; accounts end in @sample.local
python run.py                        # http://127.0.0.1:5000
```
Second terminal:
```powershell
cd smart-face-attendance-system\frontend
copy .env.example .env
npm install
npm run dev                          # http://127.0.0.1:5173
```
Command Prompt (cmd) equivalents: `venv\Scripts\activate.bat`, `copy .env.example .env`, then `python run.py` / `npm run dev`; or double-click `scripts\run-backend.bat` and `scripts\run-frontend.bat`.

## 6. Typical demo flow
0. Faculty can sign up at `/register-faculty`; the admin approves under *Faculty requests*. (Public faculty accounts are never active automatically - this is deliberate.)
1. Admin logs in → Academics: create department, academic year, class, subject → Users: create faculty → Academics → Faculty assignments.
2. Student registers (public page), logs in → Face enrollment (consent, then capture).
3. Faculty → Attendance sessions → pick class/subject → Start → camera → "Verify next student" (student turns head left then right).
4. Dashboard updates every 3 s; stop the session (camera is switched off); reports/CSV/PDF.

## 7. Configuration (`backend/.env`)
`SECRET_KEY`, `JWT_SECRET_KEY` (long random strings), `DATABASE_URL` (blank = SQLite file in `backend/instance`), `BIOMETRIC_KEY` (Fernet key; generate with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` — **keep it; without it stored face templates cannot be decrypted**), `YUNET_MODEL_PATH` / `SFACE_MODEL_PATH`, `CORS_ORIGINS`, `FRONTEND_URL`, SMTP_* (optional email), `REQUIRE_EMAIL_VERIFICATION`. Frontend: `VITE_API_URL` (default `http://localhost:5000/api`). Tunable thresholds (recognition, liveness, retention, minimum attendance %, leave policy) are editable by admin under *System & backups*.

**Email:** disabled unless `SMTP_HOST` and `SMTP_FROM` are set. When disabled, the UI says so; password resets are issued by the admin ("Reset link" button gives a one-time token).

## 8. API
See `documentation/API.md`. All responses: `{"success": bool, "message"?, "data"?, "errors"?}` with proper HTTP codes.

## 9. Tests
```powershell
cd backend ; .\venv\Scripts\Activate.ps1 ; pytest -v      # backend (face workflow uses a fake image-analysis step)
cd ..\frontend ; npm test ; npm run build                    # util tests + production build
```
Manual camera tests: `testing/manual-test-checklist.md`.

## 10. Privacy & security notes
Consent before enrollment; consent withdrawal deletes templates; only encrypted 128-d templates are stored (no photos, frames kept in memory only); no API returns embeddings; unknown faces store only a timestamp alert; audit log is append-only and contains no passwords/tokens; rate limiting on auth endpoints (in-memory, per process); passwords hashed (Werkzeug); JWT revocation on logout. The JWT is kept in `localStorage` (XSS would expose it) — acceptable for a college project, not for production. Details: `documentation/PRIVACY.md`.

## 11. Troubleshooting / first-run checklist
- `Face models are missing` → run `download_models.py`.
- Camera blocked → allow in browser; use `localhost` (not a LAN IP) or HTTPS.
- `pip install` fails for OpenCV → confirm `py -3.11` 64-bit.
- CORS error → add your frontend URL to `CORS_ORIGINS`.
- Everything returns 401 after restore/restart → log in again.
- If `pytest` or `npm run build` reports errors, send me the exact output and I will fix them.

## 12. Known limitations
Polling instead of WebSockets; one face per verification (no multi-face crowd scan); liveness is a head-turn challenge and **can be defeated** by a replayed video or 3-D mask; accuracy not measured; SQLite single-writer; backup/restore SQLite only; email optional; no formal DPIA; reports compute in Python (fine for hundreds of students, slow for tens of thousands).

## 13. Future work
WebSockets, a trained anti-spoofing model, multi-face recognition, MySQL/PostgreSQL + Alembic migrations, httpOnly-cookie auth, Docker.
